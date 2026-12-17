import json
import logging
import os
import tempfile
import unittest
from unittest.mock import patch

import ban_va_quyen
import su_kien
import thanh_vien
from thanh_vien import QuanLyThanhVien, ThanhVien
from Bao_cao_Thong_ke import ThongKeHoatDong
from ban_va_quyen import (
    BanPhuTrach,
    KhoanThuHoiPhi,
    LuuTruJSON,
    QuanLyBan,
    QuanLyHoiPhi,
    QuanLyTaiKhoan,
)
from su_kien import DangKySuKien, QuanLySuKien, SuKien


class FakeThanhVien:
    def __init__(self, ma, ho_ten="Test", diem=0):
        self.ma_dinh_danh = ma
        self.ho_ten = ho_ten
        self.diem_hoat_dong = diem


class FakeQuanLyThanhVien:
    def __init__(self):
        self.ds_tv = [FakeThanhVien("TV001", diem=10)]

    def tim_theo_ma(self, ma):
        return next((tv for tv in self.ds_tv if tv.ma_dinh_danh == ma), None)

    def luu_du_lieu(self):
        return True


class CoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = self.tmp.name
        self.original_ban = list(ban_va_quyen.DANH_SACH_BAN)
        ban_va_quyen.DANH_SACH_BAN[:] = ["Ban Chuyên Môn", "Ban Sự Kiện"]

        self.patches = [
            patch.object(ban_va_quyen, "THU_MUC_BACKUP", os.path.join(self.data_dir, "backup")),
            patch.object(ban_va_quyen, "FILE_NHAT_KY", os.path.join(self.data_dir, "activity.log")),
            patch.object(ban_va_quyen, "FILE_BAN", os.path.join(self.data_dir, "ban.json")),
            patch.object(ban_va_quyen, "FILE_HOI_PHI", os.path.join(self.data_dir, "hoi_phi.json")),
            patch.object(ban_va_quyen, "FILE_TAI_KHOAN", os.path.join(self.data_dir, "tai_khoan.json")),
            patch.object(ban_va_quyen, "FILE_THANH_VIEN", os.path.join(self.data_dir, "thanh_vien.json")),
            patch.object(su_kien, "FILE_SU_KIEN", os.path.join(self.data_dir, "su_kien.json")),
            patch.object(su_kien, "FILE_DANG_KY", os.path.join(self.data_dir, "dang_ky.json")),
            patch.object(thanh_vien, "FILE_THANH_VIEN", os.path.join(self.data_dir, "thanh_vien.json")),
            patch.object(thanh_vien, "FILE_DANG_KY", os.path.join(self.data_dir, "dang_ky.json")),
            patch.object(thanh_vien, "FILE_HOI_PHI", os.path.join(self.data_dir, "hoi_phi.json")),
            patch.object(thanh_vien, "FILE_KHOAN_THU_HOI_PHI", os.path.join(self.data_dir, "khoan_thu.json")),
            patch.object(thanh_vien, "FILE_GIAO_DICH_HOI_PHI", os.path.join(self.data_dir, "giao_dich.json")),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        ban_va_quyen.DANH_SACH_BAN[:] = self.original_ban
        logger = logging.getLogger("quan_ly_clb")
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()
        self.tmp.cleanup()

    def test_khoi_phuc_json_va_luu_ban_hien_tai(self):
        target = os.path.join(self.data_dir, "members.json")
        backup = os.path.join(self.data_dir, "bak_members.json")
        with open(target, "w", encoding="utf-8") as f:
            json.dump([{"ma": "cu"}], f)
        with open(backup, "w", encoding="utf-8") as f:
            json.dump([{"ma": "backup"}], f)

        ok, _ = LuuTruJSON.khoi_phuc_file(target, backup)

        self.assertTrue(ok)
        with open(target, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"ma": "backup"}])
        archives = [
            name for name in os.listdir(os.path.join(self.data_dir, "backup"))
            if name.startswith("bak_members.json_")
        ]
        self.assertEqual(len(archives), 1)

    def test_khoi_phuc_tu_choi_json_sai_dinh_dang_khong_ghi_de(self):
        target = os.path.join(self.data_dir, "members.json")
        backup = os.path.join(self.data_dir, "bad.json")
        with open(target, "w", encoding="utf-8") as f:
            json.dump([{"ma": "cu"}], f)
        with open(backup, "w", encoding="utf-8") as f:
            f.write("{invalid json")

        ok, _ = LuuTruJSON.khoi_phuc_file(target, backup)

        self.assertFalse(ok)
        with open(target, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), [{"ma": "cu"}])

    def test_ban_khoi_tao_mac_dinh_va_them(self):
        ql_ban = QuanLyBan()
        ok, _ = ql_ban.them(BanPhuTrach("Ban Hậu Cần", "Hỗ trợ"))
        self.assertTrue(ok)
        self.assertEqual(len(ql_ban.ds_ban), 3)

    def test_ban_khong_cho_trung_ten(self):
        ql_ban = QuanLyBan()
        ok, _ = ql_ban.them(BanPhuTrach("Ban Chuyên Môn"))
        self.assertFalse(ok)

    def test_ban_cap_nhat_va_xoa(self):
        ql_ban = QuanLyBan()
        ok, _ = ql_ban.cap_nhat("Ban Sự Kiện", "Ban Tổ Chức", "Tổ chức")
        self.assertTrue(ok)
        ok, _ = ql_ban.xoa("Ban Tổ Chức")
        self.assertTrue(ok)

    def test_hoi_phi_them_trung_va_tim_kiem(self):
        ql_hp = QuanLyHoiPhi()
        phieu = KhoanThuHoiPhi("HP01", "TV001", "Test", 100000, "12/12/2026")
        self.assertTrue(ql_hp.them_phieu(phieu)[0])
        self.assertFalse(ql_hp.them_phieu(phieu)[0])
        self.assertEqual(len(ql_hp.tim_kiem("TV001")), 1)

    def test_hoi_phi_cap_nhat(self):
        ql_hp = QuanLyHoiPhi()
        ql_hp.them_phieu(KhoanThuHoiPhi("HP01", "TV001", "Test", 100000, "12/12/2026"))
        ok, _ = ql_hp.cap_nhat_phieu("HP01", "TV001", "Test", 150000, "Chưa đóng")
        self.assertTrue(ok)
        self.assertEqual(ql_hp.tim_phieu("HP01").so_tien, 150000)

    def test_su_kien_tao_trung(self):
        ql_sk = QuanLySuKien()
        sk = SuKien("SK01", "Test", "12/12/2026", "A", 10)
        self.assertTrue(ql_sk.them_su_kien(sk)[0])
        self.assertFalse(ql_sk.them_su_kien(sk)[0])

    def test_su_kien_tu_choi_ngay_khong_ton_tai(self):
        ql_sk = QuanLySuKien()
        ok, _ = ql_sk.them_su_kien(SuKien("SK01", "Test", "31/02/2026", "A", 10))
        self.assertFalse(ok)
        self.assertEqual(ql_sk.ds_sk, [])

    def test_cap_nhat_su_kien_giu_nguyen_ngay_khi_ngay_moi_sai(self):
        ql_sk = QuanLySuKien()
        ql_sk.them_su_kien(SuKien("SK01", "Test", "12/12/2026", "A", 10))

        ok, _ = ql_sk.cap_nhat_su_kien(
            "SK01", "Test mới", "31/02/2026", "B", 20
        )

        self.assertFalse(ok)
        self.assertEqual(ql_sk.tim_sk("SK01").ngay_to_chuc, "12/12/2026")

    def test_su_kien_cap_nhat_va_xoa(self):
        ql_sk = QuanLySuKien()
        ql_tv = FakeQuanLyThanhVien()
        ql_sk.them_su_kien(SuKien("SK01", "Test", "12/12/2026", "A", 10))
        ql_sk.dang_ky("SK01", "TV001", ql_tv)
        ok, _ = ql_sk.cap_nhat_su_kien("SK01", "Test mới", "13/12/2026", "B", 20)
        self.assertTrue(ok)
        self.assertEqual(ql_sk.tim_sk("SK01").diem_cong, 20)
        ok, _ = ql_sk.xoa_su_kien("SK01")
        self.assertTrue(ok)
        self.assertIsNone(ql_sk.tim_sk("SK01"))
        self.assertEqual(ql_sk.ds_dk, [])

    def test_dang_ky_trung_va_huy(self):
        ql_sk = QuanLySuKien()
        ql_tv = FakeQuanLyThanhVien()
        ql_sk.them_su_kien(SuKien("SK01", "Test", "12/12/2026", "A", 10))
        self.assertTrue(ql_sk.dang_ky("SK01", "TV001", ql_tv)[0])
        self.assertFalse(ql_sk.dang_ky("SK01", "TV001", ql_tv)[0])
        self.assertTrue(ql_sk.huy_dang_ky("SK01", "TV001")[0])

    def test_huy_sau_diem_danh_bi_chan(self):
        ql_sk = QuanLySuKien()
        ql_tv = FakeQuanLyThanhVien()
        ql_sk.them_su_kien(SuKien("SK01", "Test", "12/12/2026", "A", 10))
        ql_sk.dang_ky("SK01", "TV001", ql_tv)
        ql_sk.diem_danh("SK01", "TV001", ql_tv)
        ok, _ = ql_sk.huy_dang_ky("SK01", "TV001")
        self.assertFalse(ok)

    def test_diem_danh_chi_cong_mot_lan(self):
        ql_sk = QuanLySuKien()
        ql_tv = FakeQuanLyThanhVien()
        ql_sk.them_su_kien(SuKien("SK01", "Test", "12/12/2026", "A", 10))
        ql_sk.dang_ky("SK01", "TV001", ql_tv)
        self.assertTrue(ql_sk.diem_danh("SK01", "TV001", ql_tv)[0])
        self.assertFalse(ql_sk.diem_danh("SK01", "TV001", ql_tv)[0])
        self.assertEqual(ql_tv.tim_theo_ma("TV001").diem_hoat_dong, 20)

    def test_thanh_vien_regex_hop_le_va_trung_ma(self):
        ql_tv = QuanLyThanhVien()
        ok, _ = QuanLyThanhVien.kiem_tra_hop_le(
            "TV001", "Nguyen Van A", "a@huit.edu.vn", "0901234567"
        )
        self.assertTrue(ok)
        self.assertTrue(
            ql_tv.them(
                ThanhVien("TV001", "Nguyen Van A", "a@huit.edu.vn", "0901234567", "Ban Chuyen Mon")
            )[0]
        )
        self.assertFalse(
            ql_tv.them(
                ThanhVien("TV001", "Nguoi Khac", "b@huit.edu.vn", "0912345678", "Ban Su Kien")
            )[0]
        )

    def test_thanh_vien_cap_nhat_va_xoa(self):
        ql_tv = QuanLyThanhVien()
        ql_tv.them(
            ThanhVien("TV001", "Nguyen Van A", "a@huit.edu.vn", "0901234567", "Ban Chuyen Mon")
        )
        ok, _ = ql_tv.cap_nhat(
            "TV001", "Nguyen Van B", "b@huit.edu.vn", "0912345678", "Ban Su Kien", "Truong ban"
        )
        self.assertTrue(ok)
        tv = ql_tv.tim_theo_ma("TV001")
        self.assertEqual(tv.ho_ten, "Nguyen Van B")
        self.assertEqual(tv.chuc_vu, "Truong ban")
        ql_tv.xoa("TV001")
        self.assertIsNone(ql_tv.tim_theo_ma("TV001"))

    def test_tai_khoan_dang_nhap_va_doi_mat_khau(self):
        ql_tk = QuanLyTaiKhoan()
        tk_obj, _ = ql_tk.dang_nhap("admin", "Admin@123", "Admin")
        self.assertIsNotNone(tk_obj)
        self.assertIsNone(ql_tk.dang_nhap("admin", "Admin@123", "SinhVien")[0])
        ok, _ = ql_tk.doi_mat_khau("admin", "Admin@123", "abc123")
        self.assertTrue(ok)
        self.assertIsNotNone(ql_tk.dang_nhap("admin", "abc123", "Admin")[0])
        self.assertFalse(ql_tk.doi_mat_khau("admin", "abc123", "12345")[0])

    def test_thong_ke_top_thanh_vien_va_su_kien(self):
        ql_tv = FakeQuanLyThanhVien()
        ql_tv.ds_tv = [
            FakeThanhVien("TV001", "A", 30),
            FakeThanhVien("TV002", "B", 50),
        ]
        ql_sk = QuanLySuKien()
        ql_sk.ds_sk = [
            SuKien("SK01", "Su kien A", "12/12/2026", "A", 10),
            SuKien("SK02", "Su kien B", "13/12/2026", "B", 10),
        ]
        ql_sk.ds_dk = [
            DangKySuKien("SK01", "TV001"),
            DangKySuKien("SK01", "TV002"),
            DangKySuKien("SK02", "TV001"),
        ]
        thong_ke = ThongKeHoatDong(ql_tv, ql_sk)
        self.assertEqual(thong_ke.top_thanh_vien_tich_cuc()[0].ma_dinh_danh, "TV002")
        self.assertEqual(thong_ke.top_su_kien_dong_nguoi()[0], ("Su kien A", 2))

    def test_xoa_thanh_vien_day_du_tham_chieu(self):
        ql_tv = QuanLyThanhVien()
        ql_tv.them(
            ThanhVien("TV001", "Nguyen Van A", "a@huit.edu.vn", "0901234567", "Ban Chuyen Mon")
        )
        LuuTruJSON.ghi_file(
            su_kien.FILE_DANG_KY,
            [{"ma_sk": "SK01", "ma_tv": "TV001", "da_diem_danh": False}],
        )
        LuuTruJSON.ghi_file(
            ban_va_quyen.FILE_HOI_PHI,
            [{"ma_phieu": "HP01", "ma_tv": "TV001", "ten_tv": "A", "so_tien": 10000, "ngay_thu": "12/12/2026", "trang_thai": "Da dong"}],
        )
        ql_tv.xoa("TV001")
        self.assertEqual(LuuTruJSON.doc_file(su_kien.FILE_DANG_KY, []), [])
        self.assertEqual(LuuTruJSON.doc_file(ban_va_quyen.FILE_HOI_PHI, []), [])


if __name__ == "__main__":
    unittest.main()
