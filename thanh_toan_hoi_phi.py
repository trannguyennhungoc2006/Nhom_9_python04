"""Nghiệp vụ khoản thu hội phí và giao dịch thanh toán giả lập."""
import os
import math
import re
import uuid
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

from ban_va_quyen import (
    DANH_SACH_BAN, FILE_GIAO_DICH_HOI_PHI, FILE_HOI_PHI,
    FILE_KHOAN_THU_HOI_PHI, LuuTruJSON, MAU_GIAO_DIEN,
)


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _id(prefix):
    return f"{prefix}-{uuid.uuid4().hex.upper()}"


class KhoanThu:
    def __init__(self, ma_khoan, ten, noi_dung, so_tien, ngay_bat_dau, han_dong, doi_tuong,
                 ma_sk="", ten_su_kien="", thanh_vien_su_kien=None,
                 loai_khoan="", bat_buoc=True, dang_ap_dung=True):
        self.ma_khoan = ma_khoan
        self.ten = ten
        self.noi_dung = noi_dung
        self.so_tien = float(so_tien)
        self.ngay_bat_dau = ngay_bat_dau
        self.han_dong = han_dong
        self.doi_tuong = list(doi_tuong or ["*"])
        self.ma_sk = ma_sk or ""
        self.ten_su_kien = ten_su_kien or ""
        self.thanh_vien_su_kien = list(thanh_vien_su_kien or [])
        self.loai_khoan = loai_khoan or ("phi_su_kien" if ma_sk else "hoi_phi_dinh_ky")
        self.bat_buoc = bool(bat_buoc)
        self.dang_ap_dung = bool(dang_ap_dung)

    def to_dict(self):
        return vars(self).copy()

    @classmethod
    def from_dict(cls, row):
        return cls(row["ma_khoan"], row.get("ten", ""), row.get("noi_dung", ""),
                   row.get("so_tien", 0), row.get("ngay_bat_dau", ""),
                   row.get("han_dong", ""), row.get("doi_tuong", ["*"]),
                   row.get("ma_sk", ""), row.get("ten_su_kien", ""),
                   row.get("thanh_vien_su_kien", []), row.get("loai_khoan", ""),
                   row.get("bat_buoc", True), row.get("dang_ap_dung", True))


class GiaoDichHoiPhi:
    TRANG_THAI = ("Chờ xác nhận", "Đã đóng", "Từ chối")

    def __init__(self, ma_giao_dich, ma_khoan, ma_tv, ten_tv, so_tien, phuong_thuc,
                 ngay_tao, trang_thai, ngay_xac_nhan="", ma_bien_nhan="", ly_do_tu_choi=""):
        self.ma_giao_dich = ma_giao_dich
        self.ma_khoan = ma_khoan
        self.ma_tv = ma_tv
        self.ten_tv = ten_tv
        self.so_tien = float(so_tien)
        self.phuong_thuc = phuong_thuc
        self.ngay_tao = ngay_tao
        self.ngay_xac_nhan = ngay_xac_nhan
        self.trang_thai = trang_thai
        self.ma_bien_nhan = ma_bien_nhan
        self.ly_do_tu_choi = ly_do_tu_choi

    def to_dict(self):
        return vars(self).copy()

    @classmethod
    def from_dict(cls, row):
        return cls(**row)


class QuanLyThanhToanHoiPhi:
    """Lưu hai JSON nghiệp vụ đồng bộ; quyền sinh viên luôn bị giới hạn theo mã hồ sơ."""
    def __init__(self, ql_tv=None, ql_sk=None):
        self.ql_tv = ql_tv
        self.ql_sk = ql_sk
        self.ds_khoan = [KhoanThu.from_dict(x) for x in LuuTruJSON.doc_file(FILE_KHOAN_THU_HOI_PHI, [])]
        self.ds_giao_dich = [GiaoDichHoiPhi.from_dict(x) for x in LuuTruJSON.doc_file(FILE_GIAO_DICH_HOI_PHI, [])]
        self._nhap_du_lieu_cu()

    def _nhap_du_lieu_cu(self):
        """Chuyển phiếu cá nhân cũ sang khoản thu/giao dịch có mã ổn định, không xóa JSON cũ."""
        known_fees = {x.ma_khoan for x in self.ds_khoan}
        known_tx = {x.ma_giao_dich for x in self.ds_giao_dich}
        changed = False
        for old in LuuTruJSON.doc_file(FILE_HOI_PHI, []):
            old_id = str(old.get("ma_phieu", "")).strip()
            member_id = str(old.get("ma_tv", "")).strip()
            if not old_id or not member_id:
                continue
            fee_id = f"LEGACY-{old_id}"
            title = str(old.get("ky_thu") or "Hội phí").strip()
            if fee_id not in known_fees:
                self.ds_khoan.append(KhoanThu(fee_id, title, title, old.get("so_tien", 0), "", "", [member_id]))
                known_fees.add(fee_id)
                changed = True
            if old.get("trang_thai") == "Đã đóng":
                tx_id = f"LEGACY-TX-{old_id}"
                if tx_id not in known_tx:
                    try:
                        date = datetime.strptime(old.get("ngay_thu", ""), "%d/%m/%Y").isoformat(timespec="seconds")
                    except (TypeError, ValueError):
                        date = _now()
                    self.ds_giao_dich.append(GiaoDichHoiPhi(
                        tx_id, fee_id, member_id, old.get("ten_tv", ""), old.get("so_tien", 0),
                        "Offline", date, "Đã đóng", date, f"RCPT-{old_id}",
                    ))
                    known_tx.add(tx_id)
                    changed = True
        if changed:
            self.luu_du_lieu()

    def luu_du_lieu(self):
        old_fees = LuuTruJSON.doc_file(FILE_KHOAN_THU_HOI_PHI, [])
        old_tx = LuuTruJSON.doc_file(FILE_GIAO_DICH_HOI_PHI, [])
        if not LuuTruJSON.ghi_file(FILE_KHOAN_THU_HOI_PHI, [x.to_dict() for x in self.ds_khoan]):
            return False
        if not LuuTruJSON.ghi_file(FILE_GIAO_DICH_HOI_PHI, [x.to_dict() for x in self.ds_giao_dich]):
            LuuTruJSON.ghi_file(FILE_KHOAN_THU_HOI_PHI, old_fees)
            LuuTruJSON.ghi_file(FILE_GIAO_DICH_HOI_PHI, old_tx)
            return False
        return True

    def tai_lai_du_lieu(self):
        self.ds_khoan = [KhoanThu.from_dict(x) for x in LuuTruJSON.doc_file(FILE_KHOAN_THU_HOI_PHI, [])]
        self.ds_giao_dich = [GiaoDichHoiPhi.from_dict(x) for x in LuuTruJSON.doc_file(FILE_GIAO_DICH_HOI_PHI, [])]

    def _doi_tuong_khoan(self, doi_tuong, ma_sk):
        audience = list(dict.fromkeys(doi_tuong or ["*"]))
        event_name = ""
        if ma_sk:
            event = next((x for x in getattr(self.ql_sk, "ds_sk", []) if x.ma_sk == ma_sk), None)
            if not event:
                return None, "Không tìm thấy sự kiện được liên kết."
            event_name = event.ten_sk
            participants = {x.ma_tv for x in self.ql_sk.ds_dk if x.ma_sk == ma_sk}
            # Phí sự kiện luôn áp dụng cho toàn bộ người đăng ký hiện tại.
            return (["*"], event_name, sorted(participants)), ""
        if "*" not in audience and self.ql_tv:
            valid = {x.ma_dinh_danh for x in self.ql_tv.ds_tv}
            if not set(audience) <= valid:
                return None, "Đối tượng có mã thành viên không tồn tại."
        elif "*" in audience and self.ql_tv:
            # Chụp danh sách thành viên tại thời điểm tạo khoản thu. Thành viên
            # gia nhập sau đó không tự phát sinh công nợ của kỳ đã mở.
            audience = [x.ma_dinh_danh for x in self.ql_tv.ds_tv]
        return (audience, event_name, []), ""

    def thanh_vien_ap_dung(self, fee, include_archived=False):
        if not fee.dang_ap_dung and not include_archived:
            return []
        if fee.ma_sk:
            registered = {x.ma_tv for x in getattr(self.ql_sk, "ds_dk", []) if x.ma_sk == fee.ma_sk}
            if not any(x.ma_sk == fee.ma_sk for x in getattr(self.ql_sk, "ds_sk", [])):
                registered.update(fee.thanh_vien_su_kien)
            ids = registered if "*" in fee.doi_tuong else registered.intersection(fee.doi_tuong)
        elif "*" in fee.doi_tuong:
            ids = {x.ma_dinh_danh for x in getattr(self.ql_tv, "ds_tv", [])}
        else:
            ids = set(fee.doi_tuong)
        # Giữ giao dịch đã tạo trong hồ sơ kể cả khi người đó hủy đăng ký sự kiện.
        ids.update(x.ma_tv for x in self.ds_giao_dich if x.ma_khoan == fee.ma_khoan)
        return [x for x in getattr(self.ql_tv, "ds_tv", []) if x.ma_dinh_danh in ids]

    def ten_su_kien_cua(self, fee):
        event = next((x for x in getattr(self.ql_sk, "ds_sk", []) if x.ma_sk == fee.ma_sk), None)
        return fee.ten_su_kien or (event.ten_sk if event else "Không gắn sự kiện")

    def thong_ke_cong_no(self, ma_khoan=None, bao_gom_tu_nguyen=True):
        fees = [x for x in self.ds_khoan if (ma_khoan is None or x.ma_khoan == ma_khoan)
                and x.dang_ap_dung and (bao_gom_tu_nguyen or x.bat_buoc)]
        rows = []
        da_dong, cho_xac_nhan, chua_dong, tu_choi = set(), set(), set(), set()
        tong_da_thu = 0.0
        tong_con_phai_thu = 0.0
        for fee in fees:
            for member in self.thanh_vien_ap_dung(fee):
                transactions = [x for x in self.ds_giao_dich
                                if x.ma_khoan == fee.ma_khoan and x.ma_tv == member.ma_dinh_danh]
                paid = next((x for x in transactions if x.trang_thai == "Đã đóng"), None)
                latest = max(transactions, key=lambda x: x.ngay_tao) if transactions else None
                if paid:
                    status = "Đã đóng"
                    if fee.bat_buoc:
                        da_dong.add(member.ma_dinh_danh)
                        tong_da_thu += paid.so_tien
                        tong_con_phai_thu += max(0.0, fee.so_tien - paid.so_tien)
                    current = paid
                else:
                    status = latest.trang_thai if latest else "Chưa đóng"
                    if fee.bat_buoc:
                        if status == "Chờ xác nhận":
                            cho_xac_nhan.add(member.ma_dinh_danh)
                        elif status == "Từ chối":
                            tu_choi.add(member.ma_dinh_danh)
                        else:
                            chua_dong.add(member.ma_dinh_danh)
                        tong_con_phai_thu += fee.so_tien
                    current = latest
                rows.append({
                    "ma_khoan": fee.ma_khoan,
                    "ten_khoan": fee.ten,
                    "ma_tv": member.ma_dinh_danh,
                    "ten_tv": member.ho_ten,
                    "so_tien": fee.so_tien,
                    "loai_khoan": fee.loai_khoan,
                    "bat_buoc": fee.bat_buoc,
                    "trang_thai": status,
                    "phuong_thuc": current.phuong_thuc if current else "—",
                    "ma_bien_nhan": paid.ma_bien_nhan if paid else "—",
                })
        return {
            "rows": rows,
            "so_da_dong": len(da_dong),
            "so_cho_xac_nhan": len(cho_xac_nhan),
            "so_chua_dong": len(chua_dong),
            "so_tu_choi": len(tu_choi),
            "tong_da_thu": tong_da_thu,
            "tong_con_phai_thu": tong_con_phai_thu,
        }

    def tao_khoan(self, ten, noi_dung, so_tien, ngay_bat_dau, han_dong, doi_tuong,
                  ma_sk="", loai_khoan=None, bat_buoc=True):
        ten, noi_dung = (ten or "").strip(), (noi_dung or "").strip()
        try:
            so_tien = float(so_tien)
        except (ValueError, TypeError):
            return False, "Số tiền không hợp lệ."
        if not ten or not noi_dung or not math.isfinite(so_tien) or so_tien <= 0:
            return False, "Nhập tên, nội dung và số tiền lớn hơn 0."
        try:
            start = datetime.strptime(ngay_bat_dau, "%d/%m/%Y").date()
            due = datetime.strptime(han_dong, "%d/%m/%Y").date()
        except (TypeError, ValueError):
            return False, "Ngày phải theo định dạng dd/mm/yyyy."
        if due < start:
            return False, "Hạn đóng không được trước ngày bắt đầu."
        loai_khoan = loai_khoan or ("phi_su_kien" if ma_sk else "hoi_phi_dinh_ky")
        if loai_khoan not in ("hoi_phi_dinh_ky", "phi_su_kien", "khoan_thu_khac"):
            return False, "Loại khoản thu không hợp lệ."
        if (loai_khoan == "phi_su_kien") != bool(ma_sk):
            return False, "Phí sự kiện phải gắn đúng một sự kiện; loại thu khác không được gắn sự kiện."
        audience_result, error = self._doi_tuong_khoan(doi_tuong, ma_sk)
        if error:
            return False, error
        audience, event_name, event_members = audience_result
        fee = KhoanThu(_id("FEE"), ten, noi_dung, so_tien, ngay_bat_dau, han_dong,
                       audience, ma_sk, event_name, event_members, loai_khoan, bat_buoc)
        self.ds_khoan.append(fee)
        if not self.luu_du_lieu():
            self.ds_khoan.pop()
            return False, "Không lưu được khoản thu; thao tác đã hoàn tác."
        return True, "Đã tạo khoản thu."

    def cap_nhat_khoan(self, ma_khoan, ten, noi_dung, so_tien, ngay_bat_dau, han_dong,
                       doi_tuong, vai_tro, ma_sk=None, loai_khoan=None, bat_buoc=None):
        if vai_tro != "Admin":
            return False, "Chỉ Admin được sửa khoản thu."
        fee = next((x for x in self.ds_khoan if x.ma_khoan == ma_khoan), None)
        if not fee:
            return False, "Không tìm thấy khoản thu cần sửa."
        if any(x.ma_khoan == ma_khoan for x in self.ds_giao_dich):
            return False, "Khoản thu đã có giao dịch; không thể sửa để bảo toàn lịch sử và biên nhận."
        ten, noi_dung = (ten or "").strip(), (noi_dung or "").strip()
        try:
            so_tien = float(so_tien)
            start = datetime.strptime(ngay_bat_dau, "%d/%m/%Y").date()
            due = datetime.strptime(han_dong, "%d/%m/%Y").date()
        except (TypeError, ValueError):
            return False, "Số tiền hoặc ngày không hợp lệ; ngày dùng định dạng dd/mm/yyyy."
        if not ten or not noi_dung or not math.isfinite(so_tien) or so_tien <= 0:
            return False, "Nhập tên, nội dung và số tiền lớn hơn 0."
        if due < start:
            return False, "Hạn đóng không được trước ngày bắt đầu."
        new_event_id = fee.ma_sk if ma_sk is None else ma_sk
        new_type = loai_khoan or fee.loai_khoan
        new_required = fee.bat_buoc if bat_buoc is None else bool(bat_buoc)
        if new_type not in ("hoi_phi_dinh_ky", "phi_su_kien", "khoan_thu_khac"):
            return False, "Loại khoản thu không hợp lệ."
        if (new_type == "phi_su_kien") != bool(new_event_id):
            return False, "Phí sự kiện phải gắn đúng một sự kiện; loại thu khác không được gắn sự kiện."
        audience_result, error = self._doi_tuong_khoan(doi_tuong, new_event_id)
        if error:
            return False, error
        audience, event_name, event_members = audience_result
        old = (fee.ten, fee.noi_dung, fee.so_tien, fee.ngay_bat_dau, fee.han_dong,
               fee.doi_tuong, fee.ma_sk, fee.ten_su_kien, fee.thanh_vien_su_kien,
               fee.loai_khoan, fee.bat_buoc)
        fee.ten, fee.noi_dung, fee.so_tien = ten, noi_dung, so_tien
        fee.ngay_bat_dau, fee.han_dong, fee.doi_tuong = ngay_bat_dau, han_dong, audience
        fee.ma_sk, fee.ten_su_kien = new_event_id, event_name
        fee.thanh_vien_su_kien = event_members
        fee.loai_khoan, fee.bat_buoc = new_type, new_required
        if not self.luu_du_lieu():
            (fee.ten, fee.noi_dung, fee.so_tien, fee.ngay_bat_dau, fee.han_dong,
             fee.doi_tuong, fee.ma_sk, fee.ten_su_kien, fee.thanh_vien_su_kien,
             fee.loai_khoan, fee.bat_buoc) = old
            return False, "Không lưu được cập nhật; thay đổi đã được hoàn tác."
        return True, "Đã cập nhật khoản thu."

    def xoa_khoan(self, ma_khoan, vai_tro):
        if vai_tro != "Admin":
            return False, "Chỉ Admin được xóa khoản thu."
        fee = next((x for x in self.ds_khoan if x.ma_khoan == ma_khoan), None)
        if not fee:
            return False, "Không tìm thấy khoản thu cần xóa."
        had_transactions = any(x.ma_khoan == ma_khoan for x in self.ds_giao_dich)
        if had_transactions:
            fee.dang_ap_dung = False
        else:
            self.ds_khoan.remove(fee)
        if not self.luu_du_lieu():
            if had_transactions:
                fee.dang_ap_dung = True
            else:
                self.ds_khoan.append(fee)
            return False, "Không lưu được; dữ liệu đã được khôi phục."
        return True, "Khoản thu đã được lưu trữ để giữ lịch sử." if had_transactions else "Đã xóa khoản thu."

    @staticmethod
    def trang_thai_cua(khoan, giao_dich):
        rows = [x for x in giao_dich if x.ma_khoan == khoan.ma_khoan]
        rows.sort(key=lambda x: x.ngay_tao, reverse=True)
        return rows[0].trang_thai if rows else "Chưa đóng"

    def cac_khoan_cua(self, ma_tv):
        return [f for f in self.ds_khoan if any(x.ma_dinh_danh == ma_tv for x in self.thanh_vien_ap_dung(f))]

    def giao_dich_cua(self, ma_tv):
        return sorted((x for x in self.ds_giao_dich if x.ma_tv == ma_tv), key=lambda x: x.ngay_tao, reverse=True)

    def tong_quan(self, ma_tv):
        fees = self.cac_khoan_cua(ma_tv)
        txs = self.giao_dich_cua(ma_tv)
        paid_fees = [fee for fee in fees if fee.bat_buoc and any(
            tx.ma_khoan == fee.ma_khoan and tx.trang_thai == "Đã đóng" for tx in txs
        )]
        latest_by_fee = {}
        for tx in txs:
            current = latest_by_fee.get(tx.ma_khoan)
            if current is None or tx.ngay_tao > current.ngay_tao:
                latest_by_fee[tx.ma_khoan] = tx
        required_fees = [fee for fee in fees if fee.bat_buoc]
        unpaid_fees = [fee for fee in required_fees if fee not in paid_fees]
        voluntary_fees = [fee for fee in fees if not fee.bat_buoc]
        return {
            "tong_phai_dong": sum(fee.so_tien for fee in required_fees),
            "da_dong": sum(fee.so_tien for fee in paid_fees),
            "con_phai_dong": sum(fee.so_tien for fee in unpaid_fees),
            "so_khoan_chua_dong": len(unpaid_fees),
            "so_cho_xac_nhan": sum(latest_by_fee.get(fee.ma_khoan) is not None and latest_by_fee[fee.ma_khoan].trang_thai == "Chờ xác nhận" for fee in unpaid_fees),
            "tu_nguyen": sum(fee.so_tien for fee in voluntary_fees),
        }

    def tao_giao_dich(self, ma_khoan, ma_tv, phuong_thuc, vai_tro, tai_khoan_ma_tv):
        if vai_tro != "SinhVien" or not tai_khoan_ma_tv or ma_tv != tai_khoan_ma_tv:
            return False, "Chỉ chủ tài khoản sinh viên mới được gửi yêu cầu thanh toán của mình."
        fee = next((x for x in self.ds_khoan if x.ma_khoan == ma_khoan), None)
        member = self.ql_tv.tim_theo_ma(ma_tv) if self.ql_tv else None
        if not fee or not member:
            return False, "Không tìm thấy khoản thu hoặc hồ sơ thành viên."
        if ma_tv not in {x.ma_dinh_danh for x in self.thanh_vien_ap_dung(fee)}:
            return False, "Khoản thu này không áp dụng cho bạn."
        today = datetime.now().date()
        try:
            if fee.ngay_bat_dau and today < datetime.strptime(fee.ngay_bat_dau, "%d/%m/%Y").date():
                return False, "Khoản thu chưa đến ngày bắt đầu."
            if fee.han_dong and today > datetime.strptime(fee.han_dong, "%d/%m/%Y").date():
                return False, "Khoản thu đã hết hạn đóng."
        except ValueError:
            return False, "Ngày khoản thu không hợp lệ; Admin cần cập nhật lại."
        if any(x.ma_khoan == ma_khoan and x.ma_tv == ma_tv and x.trang_thai == "Đã đóng" for x in self.ds_giao_dich):
            return False, "Khoản thu này đã được thanh toán."
        if any(x.ma_khoan == ma_khoan and x.ma_tv == ma_tv and x.trang_thai == "Chờ xác nhận" for x in self.ds_giao_dich):
            return False, "Yêu cầu thanh toán đang chờ Admin xác nhận."
        if phuong_thuc not in ("Online", "Offline"):
            return False, "Phương thức thanh toán không hợp lệ."
        now = _now()
        paid = phuong_thuc == "Online"
        tx = GiaoDichHoiPhi(_id("TX"), ma_khoan, ma_tv, member.ho_ten, fee.so_tien, phuong_thuc,
                            now, "Đã đóng" if paid else "Chờ xác nhận",
                            now if paid else "", _id("RCPT") if paid else "")
        self.ds_giao_dich.append(tx)
        if not self.luu_du_lieu():
            self.ds_giao_dich.pop()
            return False, "Không lưu được thanh toán; chưa ghi nhận đã đóng. Vui lòng thử lại."
        return True, tx

    def tao_nhieu_giao_dich_online(self, ma_khoan_list, ma_tv, vai_tro, tai_khoan_ma_tv):
        """Thanh toán nhiều khoản trong một lần xác nhận, ghi tất cả hoặc không ghi khoản nào."""
        if vai_tro != "SinhVien" or not tai_khoan_ma_tv or ma_tv != tai_khoan_ma_tv:
            return False, "Chỉ chủ tài khoản sinh viên mới được thanh toán các khoản của mình."
        member = self.ql_tv.tim_theo_ma(ma_tv) if self.ql_tv else None
        if not member:
            return False, "Không tìm thấy hồ sơ thành viên."
        ids = list(dict.fromkeys(ma_khoan_list or []))
        if not ids:
            return False, "Không có khoản thu nào cần thanh toán."
        fees = []
        for fee_id in ids:
            fee = next((x for x in self.ds_khoan if x.ma_khoan == fee_id and x.dang_ap_dung), None)
            if not fee or ma_tv not in {x.ma_dinh_danh for x in self.thanh_vien_ap_dung(fee)}:
                return False, "Một khoản thu không tồn tại hoặc không áp dụng cho bạn; chưa khoản nào được thanh toán."
            today = datetime.now().date()
            try:
                # Cho phép sinh viên trả trước các khoản bắt buộc trong một lần.
                if fee.han_dong and today > datetime.strptime(fee.han_dong, "%d/%m/%Y").date():
                    return False, f"Khoản '{fee.ten}' đã hết hạn; chưa khoản nào được thanh toán."
            except ValueError:
                return False, f"Ngày của khoản '{fee.ten}' không hợp lệ; chưa khoản nào được thanh toán."
            existing = [x for x in self.ds_giao_dich if x.ma_khoan == fee_id and x.ma_tv == ma_tv]
            if any(x.trang_thai == "Đã đóng" for x in existing):
                return False, f"Khoản '{fee.ten}' đã thanh toán; chưa khoản nào được thanh toán."
            if any(x.trang_thai == "Chờ xác nhận" for x in existing):
                return False, f"Khoản '{fee.ten}' đang chờ Admin xác nhận; chưa khoản nào được thanh toán."
            fees.append(fee)
        now = _now()
        transactions = [GiaoDichHoiPhi(
            _id("TX"), fee.ma_khoan, ma_tv, member.ho_ten, fee.so_tien,
            "Online", now, "Đã đóng", now, _id("RCPT")
        ) for fee in fees]
        self.ds_giao_dich.extend(transactions)
        if not self.luu_du_lieu():
            del self.ds_giao_dich[-len(transactions):]
            return False, "Không lưu được nhóm thanh toán; đã hoàn tác toàn bộ giao dịch."
        return True, transactions

    def xu_ly_offline(self, ma_giao_dich, vai_tro, xac_nhan, ly_do=""):
        if vai_tro != "Admin":
            return False, "Chỉ Admin mới được xác nhận hoặc từ chối thanh toán tiền mặt."
        tx = next((x for x in self.ds_giao_dich if x.ma_giao_dich == ma_giao_dich), None)
        if not tx or tx.phuong_thuc != "Offline" or tx.trang_thai != "Chờ xác nhận":
            return False, "Không tìm thấy yêu cầu offline đang chờ xác nhận."
        old = (tx.trang_thai, tx.ngay_xac_nhan, tx.ma_bien_nhan, tx.ly_do_tu_choi)
        tx.ngay_xac_nhan = _now()
        tx.trang_thai = "Đã đóng" if xac_nhan else "Từ chối"
        tx.ma_bien_nhan = _id("RCPT") if xac_nhan else ""
        tx.ly_do_tu_choi = "" if xac_nhan else (ly_do or "Không ghi rõ lý do").strip()
        if not self.luu_du_lieu():
            tx.trang_thai, tx.ngay_xac_nhan, tx.ma_bien_nhan, tx.ly_do_tu_choi = old
            return False, "Không lưu được kết quả xử lý; dữ liệu đã được hoàn tác."
        return True, "Đã xác nhận khoản tiền mặt." if xac_nhan else "Đã từ chối; sinh viên có thể gửi yêu cầu mới."

    def ghi_nhan_offline_admin(self, ma_khoan, ma_tv, vai_tro):
        """Admin ghi nhận tiền mặt đã nhận trực tiếp, không cần sinh viên tự xác nhận."""
        if vai_tro != "Admin":
            return False, "Chỉ Admin mới được ghi nhận tiền mặt đã nhận."
        fee = next((x for x in self.ds_khoan if x.ma_khoan == ma_khoan and x.dang_ap_dung), None)
        member = self.ql_tv.tim_theo_ma(ma_tv) if self.ql_tv else None
        if not fee or not member:
            return False, "Không tìm thấy khoản thu hoặc thành viên."
        if ma_tv not in {x.ma_dinh_danh for x in self.thanh_vien_ap_dung(fee)}:
            return False, "Thành viên không thuộc đối tượng của khoản thu này."
        existing = [x for x in self.ds_giao_dich if x.ma_khoan == ma_khoan and x.ma_tv == ma_tv]
        if any(x.trang_thai == "Đã đóng" for x in existing):
            return False, "Khoản thu này đã được thanh toán, không thể ghi nhận trùng."
        pending = next((x for x in existing if x.phuong_thuc == "Offline" and x.trang_thai == "Chờ xác nhận"), None)
        if pending:
            ok, message = self.xu_ly_offline(pending.ma_giao_dich, vai_tro, True)
            return (True, pending) if ok else (False, message)
        now = _now()
        tx = GiaoDichHoiPhi(_id("TX"), ma_khoan, ma_tv, member.ho_ten, fee.so_tien,
                            "Offline", now, "Đã đóng", now, _id("RCPT"))
        self.ds_giao_dich.append(tx)
        if not self.luu_du_lieu():
            self.ds_giao_dich.pop()
            return False, "Không lưu được giao dịch tiền mặt; thay đổi đã được hoàn tác."
        return True, tx

    def bien_nhan(self, tx):
        fee = next((x for x in self.ds_khoan if x.ma_khoan == tx.ma_khoan), None)
        event_name = self.ten_su_kien_cua(fee) if fee else "Không gắn sự kiện"
        type_name = {"hoi_phi_dinh_ky": "Hội phí định kỳ", "phi_su_kien": "Phí tham gia sự kiện", "khoan_thu_khac": "Khoản thu khác"}.get(fee.loai_khoan, fee.loai_khoan) if fee else "Không xác định"
        return "\n".join((
            "CÂU LẠC BỘ SINH VIÊN", f"Mã biên nhận: {tx.ma_bien_nhan or '(chưa phát hành)'}",
            f"Mã giao dịch: {tx.ma_giao_dich}", f"Mã sinh viên: {tx.ma_tv}",
            f"Họ tên: {tx.ten_tv}", f"Khoản thu: {fee.ten if fee else tx.ma_khoan}",
            f"Loại khoản thu: {type_name}", f"Sự kiện: {event_name}",
            f"Số tiền: {tx.so_tien:,.0f} VNĐ", f"Hình thức: {tx.phuong_thuc}",
            f"Ngày giờ thanh toán: {tx.ngay_xac_nhan or tx.ngay_tao}",
            f"Trạng thái: {tx.trang_thai}",
        ))

    def xuat_bien_nhan(self, tx, parent=None):
        if tx.trang_thai != "Đã đóng" or not tx.ma_bien_nhan:
            messagebox.showinfo("Biên nhận", "Biên nhận chỉ được phát hành sau khi khoản thu đã xác nhận.", parent=parent)
            return
        path = filedialog.asksaveasfilename(parent=parent, title="Lưu biên nhận", defaultextension=".txt",
                                            initialfile=f"{tx.ma_bien_nhan}.txt", filetypes=[("Tệp văn bản", "*.txt")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.bien_nhan(tx))
            messagebox.showinfo("Biên nhận", "Đã xuất biên nhận.", parent=parent)
        except OSError as exc:
            messagebox.showerror("Lỗi xuất biên nhận", str(exc), parent=parent)


class TabHoiPhiAdmin(ttk.Frame):
    def __init__(self, master, ql_thanh_vien, ql_su_kien=None):
        super().__init__(master, padding=10)
        self.ql_sk = ql_su_kien
        self.service = QuanLyThanhToanHoiPhi(ql_thanh_vien, ql_su_kien)
        self.ql_tv = ql_thanh_vien
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True)
        self._tao_tab_tong_quan()
        self._tao_tab_khoan()
        self._tao_tab_giao_dich()
        self._tao_tab_tinh_hinh()
        self.selected_fee_id = None
        self.nb.bind("<<NotebookTabChanged>>", lambda _event: self.tai_thanh_vien_theo_khoan())
        self.tai_du_lieu()

    def _tao_tab_tong_quan(self):
        tab = ttk.Frame(self.nb, padding=12); self.nb.add(tab, text="Tổng quan")
        self.overview_cards = {}
        cards = ttk.Frame(tab); cards.pack(fill="x", pady=(0, 10))
        for key, title in (("fees", "Số khoản thu"), ("due", "Phải thu bắt buộc"),
                           ("paid", "Đã thu"), ("remaining", "Còn phải thu"),
                           ("pending", "Chờ xác nhận")):
            box = ttk.LabelFrame(cards, text=title, padding=10); box.pack(side="left", fill="x", expand=True, padx=4)
            value = ttk.Label(box, text="0", font=("Segoe UI", 13, "bold")); value.pack()
            self.overview_cards[key] = value
        self.overview_breakdown = ttk.Label(tab, text="Bắt buộc: 0 VNĐ   |   Tự nguyện: 0 VNĐ", font=("Segoe UI", 10, "bold"))
        self.overview_breakdown.pack(anchor="w", pady=(0, 8))
        chart_box = ttk.LabelFrame(tab, text="Thống kê thu theo khoản", padding=8); chart_box.pack(fill="both", expand=True)
        self.chart_canvas = tk.Canvas(chart_box, background="white", height=300, highlightthickness=0)
        self.chart_canvas.pack(fill="both", expand=True)
        self.chart_canvas.bind("<Configure>", lambda _e: self.ve_bieu_do())

    def cap_nhat_tong_quan(self):
        active = [f for f in self.service.ds_khoan if f.dang_ap_dung]
        req = self.service.thong_ke_cong_no(bao_gom_tu_nguyen=False)
        voluntary_due = sum(f.so_tien * len(self.service.thanh_vien_ap_dung(f)) for f in active if not f.bat_buoc)
        voluntary_paid = sum(t.so_tien for t in self.service.ds_giao_dich if t.trang_thai == "Đã đóng" and any(
            f.ma_khoan == t.ma_khoan and not f.bat_buoc for f in active))
        self.overview_cards["fees"].config(text=str(len(active)))
        self.overview_cards["due"].config(text=f"{req['tong_da_thu'] + req['tong_con_phai_thu']:,.0f} VNĐ")
        self.overview_cards["paid"].config(text=f"{req['tong_da_thu']:,.0f} VNĐ")
        self.overview_cards["remaining"].config(text=f"{req['tong_con_phai_thu']:,.0f} VNĐ")
        self.overview_cards["pending"].config(text=str(sum(t.trang_thai == "Chờ xác nhận" for t in self.service.ds_giao_dich)))
        self.overview_breakdown.config(text=(
            f"Bắt buộc — phải thu: {req['tong_da_thu'] + req['tong_con_phai_thu']:,.0f} VNĐ, đã thu: {req['tong_da_thu']:,.0f} VNĐ, còn: {req['tong_con_phai_thu']:,.0f} VNĐ"
            f"     |     Tự nguyện — dự kiến: {voluntary_due:,.0f} VNĐ, đã nhận: {voluntary_paid:,.0f} VNĐ"
        ))
        self.ve_bieu_do()

    def ve_bieu_do(self):
        if not hasattr(self, "chart_canvas"):
            return
        canvas = self.chart_canvas; canvas.delete("all")
        width, height = max(canvas.winfo_width(), 360), max(canvas.winfo_height(), 180)
        active = [f for f in self.service.ds_khoan if f.dang_ap_dung]
        if not active:
            canvas.create_text(width // 2, height // 2, text="Chưa có khoản thu", fill="#64748b")
            return
        received = [sum(t.so_tien for t in self.service.ds_giao_dich if t.ma_khoan == f.ma_khoan and t.trang_thai == "Đã đóng") for f in active]
        max_value = max(received + [1]); gap = 16; plot_w = max(100, width - 50); plot_h = max(60, height - 70)
        bar_w = max(18, (plot_w - gap * (len(active) + 1)) // len(active))
        for i, fee in enumerate(active):
            x0 = gap + i * (bar_w + gap); bar_h = int(plot_h * received[i] / max_value)
            canvas.create_rectangle(x0, plot_h - bar_h + 10, x0 + bar_w, plot_h + 10, fill="#3283e8", outline="")
            canvas.create_text(x0 + bar_w / 2, plot_h - bar_h, text=f"{received[i]:,.0f}", anchor="s", fill="#172f53")
            canvas.create_text(x0 + bar_w / 2, plot_h + 28, text=fee.ten[:14], width=bar_w + 18, fill="#34445c")

    def _tao_tab_khoan(self):
        host = ttk.Frame(self.nb); self.nb.add(host, text="Khoản thu")
        scroll_canvas = tk.Canvas(host, highlightthickness=0, borderwidth=0)
        scroll_bar = ttk.Scrollbar(host, orient="vertical", command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=scroll_bar.set)
        scroll_bar.pack(side="right", fill="y"); scroll_canvas.pack(side="left", fill="both", expand=True)
        tab = ttk.Frame(scroll_canvas, padding=8)
        window_id = scroll_canvas.create_window((0, 0), window=tab, anchor="nw")
        tab.bind("<Configure>", lambda _e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
        scroll_canvas.bind("<Configure>", lambda event: scroll_canvas.itemconfigure(window_id, width=event.width))
        self.lbl_global_totals = ttk.Label(tab, text="Tổng phải thu: 0 VNĐ | Đã thu: 0 VNĐ | Còn phải thu: 0 VNĐ", font=("Segoe UI", 10, "bold"))
        self.lbl_global_totals.pack(anchor="w", pady=(0, 6))
        form = ttk.LabelFrame(tab, text="Tạo khoản thu mới", padding=8); form.pack(fill="x")
        self.entries = {}
        fields = (("ten", "Tên khoản thu"), ("noi_dung", "Nội dung"), ("so_tien", "Số tiền (VNĐ)"),
                  ("ngay_bat_dau", "Bắt đầu (dd/mm/yyyy)"), ("han_dong", "Hạn đóng (dd/mm/yyyy)"))
        for i, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i // 3 * 2, column=i % 3, sticky="w", padx=4)
            ent = ttk.Entry(form, width=25); ent.grid(row=i // 3 * 2 + 1, column=i % 3, sticky="ew", padx=4, pady=(0, 6))
            self.entries[key] = ent
            form.columnconfigure(i % 3, weight=1)
        ttk.Label(form, text="Loại khoản thu:").grid(row=4, column=0, sticky="w", padx=4, pady=3)
        self.type_labels = {"Hội phí định kỳ": "hoi_phi_dinh_ky", "Phí tham gia sự kiện": "phi_su_kien", "Khoản thu khác": "khoan_thu_khac"}
        self.cbo_type = ttk.Combobox(form, state="readonly", values=list(self.type_labels), width=30)
        self.cbo_type.set("Hội phí định kỳ"); self.cbo_type.grid(row=4, column=1, sticky="ew", padx=4, pady=3)
        self.cbo_type.bind("<<ComboboxSelected>>", self.cap_nhat_loai_form)
        self.var_required = tk.BooleanVar(value=True)
        ttk.Checkbutton(form, text="Bắt buộc (bỏ chọn = tự nguyện)", variable=self.var_required).grid(row=4, column=2, sticky="w", padx=4)
        self.lbl_event = ttk.Label(form, text="Sự kiện:")
        self.lbl_event.grid(row=5, column=0, sticky="w", padx=4, pady=3)
        self.cbo_event = ttk.Combobox(form, state="readonly", width=54)
        self.cbo_event.grid(row=5, column=1, columnspan=2, sticky="ew", padx=4, pady=3)
        self.cbo_event.bind("<<ComboboxSelected>>", self.loc_doi_tuong_su_kien)
        self.tai_danh_sach_su_kien()
        self.var_custom_audience = tk.BooleanVar(value=False)
        self.chk_custom_audience = ttk.Checkbutton(form, text="Chọn thành viên riêng (mặc định: toàn bộ thành viên)",
            variable=self.var_custom_audience, command=self.cap_nhat_loai_form)
        self.chk_custom_audience.grid(row=6, column=0, columnspan=3, sticky="w", padx=4, pady=2)
        self.target_label = ttk.Label(form, text="Đối tượng áp dụng:")
        self.target_label.grid(row=7, column=0, columnspan=3, sticky="w", padx=4)
        self.target_tree = ttk.Treeview(form, columns=("ma", "ten", "ban"), show="headings", selectmode="extended", height=3)
        for col, title, width in (("ma", "Mã TV", 100), ("ten", "Họ tên", 220), ("ban", "Ban", 180)):
            self.target_tree.heading(col, text=title); self.target_tree.column(col, width=width)
        self.target_tree.grid(row=8, column=0, columnspan=3, sticky="ew", padx=4, pady=3)
        actions = ttk.Frame(form); actions.grid(row=9, column=0, columnspan=3, sticky="w", padx=4, pady=3)
        ttk.Button(actions, text="Tạo khoản thu", command=self.tao_khoan).pack(side="left", padx=(0, 4))
        ttk.Button(actions, text="Lưu sửa", command=self.sua_khoan).pack(side="left", padx=4)
        ttk.Button(actions, text="Xóa khoản thu", command=self.xoa_khoan).pack(side="left", padx=4)
        ttk.Button(actions, text="Làm mới", command=self.lam_moi_form_khoan).pack(side="left", padx=4)
        filters = ttk.Frame(tab); filters.pack(fill="x", pady=(8, 2))
        ttk.Label(filters, text="Tìm khoản thu:").pack(side="left")
        self.fee_search = ttk.Entry(filters, width=28); self.fee_search.pack(side="left", padx=5)
        self.fee_search.bind("<KeyRelease>", lambda _e: self.tai_du_lieu())
        ttk.Label(filters, text="Lọc loại:").pack(side="left", padx=(8, 2))
        self.fee_filter = ttk.Combobox(filters, state="readonly", values=("Tất cả", *self.type_labels.keys()), width=24)
        self.fee_filter.set("Tất cả"); self.fee_filter.pack(side="left")
        self.fee_filter.bind("<<ComboboxSelected>>", lambda _e: self.tai_du_lieu())
        self.khoan_tree = ttk.Treeview(tab, columns=("ma", "ten", "type", "event", "tien", "han", "doi_tuong", "count", "expected", "da", "chua"), show="headings", height=8)
        for col, title, width in (("ma", "Mã khoản", 125), ("ten", "Khoản thu", 170), ("type", "Loại", 135), ("event", "Sự kiện", 150), ("tien", "Mỗi người", 100), ("han", "Hạn đóng", 105), ("doi_tuong", "Đối tượng", 160), ("count", "Số người", 75), ("expected", "Dự kiến thu", 110), ("da", "Đã đóng", 70), ("chua", "Chưa đóng", 75)):
            self.khoan_tree.heading(col, text=title); self.khoan_tree.column(col, width=width, anchor="center")
        self.khoan_tree.pack(fill="both", expand=True, pady=(8, 0))
        self.khoan_tree.bind("<<TreeviewSelect>>", self.chon_khoan)
        self.cap_nhat_loai_form()

    def _tao_tab_giao_dich(self):
        tab = ttk.Frame(self.nb, padding=8); self.nb.add(tab, text="Giao dịch")
        filters = ttk.Frame(tab); filters.pack(fill="x", pady=(0, 6))
        ttk.Label(filters, text="Tìm:").pack(side="left")
        self.tx_search = ttk.Entry(filters, width=24); self.tx_search.pack(side="left", padx=4)
        self.tx_search.bind("<KeyRelease>", lambda _e: self.tai_du_lieu())
        ttk.Label(filters, text="Trạng thái:").pack(side="left", padx=(6, 2))
        self.tx_status = ttk.Combobox(filters, state="readonly", width=18, values=("Tất cả", "Chưa đóng", "Chờ xác nhận", "Đã đóng", "Từ chối")); self.tx_status.set("Tất cả"); self.tx_status.pack(side="left")
        self.tx_status.bind("<<ComboboxSelected>>", lambda _e: self.tai_du_lieu())
        ttk.Label(filters, text="Loại:").pack(side="left", padx=(6, 2))
        self.tx_type = ttk.Combobox(filters, state="readonly", width=21, values=("Tất cả", *self.type_labels.keys())); self.tx_type.set("Tất cả"); self.tx_type.pack(side="left")
        self.tx_type.bind("<<ComboboxSelected>>", lambda _e: self.tai_du_lieu())
        ttk.Label(filters, text="Ngày (YYYY-MM-DD):").pack(side="left", padx=(6, 2))
        self.tx_day = ttk.Entry(filters, width=12); self.tx_day.pack(side="left")
        self.tx_day.bind("<KeyRelease>", lambda _e: self.tai_du_lieu())
        self.tx_tree = ttk.Treeview(tab, columns=("id", "member", "name", "fee", "amount", "method", "time", "status", "receipt"), show="headings", height=16)
        for col, title, width in (("id", "Mã giao dịch", 150), ("member", "Mã TV", 80), ("name", "Họ tên", 150), ("fee", "Khoản thu", 170), ("amount", "Số tiền", 100), ("method", "Hình thức", 90), ("time", "Ngày tạo", 150), ("status", "Trạng thái", 120), ("receipt", "Biên nhận", 130)):
            self.tx_tree.heading(col, text=title); self.tx_tree.column(col, width=width, anchor="center")
        self.tx_tree.pack(fill="both", expand=True)
        row = ttk.Frame(tab); row.pack(fill="x", pady=6)
        ttk.Button(row, text="Xác nhận đã nhận tiền mặt", command=self.xac_nhan).pack(side="left", padx=4)
        ttk.Button(row, text="Từ chối yêu cầu", command=self.tu_choi).pack(side="left", padx=4)
        ttk.Button(row, text="Xem biên nhận", command=self.xem_bien_nhan).pack(side="left", padx=4)
        ttk.Button(row, text="Xuất biên nhận", command=self.xuat_bien_nhan).pack(side="left", padx=4)
        ttk.Button(row, text="Làm mới giao dịch", command=self.lam_moi_giao_dich).pack(side="right", padx=4)

    def lam_moi_giao_dich(self):
        self.service.tai_lai_du_lieu()
        self.tai_du_lieu()

    def _tao_tab_tinh_hinh(self):
        tab = ttk.Frame(self.nb, padding=8); self.nb.add(tab, text="Đã đóng / Chưa đóng")
        filters = ttk.Frame(tab); filters.pack(fill="x", pady=(0, 5))
        ttk.Label(filters, text="Trạng thái thành viên:").pack(side="left")
        self.member_status_filter = ttk.Combobox(filters, state="readonly", width=22,
            values=("Tất cả", "Đã đóng", "Chờ xác nhận", "Chưa đóng", "Từ chối"))
        self.member_status_filter.set("Tất cả"); self.member_status_filter.pack(side="left", padx=5)
        self.member_status_filter.bind("<<ComboboxSelected>>", lambda _e: self.tai_thanh_vien_theo_khoan())
        self.lbl_fee_scope = ttk.Label(tab, text="Khoản đang xem: Tất cả khoản thu", font=("Segoe UI", 12, "bold"))
        self.lbl_fee_scope.pack(anchor="w", pady=(0, 6))
        self.lbl_member_counts = ttk.Label(tab, text="Đã đóng: 0 | Chờ xác nhận: 0 | Chưa đóng: 0 | Từ chối: 0", font=("Segoe UI", 10, "bold"))
        self.lbl_member_counts.pack(anchor="w", pady=(0, 4))
        self.lbl_totals = ttk.Label(tab, text="Tổng số tiền đã thu: 0 VNĐ | Tổng số tiền còn phải thu: 0 VNĐ", font=("Segoe UI", 10, "bold"))
        self.lbl_totals.pack(anchor="w", pady=(0, 8))
        actions = ttk.Frame(tab); actions.pack(fill="x", pady=(0, 6))
        ttk.Button(actions, text="Ghi nhận tiền mặt đã nhận", command=self.ghi_nhan_tien_mat).pack(side="left")
        ttk.Label(actions, text="Chưa đóng được tính tự động khi chưa có thanh toán xác nhận.").pack(side="left", padx=10)
        list_frame = ttk.Frame(tab); list_frame.pack(fill="both", expand=True)
        self.member_tree = ttk.Treeview(list_frame, columns=("ma_khoan", "ten_khoan", "type", "ma", "ten", "tien", "status", "method", "receipt"), show="headings", height=12)
        for col, title, width in (("ma_khoan", "Mã khoản thu", 150), ("ten_khoan", "Khoản thu", 180), ("type", "Loại", 130), ("ma", "Mã TV", 90), ("ten", "Họ tên", 170), ("tien", "Phải đóng (VNĐ)", 120), ("status", "Trạng thái", 130), ("method", "Hình thức", 100), ("receipt", "Biên nhận", 150)):
            self.member_tree.heading(col, text=title); self.member_tree.column(col, width=width)
        member_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.member_tree.yview)
        self.member_tree.configure(yscrollcommand=member_scroll.set)
        self.member_tree.pack(side="left", fill="both", expand=True)
        member_scroll.pack(side="right", fill="y")

    def tai_danh_sach_su_kien(self):
        self.event_labels = {"Không gắn sự kiện": ""}
        if self.ql_sk:
            for event in self.ql_sk.ds_sk:
                label = f"{event.ma_sk} - {event.ten_sk}"
                self.event_labels[label] = event.ma_sk
        if hasattr(self, "cbo_event"):
            current = self.cbo_event.get()
            self.cbo_event.configure(values=list(self.event_labels))
            self.cbo_event.set(current if current in self.event_labels else "Không gắn sự kiện")

    def cap_nhat_loai_form(self, _event=None):
        is_event_fee = self.type_labels.get(self.cbo_type.get()) == "phi_su_kien"
        if is_event_fee:
            self.lbl_event.grid(); self.cbo_event.grid()
            self.chk_custom_audience.grid_remove()
            self.target_label.config(text="Thành viên đăng ký sự kiện (được áp dụng tự động):")
            self.target_label.grid(); self.target_tree.grid()
        else:
            self.lbl_event.grid_remove(); self.cbo_event.grid_remove()
            self.cbo_event.set("Không gắn sự kiện")
            self.chk_custom_audience.grid()
            if self.var_custom_audience.get():
                self.target_label.config(text="Thành viên được chọn:")
                self.target_label.grid(); self.target_tree.grid()
            else:
                self.target_label.grid_remove(); self.target_tree.grid_remove()
        self.tai_doi_tuong()

    def ma_su_kien_chon(self):
        return getattr(self, "event_labels", {}).get(self.cbo_event.get(), "")

    def tai_doi_tuong(self, selected_ids=None):
        selected_ids = set(selected_ids or [])
        self.target_tree.delete(*self.target_tree.get_children())
        event_id = self.ma_su_kien_chon()
        if event_id and self.ql_sk:
            member_ids = {x.ma_tv for x in self.ql_sk.ds_dk if x.ma_sk == event_id}
            members = [x for x in self.ql_tv.ds_tv if x.ma_dinh_danh in member_ids]
        else:
            members = self.ql_tv.ds_tv
        for tv in members:
            self.target_tree.insert("", "end", iid=tv.ma_dinh_danh,
                                    values=(tv.ma_dinh_danh, tv.ho_ten, tv.ban))
            if tv.ma_dinh_danh in selected_ids:
                self.target_tree.selection_add(tv.ma_dinh_danh)

    def loc_doi_tuong_su_kien(self, _event=None):
        self.tai_doi_tuong()

    def tai_du_lieu(self):
        selected_fee_id = self.selected_fee_id
        for tree in (self.target_tree, self.khoan_tree, self.tx_tree):
            tree.delete(*tree.get_children())
        self.tai_danh_sach_su_kien()
        self.tai_doi_tuong()
        fees = {f.ma_khoan: f for f in self.service.ds_khoan}
        search = self.fee_search.get().strip().casefold() if hasattr(self, "fee_search") else ""
        type_filter = self.type_labels.get(self.fee_filter.get()) if hasattr(self, "fee_filter") else None
        for fee in self.service.ds_khoan:
            if not fee.dang_ap_dung:
                continue
            if search and search not in f"{fee.ma_khoan} {fee.ten} {fee.noi_dung}".casefold():
                continue
            if type_filter and fee.loai_khoan != type_filter:
                continue
            population = self.service.thanh_vien_ap_dung(fee)
            paid = sum(any(t.ma_khoan == fee.ma_khoan and t.ma_tv == x.ma_dinh_danh and t.trang_thai == "Đã đóng" for t in self.service.ds_giao_dich) for x in population)
            event_name = self.service.ten_su_kien_cua(fee) if fee.ma_sk else "—"
            if fee.ma_sk and "*" in fee.doi_tuong:
                audience_label = "Người đăng ký sự kiện"
            elif "*" in fee.doi_tuong:
                audience_label = "Tất cả"
            else:
                audience_label = f"{len(fee.doi_tuong)} thành viên"
            expected = fee.so_tien * len(population)
            self.khoan_tree.insert("", "end", iid=fee.ma_khoan, values=(fee.ma_khoan, fee.ten,
                {"hoi_phi_dinh_ky": "Hội phí định kỳ", "phi_su_kien": "Phí sự kiện", "khoan_thu_khac": "Khoản thu khác"}.get(fee.loai_khoan, fee.loai_khoan),
                event_name, f"{fee.so_tien:,.0f}", fee.han_dong or "—", audience_label, len(population), f"{expected:,.0f}", paid, len(population)-paid))
        visible_fee_ids = set(self.khoan_tree.get_children())
        self.selected_fee_id = selected_fee_id if selected_fee_id in visible_fee_ids else None
        if self.selected_fee_id:
            self.khoan_tree.selection_set(self.selected_fee_id)
            self.khoan_tree.focus(self.selected_fee_id)
        overall = self.service.thong_ke_cong_no()
        self.lbl_global_totals.config(text=f"Tổng phải thu: {overall['tong_da_thu']+overall['tong_con_phai_thu']:,.0f} VNĐ | Đã thu: {overall['tong_da_thu']:,.0f} VNĐ | Còn phải thu: {overall['tong_con_phai_thu']:,.0f} VNĐ")
        tx_search = self.tx_search.get().strip().casefold() if hasattr(self, "tx_search") else ""
        tx_status = self.tx_status.get() if hasattr(self, "tx_status") else "Tất cả"
        tx_type = self.tx_type.get() if hasattr(self, "tx_type") else "Tất cả"
        tx_day = self.tx_day.get().strip() if hasattr(self, "tx_day") else ""
        for tx in self.service.ds_giao_dich:
            fee = fees.get(tx.ma_khoan)
            if tx_search and tx_search not in f"{tx.ma_giao_dich} {tx.ma_tv} {tx.ten_tv} {fee.ten if fee else tx.ma_khoan}".casefold():
                continue
            if tx_status != "Tất cả" and tx.trang_thai != tx_status:
                continue
            if tx_type != "Tất cả" and fee and fee.loai_khoan != self.type_labels.get(tx_type):
                continue
            if tx_day and not tx.ngay_tao.startswith(tx_day):
                continue
            self.tx_tree.insert("", "end", iid=tx.ma_giao_dich, values=(tx.ma_giao_dich, tx.ma_tv, tx.ten_tv, fee.ten if fee else tx.ma_khoan, f"{tx.so_tien:,.0f}", tx.phuong_thuc, tx.ngay_tao.replace("T", " "), tx.trang_thai, tx.ma_bien_nhan or "—"))
        self.tai_thanh_vien_theo_khoan()
        self.cap_nhat_tong_quan()

    def chon_khoan(self, _event=None):
        selected = self.khoan_tree.selection()
        fee = next((x for x in self.service.ds_khoan if selected and x.ma_khoan == selected[0]), None)
        if not fee:
            self.selected_fee_id = None
            self.tai_thanh_vien_theo_khoan()
            return
        self.selected_fee_id = fee.ma_khoan
        self.tai_thanh_vien_theo_khoan()
        self.editing_fee_id = fee.ma_khoan
        for key, value in (("ten", fee.ten), ("noi_dung", fee.noi_dung), ("so_tien", f"{fee.so_tien:g}"),
                           ("ngay_bat_dau", fee.ngay_bat_dau), ("han_dong", fee.han_dong)):
            ent = self.entries[key]; ent.delete(0, tk.END); ent.insert(0, value)
        event = next((x for x in getattr(self.ql_sk, "ds_sk", []) if x.ma_sk == fee.ma_sk), None)
        event_label = f"{event.ma_sk} - {event.ten_sk}" if event else "Không gắn sự kiện"
        self.cbo_event.set(event_label if event_label in self.event_labels else "Không gắn sự kiện")
        type_label = next((label for label, code in self.type_labels.items() if code == fee.loai_khoan), "Hội phí định kỳ")
        self.cbo_type.set(type_label); self.var_required.set(fee.bat_buoc)
        self.var_custom_audience.set("*" not in fee.doi_tuong and fee.loai_khoan != "phi_su_kien")
        self.cap_nhat_loai_form()
        self.tai_doi_tuong([] if "*" in fee.doi_tuong else fee.doi_tuong)

    def lam_moi_form_khoan(self):
        self.editing_fee_id = None
        for ent in self.entries.values(): ent.delete(0, tk.END)
        self.target_tree.selection_remove(self.target_tree.selection())
        self.khoan_tree.selection_remove(self.khoan_tree.selection())
        self.selected_fee_id = None
        self.cbo_event.set("Không gắn sự kiện")
        self.cbo_type.set("Hội phí định kỳ"); self.var_required.set(True); self.var_custom_audience.set(False); self.cap_nhat_loai_form()
        self.tai_doi_tuong()
        self.tai_thanh_vien_theo_khoan()

    def tai_thanh_vien_theo_khoan(self):
        if not hasattr(self, "member_tree"):
            return
        self.member_tree.delete(*self.member_tree.get_children())
        selected = self.khoan_tree.selection()
        fee_id = selected[0] if selected else self.selected_fee_id
        fee = next((x for x in self.service.ds_khoan if fee_id and x.ma_khoan == fee_id), None)
        self.selected_fee_id = fee.ma_khoan if fee else None
        summary = self.service.thong_ke_cong_no(self.selected_fee_id)
        self.lbl_fee_scope.config(text=f"Khoản đang xem: {fee.ten} ({fee.ma_khoan})" if fee else "Khoản đang xem: Tất cả khoản thu")
        self.lbl_member_counts.config(text=(
            f"Số thành viên đã đóng: {summary['so_da_dong']}  |  "
            f"Số thành viên chờ xác nhận: {summary['so_cho_xac_nhan']}  |  "
            f"Số thành viên chưa đóng: {summary['so_chua_dong']}  |  "
            f"Từ chối: {summary['so_tu_choi']}"
        ))
        self.lbl_totals.config(text=(
            f"Tổng số tiền đã thu: {summary['tong_da_thu']:,.0f} VNĐ  |  "
            f"Tổng số tiền còn phải thu: {summary['tong_con_phai_thu']:,.0f} VNĐ"
        ))
        for row in summary["rows"]:
            status_filter = self.member_status_filter.get() if hasattr(self, "member_status_filter") else "Tất cả"
            if status_filter != "Tất cả" and row["trang_thai"] != status_filter:
                continue
            self.member_tree.insert("", "end", values=(
                row["ma_khoan"], row["ten_khoan"],
                {"hoi_phi_dinh_ky": "Hội phí định kỳ", "phi_su_kien": "Phí sự kiện", "khoan_thu_khac": "Khoản thu khác"}.get(row["loai_khoan"], row["loai_khoan"]),
                row["ma_tv"], row["ten_tv"],
                f"{row['so_tien']:,.0f}", row["trang_thai"], row["phuong_thuc"], row["ma_bien_nhan"],
            ))

    def ghi_nhan_tien_mat(self):
        selected = self.member_tree.selection()
        if not selected:
            messagebox.showwarning("Chọn thành viên", "Chọn khoản thu/thành viên trong danh sách trước.", parent=self)
            return
        values = self.member_tree.item(selected[0], "values")
        ma_khoan, ma_tv, name, amount, status = values[0], values[3], values[4], values[5], values[6]
        if status == "Đã đóng":
            messagebox.showinfo("Hội phí", "Khoản thu này đã được ghi nhận là đã đóng.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận đã nhận tiền mặt",
                f"Xác nhận CLB đã nhận {amount} VNĐ từ {name} ({ma_tv})?\n\nKhoản thu: {values[1]}", parent=self):
            return
        ok, result = self.service.ghi_nhan_offline_admin(ma_khoan, ma_tv, "Admin")
        if not ok:
            messagebox.showerror("Không ghi nhận được", result, parent=self)
            return
        messagebox.showinfo("Đã ghi nhận", f"Đã ghi nhận tiền mặt. Mã giao dịch: {result.ma_giao_dich}\nMã biên nhận: {result.ma_bien_nhan}", parent=self)
        self.tai_du_lieu()

    def tao_khoan(self):
        if getattr(self, "editing_fee_id", None):
            messagebox.showinfo("Tạo khoản mới", "Đang chọn khoản để sửa. Bấm Làm mới trước khi tạo khoản mới.", parent=self)
            return
        selected_type = self.type_labels.get(self.cbo_type.get())
        selected = [self.target_tree.item(i, "values")[0] for i in self.target_tree.selection()] if selected_type == "phi_su_kien" or self.var_custom_audience.get() else []
        if selected_type != "phi_su_kien" and self.var_custom_audience.get() and not selected:
            messagebox.showwarning("Chọn đối tượng", "Hãy chọn ít nhất một thành viên hoặc bỏ chọn chế độ chọn riêng.", parent=self); return
        audience = selected
        e = self.entries
        ok, msg = self.service.tao_khoan(*(e[k].get().strip() for k in ("ten", "noi_dung", "so_tien", "ngay_bat_dau", "han_dong")), audience,
                                          self.ma_su_kien_chon() if selected_type == "phi_su_kien" else "",
                                          selected_type, self.var_required.get())
        if ok:
            for ent in e.values(): ent.delete(0, tk.END)
            self.tai_du_lieu()
            self.editing_fee_id = None
            messagebox.showinfo("Khoản thu", msg, parent=self)
        else: messagebox.showerror("Không tạo được", msg, parent=self)

    def sua_khoan(self):
        fee_id = getattr(self, "editing_fee_id", None)
        if not fee_id:
            messagebox.showwarning("Chọn khoản thu", "Chọn khoản cần sửa trong danh sách trước.", parent=self)
            return
        selected_type = self.type_labels.get(self.cbo_type.get())
        selected = [self.target_tree.item(i, "values")[0] for i in self.target_tree.selection()] if selected_type == "phi_su_kien" or self.var_custom_audience.get() else []
        if selected_type != "phi_su_kien" and self.var_custom_audience.get() and not selected:
            messagebox.showwarning("Chọn đối tượng", "Hãy chọn ít nhất một thành viên hoặc bỏ chọn chế độ chọn riêng.", parent=self); return
        audience = selected
        e = self.entries
        ok, msg = self.service.cap_nhat_khoan(
            fee_id, *(e[k].get().strip() for k in ("ten", "noi_dung", "so_tien", "ngay_bat_dau", "han_dong")),
            audience, "Admin", self.ma_su_kien_chon() if selected_type == "phi_su_kien" else "",
            self.type_labels.get(self.cbo_type.get()), self.var_required.get(),
        )
        if ok:
            self.lam_moi_form_khoan(); self.tai_du_lieu()
            messagebox.showinfo("Khoản thu", msg, parent=self)
        else:
            messagebox.showerror("Không sửa được", msg, parent=self)

    def xoa_khoan(self):
        fee_id = getattr(self, "editing_fee_id", None)
        if not fee_id:
            selected = self.khoan_tree.selection()
            fee_id = selected[0] if selected else None
        if not fee_id:
            messagebox.showwarning("Chọn khoản thu", "Chọn khoản cần xóa trong danh sách trước.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa khoản thu {fee_id}?", parent=self):
            return
        ok, msg = self.service.xoa_khoan(fee_id, "Admin")
        if ok:
            self.lam_moi_form_khoan(); self.tai_du_lieu()
            messagebox.showinfo("Khoản thu", msg, parent=self)
        else:
            messagebox.showerror("Không xóa được", msg, parent=self)

    def _selected_tx(self):
        sel = self.tx_tree.selection()
        return next((x for x in self.service.ds_giao_dich if sel and x.ma_giao_dich == sel[0]), None)

    def xac_nhan(self): self._resolve(True)
    def tu_choi(self): self._resolve(False)
    def _resolve(self, accept):
        tx = self._selected_tx()
        if not tx: messagebox.showwarning("Chọn giao dịch", "Chọn một giao dịch trước.", parent=self); return
        reason = ""
        if not accept:
            reason = simpledialog.askstring("Từ chối yêu cầu", "Nhập lý do từ chối:", parent=self)
            if reason is None: return
        ok, msg = self.service.xu_ly_offline(tx.ma_giao_dich, "Admin", accept, reason)
        (messagebox.showinfo if ok else messagebox.showerror)("Xử lý giao dịch", msg, parent=self)
        self.tai_du_lieu()

    def xem_bien_nhan(self):
        tx = self._selected_tx()
        if tx: _show_receipt(self, self.service, tx)
        else: messagebox.showwarning("Chọn giao dịch", "Chọn một giao dịch trước.", parent=self)

    def xuat_bien_nhan(self):
        tx = self._selected_tx()
        if tx: self.service.xuat_bien_nhan(tx, self)


class TabHoiPhiSinhVien(ttk.Frame):
    def __init__(self, master, ql_tv, ma_tv=None, tai_khoan=None, service=None):
        super().__init__(master, padding=12)
        self.ql_tv = ql_tv
        self.ma_tv = ma_tv
        self.tai_khoan = tai_khoan
        self.service = service or QuanLyThanhToanHoiPhi(ql_tv)
        totals = ttk.Frame(self); totals.pack(fill="x", pady=(0, 8))
        self.cards = []
        for label in ("Phải đóng bắt buộc", "Đã đóng bắt buộc", "Còn phải đóng", "Chờ xác nhận"):
            box = ttk.LabelFrame(totals, text=label, padding=12); box.pack(side="left", fill="x", expand=True, padx=4)
            value = ttk.Label(box, text="0 VNĐ", font=("Segoe UI", 13, "bold")); value.pack()
            self.cards.append(value)
        self.fee_tree = ttk.Treeview(self, columns=("id", "name", "type", "event", "content", "amount", "due", "status", "obligation"), show="headings", height=8)
        for col, title, width in (("id", "Mã khoản", 125), ("name", "Khoản thu", 165), ("type", "Loại", 135), ("event", "Sự kiện", 145), ("content", "Nội dung", 160), ("amount", "Số tiền", 100), ("due", "Hạn đóng", 105), ("status", "Trạng thái", 130), ("obligation", "Nghĩa vụ", 90)):
            self.fee_tree.heading(col, text=title); self.fee_tree.column(col, width=width, anchor="center")
        self.fee_tree.pack(fill="both", expand=True)
        buttons = ttk.Frame(self); buttons.pack(fill="x", pady=6)
        ttk.Button(buttons, text="Thanh toán Online", command=self.dong_hoi_phi).pack(side="left", padx=4)
        ttk.Button(buttons, text="Thanh toán gộp", command=self.dong_tat_ca_bat_buoc).pack(side="left", padx=4)
        self.var_batch_optional = tk.BooleanVar(value=False)
        ttk.Checkbutton(buttons, text="Kèm khoản tự nguyện", variable=self.var_batch_optional,
                        command=self.cap_nhat_tong_batch).pack(side="left", padx=4)
        self.batch_total_label = ttk.Label(buttons, text="Tổng thanh toán gộp: 0 VNĐ", font=("Segoe UI", 9, "bold"))
        self.batch_total_label.pack(side="left", padx=10)
        ttk.Button(buttons, text="Xem biên nhận", command=self.xem_bien_nhan).pack(side="left", padx=4)
        ttk.Button(buttons, text="Xuất biên nhận", command=self.xuat_bien_nhan).pack(side="left", padx=4)
        ttk.Button(buttons, text="Làm mới trạng thái", command=self.lam_moi_du_lieu).pack(side="right", padx=4)
        ttk.Label(self, text="Đóng tiền mặt: nộp trực tiếp cho Admin; Admin ghi nhận sau khi nhận tiền.",
                  foreground="#526782").pack(anchor="w", padx=5, pady=(0, 4))
        ttk.Label(self, text="Lịch sử thanh toán", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(8, 2))
        self.tx_tree = ttk.Treeview(self, columns=("id", "date", "amount", "method", "status", "receipt", "reason"), show="headings", height=7)
        for col, title, width in (("id", "Mã giao dịch", 150), ("date", "Ngày tạo", 145), ("amount", "Số tiền", 100), ("method", "Hình thức", 90), ("status", "Trạng thái", 120), ("receipt", "Biên nhận", 140), ("reason", "Lý do từ chối", 180)):
            self.tx_tree.heading(col, text=title); self.tx_tree.column(col, width=width, anchor="center")
        self.tx_tree.pack(fill="x", expand=False)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        self.fee_tree.delete(*self.fee_tree.get_children()); self.tx_tree.delete(*self.tx_tree.get_children())
        if not self.ma_tv: return
        # Nạp lại JSON mỗi khi mở tab để nhận các khoản thu do Admin vừa cập nhật.
        self.service.tai_lai_du_lieu()
        fees = self.service.cac_khoan_cua(self.ma_tv)
        txs = self.service.giao_dich_cua(self.ma_tv)
        summary = self.service.tong_quan(self.ma_tv)
        eligible_batch = [fee for fee in fees if fee.bat_buoc and not any(
            tx.ma_khoan == fee.ma_khoan and tx.trang_thai in ("Đã đóng", "Chờ xác nhận") for tx in txs
        )]
        self.batch_fee_ids = [fee.ma_khoan for fee in eligible_batch]
        eligible_optional = [fee for fee in fees if not fee.bat_buoc and not any(
            tx.ma_khoan == fee.ma_khoan and tx.trang_thai in ("Đã đóng", "Chờ xác nhận") for tx in txs
        )]
        self.batch_optional_ids = [fee.ma_khoan for fee in eligible_optional]
        self.batch_fee_amounts = {fee.ma_khoan: fee.so_tien for fee in (*eligible_batch, *eligible_optional)}
        self.cap_nhat_tong_batch()
        due = summary["tong_phai_dong"]
        paid = summary["da_dong"]
        pending_count = summary["so_cho_xac_nhan"]
        self.cards[0].config(text=f"{due:,.0f} VNĐ"); self.cards[1].config(text=f"{paid:,.0f} VNĐ"); self.cards[2].config(text=f"{due-paid:,.0f} VNĐ"); self.cards[3].config(text=str(pending_count))
        for fee in fees:
            rows = [x for x in txs if x.ma_khoan == fee.ma_khoan]
            latest = max(rows, key=lambda x: x.ngay_tao) if rows else None
            status = "Đã đóng" if any(x.trang_thai == "Đã đóng" for x in rows) else latest.trang_thai if latest else "Chưa đóng"
            event_name = self.service.ten_su_kien_cua(fee) if fee.ma_sk else "—"
            type_name = {"hoi_phi_dinh_ky": "Hội phí định kỳ", "phi_su_kien": "Phí sự kiện", "khoan_thu_khac": "Khoản thu khác"}.get(fee.loai_khoan, fee.loai_khoan)
            self.fee_tree.insert("", "end", iid=fee.ma_khoan, values=(fee.ma_khoan, fee.ten, type_name, event_name, fee.noi_dung, f"{fee.so_tien:,.0f}", fee.han_dong or "—", status, "Bắt buộc" if fee.bat_buoc else "Tự nguyện"))
        for tx in txs:
            self.tx_tree.insert("", "end", iid=tx.ma_giao_dich, values=(tx.ma_giao_dich, tx.ngay_tao.replace("T", " "), f"{tx.so_tien:,.0f}", tx.phuong_thuc, tx.trang_thai, tx.ma_bien_nhan or "—", tx.ly_do_tu_choi or "—"))

    def lam_moi_du_lieu(self):
        self.service.tai_lai_du_lieu()
        self.tai_du_lieu()

    def dong_hoi_phi(self):
        sel = self.fee_tree.selection()
        if not sel: messagebox.showwarning("Chọn khoản thu", "Hãy chọn khoản hội phí cần thanh toán.", parent=self); return
        fee = next(x for x in self.service.ds_khoan if x.ma_khoan == sel[0])
        status = self.fee_tree.item(sel[0], "values")[-1]
        if status == "Đã đóng": messagebox.showinfo("Hội phí", "Khoản này đã được thanh toán.", parent=self); return
        method = "Online"
        prompt = f"Xác nhận thanh toán ONLINE giả lập\n{fee.ten}\nSố tiền: {fee.so_tien:,.0f} VNĐ\n\nTiếp tục thanh toán?"
        if not messagebox.askyesno("Xác nhận thanh toán", prompt, parent=self): return
        role = getattr(self.tai_khoan, "vai_tro", "SinhVien")
        account_member = getattr(self.tai_khoan, "ma_tv", None)
        ok, result = self.service.tao_giao_dich(fee.ma_khoan, self.ma_tv, method, role, account_member)
        if not ok: messagebox.showerror("Thanh toán thất bại", result, parent=self); return
        self.tai_du_lieu()
        messagebox.showinfo("Thanh toán thành công", f"Đã thanh toán giả lập. Mã giao dịch: {result.ma_giao_dich}\nMã biên nhận: {result.ma_bien_nhan}", parent=self)

    def cap_nhat_tong_batch(self):
        fee_ids = list(getattr(self, "batch_fee_ids", []))
        if getattr(self, "var_batch_optional", None) and self.var_batch_optional.get():
            fee_ids.extend(getattr(self, "batch_optional_ids", []))
        total = sum(getattr(self, "batch_fee_amounts", {}).get(fee_id, 0) for fee_id in fee_ids)
        if hasattr(self, "batch_total_label"):
            self.batch_total_label.config(text=f"Tổng thanh toán gộp: {total:,.0f} VNĐ")

    def dong_tat_ca_bat_buoc(self):
        fee_ids = list(getattr(self, "batch_fee_ids", []))
        include_optional = getattr(self, "var_batch_optional", None) and self.var_batch_optional.get()
        if include_optional:
            fee_ids.extend(getattr(self, "batch_optional_ids", []))
        if not fee_ids:
            messagebox.showinfo("Thanh toán hội phí", "Không còn khoản bắt buộc nào có thể thanh toán.", parent=self)
            return
        fees = [fee for fee in self.service.ds_khoan if fee.ma_khoan in fee_ids]
        total = sum(fee.so_tien for fee in fees)
        detail = "\n".join(f"• {fee.ten}: {fee.so_tien:,.0f} VNĐ" for fee in fees)
        scope = "các khoản bắt buộc và tự nguyện đã chọn" if include_optional else "các khoản bắt buộc"
        if not messagebox.askyesno("Xác nhận thanh toán gộp",
                f"Thanh toán Online giả lập {len(fees)} {scope}?\n\n{detail}\n\nTổng cộng: {total:,.0f} VNĐ",
                parent=self):
            return
        role = getattr(self.tai_khoan, "vai_tro", "SinhVien")
        account_member = getattr(self.tai_khoan, "ma_tv", None)
        ok, result = self.service.tao_nhieu_giao_dich_online(fee_ids, self.ma_tv, role, account_member)
        if not ok:
            messagebox.showerror("Thanh toán thất bại", result, parent=self)
            return
        self.tai_du_lieu()
        messagebox.showinfo("Thanh toán thành công",
            f"Đã thanh toán {len(result)} khoản trong một lượt.\nTổng tiền: {total:,.0f} VNĐ\nMỗi khoản có mã giao dịch và biên nhận riêng.",
            parent=self)

    def _selected_tx(self):
        sel = self.tx_tree.selection()
        return next((x for x in self.service.giao_dich_cua(self.ma_tv) if sel and x.ma_giao_dich == sel[0]), None)

    def xem_bien_nhan(self):
        tx = self._selected_tx()
        if tx: _show_receipt(self, self.service, tx)
        else: messagebox.showwarning("Chọn giao dịch", "Chọn giao dịch trong lịch sử trước.", parent=self)

    def xuat_bien_nhan(self):
        tx = self._selected_tx()
        if tx: self.service.xuat_bien_nhan(tx, self)


def _show_receipt(parent, service, tx):
    if tx.trang_thai != "Đã đóng" or not tx.ma_bien_nhan:
        messagebox.showinfo("Biên nhận", "Biên nhận được phát hành sau khi thanh toán được xác nhận.", parent=parent)
        return
    dlg = tk.Toplevel(parent); dlg.title("Biên nhận hội phí"); dlg.transient(parent); dlg.geometry("440x390")
    text = tk.Text(dlg, wrap="word", height=14, width=48, font=("Segoe UI", 10)); text.pack(fill="both", expand=True, padx=12, pady=12)
    text.insert("1.0", service.bien_nhan(tx)); text.configure(state="disabled")
    ttk.Button(dlg, text="Xuất biên nhận", command=lambda: service.xuat_bien_nhan(tx, dlg)).pack(pady=(0, 10))
