import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

import ban_va_quyen
import thanh_toan_hoi_phi as payment


class Member:
    def __init__(self, member_id, name):
        self.ma_dinh_danh = member_id
        self.ho_ten = name


class MemberManager:
    def __init__(self):
        self.ds_tv = [Member("TV001", "Nguyen A"), Member("TV002", "Tran B")]

    def tim_theo_ma(self, member_id):
        return next((x for x in self.ds_tv if x.ma_dinh_danh == member_id), None)


class Event:
    def __init__(self, event_id, name):
        self.ma_sk = event_id
        self.ten_sk = name


class Registration:
    def __init__(self, event_id, member_id):
        self.ma_sk = event_id
        self.ma_tv = member_id


class EventManager:
    def __init__(self):
        self.ds_sk = [Event("SK01", "Workshop Python")]
        self.ds_dk = [Registration("SK01", "TV001")]


class PaymentWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.patches = [
            patch.object(ban_va_quyen, "THU_MUC_BACKUP", os.path.join(root, "backup")),
            patch.object(payment, "FILE_HOI_PHI", os.path.join(root, "hoi_phi.json")),
            patch.object(payment, "FILE_KHOAN_THU_HOI_PHI", os.path.join(root, "khoan_thu.json")),
            patch.object(payment, "FILE_GIAO_DICH_HOI_PHI", os.path.join(root, "giao_dich.json")),
        ]
        for item in self.patches:
            item.start()
        self.members = MemberManager()
        self.events = EventManager()
        self.service = payment.QuanLyThanhToanHoiPhi(self.members, self.events)
        today = date.today()
        ok, _ = self.service.tao_khoan(
            "Hội phí kỳ này", "Đóng hội phí", 100000,
            today.strftime("%d/%m/%Y"),
            (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["*"]
        )
        self.assertTrue(ok)
        self.fee = self.service.ds_khoan[0]

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.tmp.cleanup()

    def pay(self, member="TV001", method="Online"):
        return self.service.tao_giao_dich(self.fee.ma_khoan, member, method, "SinhVien", member)

    def test_01_online_paid_and_receipt_created(self):
        ok, tx = self.pay()
        self.assertTrue(ok)
        self.assertEqual(tx.trang_thai, "Đã đóng")
        self.assertTrue(tx.ma_bien_nhan)
        self.assertIn(tx.ma_giao_dich, self.service.bien_nhan(tx))

    def test_02_online_receipt_has_required_fields(self):
        _, tx = self.pay()
        receipt = self.service.bien_nhan(tx)
        for item in ("CÂU LẠC BỘ", tx.ma_bien_nhan, tx.ma_giao_dich, "TV001", "Nguyen A", "100,000 VNĐ", "Online", "Đã đóng"):
            self.assertIn(item, receipt)

    def test_03_offline_request_is_created(self):
        ok, tx = self.pay(method="Offline")
        self.assertTrue(ok)
        self.assertEqual(tx.trang_thai, "Chờ xác nhận")

    def test_04_offline_waiting_has_no_receipt_yet(self):
        _, tx = self.pay(method="Offline")
        self.assertFalse(tx.ma_bien_nhan)
        self.assertEqual(tx.ngay_xac_nhan, "")

    def test_05_admin_confirms_offline_and_issues_receipt(self):
        _, tx = self.pay(method="Offline")
        ok, _ = self.service.xu_ly_offline(tx.ma_giao_dich, "Admin", True)
        self.assertTrue(ok)
        self.assertEqual(tx.trang_thai, "Đã đóng")
        self.assertTrue(tx.ma_bien_nhan and tx.ngay_xac_nhan)

    def test_06_admin_rejects_offline_with_reason(self):
        _, tx = self.pay(method="Offline")
        ok, _ = self.service.xu_ly_offline(tx.ma_giao_dich, "Admin", False, "Chưa nhận tiền")
        self.assertTrue(ok)
        self.assertEqual(tx.trang_thai, "Từ chối")
        self.assertEqual(tx.ly_do_tu_choi, "Chưa nhận tiền")

    def test_07_student_can_resend_after_rejection(self):
        _, tx = self.pay(method="Offline")
        self.service.xu_ly_offline(tx.ma_giao_dich, "Admin", False, "Nộp thiếu")
        ok, second = self.pay(method="Offline")
        self.assertTrue(ok)
        self.assertNotEqual(tx.ma_giao_dich, second.ma_giao_dich)
        self.assertEqual(second.trang_thai, "Chờ xác nhận")

    def test_08_cannot_pay_a_confirmed_fee_twice(self):
        self.pay(method="Online")
        ok, message = self.pay(method="Offline")
        self.assertFalse(ok)
        self.assertIn("đã được thanh toán", message)

    def test_09_student_cannot_resolve_another_members_transaction(self):
        _, tx = self.service.tao_giao_dich(self.fee.ma_khoan, "TV002", "Offline", "SinhVien", "TV002")
        ok, _ = self.service.xu_ly_offline(tx.ma_giao_dich, "SinhVien", True)
        self.assertFalse(ok)
        self.assertEqual(tx.trang_thai, "Chờ xác nhận")

    def test_10_student_cannot_self_confirm_offline(self):
        _, tx = self.pay(method="Offline")
        ok, message = self.service.xu_ly_offline(tx.ma_giao_dich, "SinhVien", True)
        self.assertFalse(ok)
        self.assertIn("Chỉ Admin", message)

    def test_11_transactions_survive_reload(self):
        self.pay(method="Online")
        restored = payment.QuanLyThanhToanHoiPhi(self.members)
        self.assertEqual(len(restored.ds_giao_dich), 1)
        self.assertEqual(restored.ds_giao_dich[0].trang_thai, "Đã đóng")

    def test_12_write_failure_does_not_report_payment_success(self):
        with patch.object(payment.LuuTruJSON, "ghi_file", return_value=False):
            ok, message = self.pay(method="Online")
        self.assertFalse(ok)
        self.assertIn("Không lưu được", message)
        self.assertEqual(self.service.ds_giao_dich, [])

    def test_student_cannot_pay_for_another_member_id(self):
        ok, message = self.service.tao_giao_dich(self.fee.ma_khoan, "TV002", "Online", "SinhVien", "TV001")
        self.assertFalse(ok)
        self.assertIn("chủ tài khoản", message)

    def test_admin_can_edit_unused_fee(self):
        today = date.today()
        due = today + timedelta(days=15)
        ok, message = self.service.cap_nhat_khoan(
            self.fee.ma_khoan, "Hội phí đã sửa", "Nội dung mới", 150000,
            today.strftime("%d/%m/%Y"), due.strftime("%d/%m/%Y"), ["TV002"], "Admin"
        )
        self.assertTrue(ok, message)
        self.assertEqual(self.fee.so_tien, 150000)
        self.assertEqual(self.fee.doi_tuong, ["TV002"])

    def test_admin_can_delete_unused_fee(self):
        ok, _ = self.service.xoa_khoan(self.fee.ma_khoan, "Admin")
        self.assertTrue(ok)
        self.assertEqual(self.service.ds_khoan, [])

    def test_fee_with_transaction_cannot_be_edited_or_deleted(self):
        self.pay(method="Online")
        ok_edit, _ = self.service.cap_nhat_khoan(
            self.fee.ma_khoan, "Changed", "Changed", 1,
            self.fee.ngay_bat_dau, self.fee.han_dong, ["*"], "Admin"
        )
        ok_delete, _ = self.service.xoa_khoan(self.fee.ma_khoan, "Admin")
        self.assertFalse(ok_edit)
        self.assertTrue(ok_delete)  # khoản có giao dịch được lưu trữ, không xóa khỏi lịch sử
        self.assertFalse(self.fee.dang_ap_dung)

    def test_student_cannot_edit_or_delete_fee(self):
        args = ("New", "New", 1000, self.fee.ngay_bat_dau, self.fee.han_dong, ["*"])
        self.assertFalse(self.service.cap_nhat_khoan(self.fee.ma_khoan, *args, "SinhVien")[0])
        self.assertFalse(self.service.xoa_khoan(self.fee.ma_khoan, "SinhVien")[0])

    def test_fee_can_be_linked_to_event_registrants(self):
        today = date.today()
        ok, message = self.service.tao_khoan(
            "Phí Workshop", "Vật liệu workshop", 50000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=5)).strftime("%d/%m/%Y"), [], "SK01"
        )
        self.assertTrue(ok, message)
        linked = self.service.ds_khoan[-1]
        self.assertEqual(linked.ma_sk, "SK01")
        self.assertEqual(self.service.ten_su_kien_cua(linked), "Workshop Python")
        self.assertIn("Workshop Python", self.service.bien_nhan(
            payment.GiaoDichHoiPhi("TX1", linked.ma_khoan, "TV001", "Nguyen A", 50000,
                                   "Online", "2026-01-01T10:00:00", "Đã đóng", "2026-01-01T10:00:00", "RCPT1")
        ))

    def test_event_fee_is_only_visible_to_registered_members(self):
        today = date.today()
        ok, _ = self.service.tao_khoan(
            "Phí Workshop", "Vật liệu workshop", 50000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=5)).strftime("%d/%m/%Y"), [], "SK01"
        )
        self.assertTrue(ok)
        linked = self.service.ds_khoan[-1]
        self.assertIn(linked, self.service.cac_khoan_cua("TV001"))
        self.assertNotIn(linked, self.service.cac_khoan_cua("TV002"))
        ok_pay, _ = self.service.tao_giao_dich(linked.ma_khoan, "TV002", "Online", "SinhVien", "TV002")
        self.assertFalse(ok_pay)

    def test_event_fee_covers_new_registrants_and_keeps_snapshot_if_event_removed(self):
        today = date.today()
        self.service.tao_khoan(
            "Phí Workshop", "Vật liệu workshop", 50000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=5)).strftime("%d/%m/%Y"), [], "SK01"
        )
        linked = self.service.ds_khoan[-1]
        self.events.ds_dk.append(Registration("SK01", "TV002"))
        self.assertIn(linked, self.service.cac_khoan_cua("TV002"))
        self.events.ds_sk.clear()
        self.events.ds_dk.clear()
        self.assertIn(linked, self.service.cac_khoan_cua("TV001"))
        self.assertEqual(self.service.ten_su_kien_cua(linked), "Workshop Python")

    def test_event_fee_can_be_created_before_students_register(self):
        self.events.ds_dk.clear()
        today = date.today()
        ok, message = self.service.tao_khoan(
            "Phí Workshop", "Vật liệu workshop", 50000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=5)).strftime("%d/%m/%Y"), [], "SK01"
        )
        self.assertTrue(ok, message)
        self.events.ds_dk.append(Registration("SK01", "TV001"))
        self.assertIn(self.service.ds_khoan[-1], self.service.cac_khoan_cua("TV001"))

    def test_event_fee_requires_an_existing_event(self):
        today = date.today()
        ok, message = self.service.tao_khoan(
            "Event fee", "Cost", 20000, today.strftime("%d/%m/%Y"),
            (today + timedelta(days=5)).strftime("%d/%m/%Y"), [], "", "phi_su_kien"
        )
        self.assertFalse(ok)
        self.assertIn("phải gắn", message)

    def test_optional_fee_is_not_added_to_required_debt(self):
        today = date.today()
        ok, message = self.service.tao_khoan(
            "Donation", "Optional club support", 25000, today.strftime("%d/%m/%Y"),
            (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["*"], "", "khoan_thu_khac", False
        )
        self.assertTrue(ok, message)
        summary = self.service.tong_quan("TV001")
        self.assertEqual(summary["tong_phai_dong"], self.fee.so_tien)
        self.assertEqual(summary["tu_nguyen"], 25000)

    def test_all_members_fee_uses_creation_time_roster(self):
        today = date.today()
        ok, message = self.service.tao_khoan(
            "New semester", "Club fee", 30000, today.strftime("%d/%m/%Y"),
            (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["*"]
        )
        self.assertTrue(ok, message)
        fee = self.service.ds_khoan[-1]
        self.members.ds_tv.append(Member("TV003", "New member"))
        self.assertEqual(len(self.service.thanh_vien_ap_dung(fee)), 2)

    def test_fee_with_transactions_is_archived_instead_of_removed(self):
        self.pay(method="Online")
        ok, _ = self.service.xoa_khoan(self.fee.ma_khoan, "Admin")
        self.assertTrue(ok)
        self.assertIn(self.fee, self.service.ds_khoan)
        self.assertFalse(self.fee.dang_ap_dung)
        self.assertEqual(len(self.service.ds_giao_dich), 1)

    def test_denied_request_has_distinct_status_count(self):
        _, tx = self.pay(method="Offline")
        self.service.xu_ly_offline(tx.ma_giao_dich, "Admin", False, "Please retry")
        summary = self.service.thong_ke_cong_no(self.fee.ma_khoan)
        self.assertEqual(summary["so_tu_choi"], 1)
        self.assertEqual(summary["so_chua_dong"], 1)  # thành viên còn lại chưa gửi yêu cầu

    def test_admin_records_cash_received_without_student_request(self):
        ok, tx = self.service.ghi_nhan_offline_admin(self.fee.ma_khoan, "TV001", "Admin")
        self.assertTrue(ok)
        self.assertEqual(tx.phuong_thuc, "Offline")
        self.assertEqual(tx.trang_thai, "Đã đóng")
        self.assertTrue(tx.ma_bien_nhan)
        self.assertEqual(self.service.tong_quan("TV001")["con_phai_dong"], 0)

    def test_admin_cannot_double_record_or_student_directly_record_cash(self):
        ok, _ = self.service.ghi_nhan_offline_admin(self.fee.ma_khoan, "TV001", "Admin")
        self.assertTrue(ok)
        ok, message = self.service.ghi_nhan_offline_admin(self.fee.ma_khoan, "TV001", "Admin")
        self.assertFalse(ok)
        self.assertIn("thanh toán", message)
        self.assertFalse(self.service.ghi_nhan_offline_admin(self.fee.ma_khoan, "TV002", "SinhVien")[0])

    def test_admin_cash_receipt_confirms_existing_offline_request(self):
        ok, request = self.pay(method="Offline")
        self.assertTrue(ok)
        ok, tx = self.service.ghi_nhan_offline_admin(self.fee.ma_khoan, "TV001", "Admin")
        self.assertTrue(ok)
        self.assertEqual(tx.ma_giao_dich, request.ma_giao_dich)
        self.assertEqual(tx.trang_thai, "Đã đóng")
        self.assertTrue(tx.ma_bien_nhan)

    def test_student_can_pay_multiple_fees_in_one_online_confirmation(self):
        today = date.today()
        ok, message = self.service.tao_khoan(
            "Other fee", "Description", 25000, today.strftime("%d/%m/%Y"),
            (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["TV001"]
        )
        self.assertTrue(ok, message)
        second_fee = self.service.ds_khoan[-1]
        ok, transactions = self.service.tao_nhieu_giao_dich_online(
            [self.fee.ma_khoan, second_fee.ma_khoan], "TV001", "SinhVien", "TV001"
        )
        self.assertTrue(ok)
        self.assertEqual(len(transactions), 2)
        self.assertTrue(all(tx.trang_thai == "Đã đóng" and tx.ma_bien_nhan for tx in transactions))
        self.assertEqual(self.service.tong_quan("TV001")["con_phai_dong"], 0)

    def test_group_payment_rejects_already_paid_without_charging_anything(self):
        self.pay(method="Online")
        today = date.today()
        self.service.tao_khoan("Other fee", "Description", 25000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["TV001"])
        second_fee = self.service.ds_khoan[-1]
        before = len(self.service.ds_giao_dich)
        ok, message = self.service.tao_nhieu_giao_dich_online(
            [self.fee.ma_khoan, second_fee.ma_khoan], "TV001", "SinhVien", "TV001"
        )
        self.assertFalse(ok)
        self.assertIn("đã thanh toán", message)
        self.assertEqual(len(self.service.ds_giao_dich), before)

    def test_group_payment_write_failure_rolls_back_every_fee(self):
        today = date.today()
        self.service.tao_khoan("Other fee", "Description", 25000,
            today.strftime("%d/%m/%Y"), (today + timedelta(days=10)).strftime("%d/%m/%Y"), ["TV001"])
        second_fee = self.service.ds_khoan[-1]
        with patch.object(payment.LuuTruJSON, "ghi_file", return_value=False):
            ok, _ = self.service.tao_nhieu_giao_dich_online(
                [self.fee.ma_khoan, second_fee.ma_khoan], "TV001", "SinhVien", "TV001"
            )
        self.assertFalse(ok)
        self.assertEqual(self.service.ds_giao_dich, [])


if __name__ == "__main__":
    unittest.main()
