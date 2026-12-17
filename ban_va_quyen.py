import hashlib
import json
import logging
import math
import os
import re
import secrets
import hmac
import shutil
import sys
import tempfile
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, ttk

THU_MUC_GOC = os.path.dirname(
    os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__)
)
THU_MUC_DATA = os.path.join(THU_MUC_GOC, "data")
THU_MUC_BACKUP = os.path.join(THU_MUC_DATA, "backup")
FILE_NHAT_KY = os.path.join(THU_MUC_DATA, "nhat_ky_hoat_dong.log")
FILE_TAI_KHOAN = os.path.join(THU_MUC_DATA, "tai_khoan.json")
FILE_THANH_VIEN = os.path.join(THU_MUC_DATA, "thanh_vien.json")
FILE_SU_KIEN = os.path.join(THU_MUC_DATA, "su_kien.json")
FILE_DANG_KY = os.path.join(THU_MUC_DATA, "dang_ky.json")
FILE_HOI_PHI = os.path.join(THU_MUC_DATA, "hoi_phi.json")
FILE_KHOAN_THU_HOI_PHI = os.path.join(THU_MUC_DATA, "khoan_thu_hoi_phi.json")
FILE_GIAO_DICH_HOI_PHI = os.path.join(THU_MUC_DATA, "giao_dich_hoi_phi.json")
FILE_TIN_TUC = os.path.join(THU_MUC_DATA, "tin_tuc_api.json")
FILE_BAN = os.path.join(THU_MUC_DATA, "ban.json")
FILE_THONG_BAO = os.path.join(THU_MUC_DATA, "thong_bao.json")

DANH_SACH_BAN = ["Ban Chuyên Môn", "Ban Sự Kiện", "Ban Truyền Thông", "Ban Hậu Cần"]

MAU_GIAO_DIEN = {
    "nen": "#F3F6FB",
    "the": "#FFFFFF",
    "chu": "#17243A",
    "phu": "#64748B",
    "navy": "#142B4A",
    "xanh": "#168C7A",
    "xanh_hover": "#117565",
    "vien": "#DCE4EF",
    "chon": "#DDF3EF",
}


def ap_dung_giao_dien(root):
    """Áp dụng bộ màu và kiểu chữ chung cho toàn bộ giao diện Tkinter."""
    mau = MAU_GIAO_DIEN
    root.configure(bg=mau["nen"])
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(".", background=mau["nen"], foreground=mau["chu"], font=("Segoe UI", 10))
    style.configure("TFrame", background=mau["nen"])
    style.configure("Card.TFrame", background=mau["the"])
    style.configure("TLabel", background=mau["nen"], foreground=mau["chu"], font=("Segoe UI", 10))
    style.configure("Card.TLabel", background=mau["the"], foreground=mau["chu"])
    style.configure("Muted.TLabel", background=mau["the"], foreground=mau["phu"])
    style.configure("Title.TLabel", background=mau["navy"], foreground="white", font=("Segoe UI", 17, "bold"))
    style.configure("Subtitle.TLabel", background=mau["navy"], foreground="#D6E4F5", font=("Segoe UI", 10))
    style.configure("TLabelframe", background=mau["the"], bordercolor=mau["vien"], relief="solid")
    style.configure("TLabelframe.Label", background=mau["the"], foreground=mau["navy"], font=("Segoe UI", 10, "bold"))
    style.configure("TButton", padding=(12, 7), background="#E8EEF6", foreground=mau["navy"], borderwidth=0, font=("Segoe UI", 9, "bold"))
    style.map("TButton", background=[("active", "#D9E4F1"), ("disabled", "#E9EDF3")], foreground=[("disabled", "#98A4B3")])
    style.configure("Primary.TButton", padding=(14, 8), background=mau["xanh"], foreground="white")
    style.map("Primary.TButton", background=[("active", mau["xanh_hover"])], foreground=[("active", "white")])
    style.configure("Danger.TButton", padding=(12, 7), background="#FCE8E8", foreground="#A83232")
    style.map("Danger.TButton", background=[("active", "#F7D4D4")])
    style.configure("TEntry", padding=(8, 7), fieldbackground="white", bordercolor=mau["vien"])
    style.configure("TCombobox", padding=(7, 6), fieldbackground="white", background="white")
    style.configure("TNotebook", background=mau["nen"], borderwidth=0, tabmargins=(2, 5, 2, 0))
    style.configure("TNotebook.Tab", padding=(14, 9), background="#E8EEF6", foreground=mau["phu"], font=("Segoe UI", 9, "bold"))
    style.map("TNotebook.Tab", background=[("selected", mau["the"]), ("active", "#DDE7F3")], foreground=[("selected", mau["navy"])])
    style.configure("Treeview", background="white", fieldbackground="white", foreground=mau["chu"], rowheight=29, borderwidth=0, font=("Segoe UI", 9))
    style.configure("Treeview.Heading", background="#EAF0F7", foreground=mau["navy"], padding=(8, 8), font=("Segoe UI", 9, "bold"), relief="flat")
    style.map("Treeview", background=[("selected", mau["chon"])], foreground=[("selected", mau["navy"])])
    style.configure("Vertical.TScrollbar", background="#E5EBF3", troughcolor=mau["nen"], borderwidth=0, arrowsize=12)


def ghi_nhat_ky(su_kien, ten_dang_nhap="system", chi_tiet=""):
    os.makedirs(os.path.dirname(FILE_NHAT_KY), exist_ok=True)
    logger = logging.getLogger("quan_ly_clb")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    duong_dan_log = os.path.abspath(FILE_NHAT_KY)
    if not any(
        getattr(handler, "baseFilename", None) == duong_dan_log
        for handler in logger.handlers
    ):
        handler = logging.FileHandler(duong_dan_log, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s | %(message)s"))
        logger.addHandler(handler)

    logger.info(
        "action=%s user=%s detail=%s",
        su_kien,
        ten_dang_nhap or "-",
        chi_tiet.replace("\n", " "),
    )


class LuuTruJSON:
    _tep_loi_da_bao = set()

    @classmethod
    def _bao_loi_du_lieu(cls, duong_dan, ly_do):
        duong_dan = os.path.abspath(duong_dan)
        logging.getLogger("quan_ly_clb").error("JSON không hợp lệ: %s (%s)", duong_dan, ly_do)
        if duong_dan not in cls._tep_loi_da_bao:
            cls._tep_loi_da_bao.add(duong_dan)
            messagebox.showwarning(
                "Dữ liệu JSON cần kiểm tra",
                f"Không thể đọc dữ liệu trong:\n{duong_dan}\n\n{ly_do}\n\n"
                "Ứng dụng tạm dùng dữ liệu rỗng. Hãy khôi phục bản sao lưu trước khi tiếp tục ghi dữ liệu.",
            )

    @staticmethod
    def doc_file(duong_dan, mac_dinh):
        os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
        if not os.path.exists(duong_dan):
            return mac_dinh
        if os.path.getsize(duong_dan) == 0:
            LuuTruJSON._bao_loi_du_lieu(duong_dan, "Tệp JSON đang rỗng.")
            return mac_dinh
        try:
            with open(duong_dan, "r", encoding="utf-8") as f:
                du_lieu = json.load(f)
            if isinstance(mac_dinh, list) and not isinstance(du_lieu, list):
                LuuTruJSON._bao_loi_du_lieu(duong_dan, "Nội dung phải là một danh sách JSON.")
                return mac_dinh
            if isinstance(mac_dinh, list):
                if any(not isinstance(item, dict) for item in du_lieu):
                    LuuTruJSON._bao_loi_du_lieu(duong_dan, "Danh sách có phần tử không phải đối tượng JSON.")
                du_lieu = [item for item in du_lieu if isinstance(item, dict)]
            return du_lieu
        except (json.JSONDecodeError, OSError) as exc:
            LuuTruJSON._bao_loi_du_lieu(duong_dan, exc)
            return mac_dinh

    @staticmethod
    def ghi_file(duong_dan, du_lieu):
        os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
        os.makedirs(THU_MUC_BACKUP, exist_ok=True)
        tep_tam = None
        try:
            if os.path.exists(duong_dan):
                ten_file = os.path.basename(duong_dan)
                stem, ext = os.path.splitext(ten_file)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                shutil.copy2(duong_dan, os.path.join(THU_MUC_BACKUP, f"bak_{stem}_{timestamp}{ext}"))
            fd, tep_tam = tempfile.mkstemp(
                prefix=".write_",
                suffix=".tmp",
                dir=os.path.dirname(os.path.abspath(duong_dan)),
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=4)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tep_tam, duong_dan)
            tep_tam = None
            return True
        except OSError as e:
            if tep_tam and os.path.exists(tep_tam):
                try:
                    os.remove(tep_tam)
                except OSError:
                    pass
            messagebox.showerror("Lỗi ghi tệp", f"Không thể lưu {duong_dan}: {e}")
            return False

    @staticmethod
    def khoi_phuc_file(duong_dan, duong_dan_sao_luu):
        try:
            with open(duong_dan_sao_luu, "r", encoding="utf-8") as f:
                du_lieu = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            return False, f"Không thể đọc file sao lưu: {e}"

        if not isinstance(du_lieu, list) or any(
            not isinstance(item, dict) for item in du_lieu
        ):
            return False, "File sao lưu phải chứa danh sách các bản ghi JSON."

        thu_muc_dich = os.path.dirname(os.path.abspath(duong_dan))
        tep_tam = None
        try:
            os.makedirs(thu_muc_dich, exist_ok=True)
            if os.path.exists(duong_dan):
                os.makedirs(THU_MUC_BACKUP, exist_ok=True)
                ten_luu_tru = (
                    f"bak_{os.path.basename(duong_dan)}_"
                    f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
                )
                shutil.copy2(
                    duong_dan,
                    os.path.join(THU_MUC_BACKUP, ten_luu_tru),
                )

            fd, tep_tam = tempfile.mkstemp(
                prefix=".restore_",
                suffix=".tmp",
                dir=thu_muc_dich,
            )
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=4)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tep_tam, duong_dan)
        except OSError as e:
            if tep_tam and os.path.exists(tep_tam):
                try:
                    os.remove(tep_tam)
                except OSError as cleanup_error:
                    return (
                        False,
                        f"Không thể khôi phục dữ liệu: {e}. "
                        f"Không xóa được file tạm {tep_tam}: {cleanup_error}",
                    )
            return False, f"Không thể khôi phục dữ liệu: {e}"

        ghi_nhat_ky("restore_json", chi_tiet=os.path.basename(duong_dan))
        return True, f"Đã khôi phục dữ liệu từ {os.path.basename(duong_dan_sao_luu)}."


class Nguoi:
    def __init__(self, ma_dinh_danh, ho_ten, email, sdt):
        self._ma_dinh_danh = ma_dinh_danh
        self._ho_ten = ho_ten
        self._email = email
        self._sdt = sdt

    @property
    def ma_dinh_danh(self):
        return self._ma_dinh_danh

    @property
    def ho_ten(self):
        return self._ho_ten

    @ho_ten.setter
    def ho_ten(self, val):
        self._ho_ten = val

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, val):
        self._email = val

    @property
    def sdt(self):
        return self._sdt

    @sdt.setter
    def sdt(self, val):
        self._sdt = val

    def to_dict(self):
        return {
            "ma_dinh_danh": self._ma_dinh_danh,
            "ho_ten": self._ho_ten,
            "email": self._email,
            "sdt": self._sdt,
        }


class BanPhuTrach:
    def __init__(self, ten_ban, mo_ta=""):
        self.ten_ban = ten_ban
        self.mo_ta = mo_ta

    def to_dict(self):
        return {"ten_ban": self.ten_ban, "mo_ta": self.mo_ta}

    @classmethod
    def from_dict(cls, d):
        return cls(d["ten_ban"], d.get("mo_ta", ""))


class QuanLyBan:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_BAN, [])
        self.ds_ban = [BanPhuTrach.from_dict(x) for x in du_lieu]
        if not self.ds_ban:
            self.ds_ban = [BanPhuTrach(ten) for ten in DANH_SACH_BAN]
            self.luu_du_lieu()
        DANH_SACH_BAN[:] = [ban.ten_ban for ban in self.ds_ban]

    def luu_du_lieu(self):
        ok = LuuTruJSON.ghi_file(FILE_BAN, [ban.to_dict() for ban in self.ds_ban])
        if ok:
            DANH_SACH_BAN[:] = [ban.ten_ban for ban in self.ds_ban]
        return ok

    def tim_theo_ten(self, ten_ban):
        for ban in self.ds_ban:
            if ban.ten_ban == ten_ban:
                return ban
        return None

    def them(self, ban):
        if self.tim_theo_ten(ban.ten_ban):
            return False, "Tên ban đã tồn tại!"
        self.ds_ban.append(ban)
        if self.luu_du_lieu():
            return True, "Thêm ban thành công!"
        self.ds_ban.pop()
        return False, "Không thể lưu danh sách ban!"

    def cap_nhat(self, ten_cu, ten_moi, mo_ta):
        ban = self.tim_theo_ten(ten_cu)
        if not ban:
            return False, "Không tìm thấy ban cần sửa!"
        if ten_moi != ten_cu and self.tim_theo_ten(ten_moi):
            return False, "Tên ban mới đã tồn tại!"
        ban_cu = ban.ten_ban, ban.mo_ta
        danh_sach_tv_cu = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        danh_sach_tv_moi = [dict(tv) for tv in danh_sach_tv_cu]
        da_thay_doi_tv = False
        for tv in danh_sach_tv_moi:
            if tv.get("ban") == ten_cu:
                tv["ban"] = ten_moi
                da_thay_doi_tv = True
        ban.ten_ban, ban.mo_ta = ten_moi, mo_ta
        if da_thay_doi_tv and not LuuTruJSON.ghi_file(FILE_THANH_VIEN, danh_sach_tv_moi):
            ban.ten_ban, ban.mo_ta = ban_cu
            return False, "Không thể cập nhật hồ sơ thành viên thuộc ban; thay đổi đã được hủy."
        if not self.luu_du_lieu():
            ban.ten_ban, ban.mo_ta = ban_cu
            if da_thay_doi_tv:
                LuuTruJSON.ghi_file(FILE_THANH_VIEN, danh_sach_tv_cu)
            self.luu_du_lieu()
            return False, "Không thể lưu ban; thay đổi đã được hoàn tác."
        return True, "Cập nhật ban và hồ sơ thành viên thành công!"

    def xoa(self, ten_ban):
        ban = self.tim_theo_ten(ten_ban)
        if not ban:
            return False, "Không tìm thấy ban cần xóa!"
        if len(self.ds_ban) <= 1:
            return False, "Phải giữ ít nhất một ban!"
        danh_sach_tv = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        if any(tv.get("ban") == ten_ban for tv in danh_sach_tv):
            return False, "Không thể xóa ban đang được gán cho thành viên!"
        self.ds_ban.remove(ban)
        if self.luu_du_lieu():
            return True, "Xóa ban thành công!"
        self.ds_ban.append(ban)
        self.luu_du_lieu()
        return False, "Không thể lưu danh sách ban!"


class TaiKhoan:
    PBKDF2_ITERATIONS = 310_000

    def __init__(self, ten_dang_nhap, mat_khau_hash, vai_tro="SinhVien", ma_tv=None):
        self.ten_dang_nhap = ten_dang_nhap
        self.mat_khau_hash = mat_khau_hash
        self.vai_tro = vai_tro  # "Admin" hoặc "SinhVien"
        self.ma_tv = ma_tv

    @staticmethod
    def bam_mat_khau(mat_khau):
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", mat_khau.encode("utf-8"), bytes.fromhex(salt), TaiKhoan.PBKDF2_ITERATIONS
        ).hex()
        return f"pbkdf2_sha256${TaiKhoan.PBKDF2_ITERATIONS}${salt}${digest}"

    @staticmethod
    def kiem_tra_mat_khau(mat_khau, gia_tri_luu):
        if gia_tri_luu.startswith("pbkdf2_sha256$"):
            try:
                _, iterations, salt, digest = gia_tri_luu.split("$", 3)
                thu = hashlib.pbkdf2_hmac(
                    "sha256", mat_khau.encode("utf-8"), bytes.fromhex(salt), int(iterations)
                ).hex()
                return hmac.compare_digest(thu, digest)
            except (ValueError, TypeError):
                return False
        # Tương thích ngược với tài khoản được băm bằng SHA-256 trước khi nâng cấp.
        cu = hashlib.sha256(mat_khau.encode("utf-8")).hexdigest()
        return hmac.compare_digest(cu, gia_tri_luu)

    @staticmethod
    def la_hash_cu(gia_tri_luu):
        return not gia_tri_luu.startswith("pbkdf2_sha256$")

    def to_dict(self):
        return {
            "ten_dang_nhap": self.ten_dang_nhap,
            "mat_khau_hash": self.mat_khau_hash,
            "vai_tro": self.vai_tro,
            "ma_tv": self.ma_tv,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["ten_dang_nhap"], d["mat_khau_hash"], d.get("vai_tro", "SinhVien"), d.get("ma_tv"))


class QuanLyTaiKhoan:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_TAI_KHOAN, [])
        self.ds_tk = [TaiKhoan.from_dict(x) for x in du_lieu]
        if not self.ds_tk:
            self.ds_tk = [
                TaiKhoan("admin", TaiKhoan.bam_mat_khau("Admin@123"), "Admin"),
                TaiKhoan("sinhvien", TaiKhoan.bam_mat_khau("Sinhvien@123"), "SinhVien"),
            ]
            self.luu_du_lieu()

    def luu_du_lieu(self):
        return LuuTruJSON.ghi_file(FILE_TAI_KHOAN, [tk_obj.to_dict() for tk_obj in self.ds_tk])

    def dang_nhap(self, ten_dn, mat_khau, vai_tro_chon):
        for tk_obj in self.ds_tk:
            if tk_obj.ten_dang_nhap == ten_dn and TaiKhoan.kiem_tra_mat_khau(mat_khau, tk_obj.mat_khau_hash):
                if tk_obj.vai_tro != vai_tro_chon:
                    ghi_nhat_ky("login_failed", ten_dn, "role_mismatch")
                    return None, f"Tài khoản này thuộc quyền {tk_obj.vai_tro}, không khớp quyền bạn đang chọn!"
                if TaiKhoan.la_hash_cu(tk_obj.mat_khau_hash):
                    hash_cu = tk_obj.mat_khau_hash
                    tk_obj.mat_khau_hash = TaiKhoan.bam_mat_khau(mat_khau)
                    if not self.luu_du_lieu():
                        tk_obj.mat_khau_hash = hash_cu
                ghi_nhat_ky("login_success", ten_dn, tk_obj.vai_tro)
                return tk_obj, "Đăng nhập thành công!"
        ghi_nhat_ky("login_failed", ten_dn, "invalid_credentials")
        return None, "Sai tên đăng nhập hoặc mật khẩu!"

    def dang_ky_sinh_vien(self, ten_dn, mat_khau, ho_ten="", email="", sdt=""):
        ten_dn = ten_dn.strip()
        if len(ten_dn) < 3 or len(mat_khau) < 6:
            return False, "Tên đăng nhập phải có ít nhất 3 ký tự và mật khẩu ít nhất 6 ký tự!"
        if any(t.ten_dang_nhap == ten_dn for t in self.ds_tk):
            return False, "Tên đăng nhập đã tồn tại!"
        if not ho_ten.strip():
            return False, "Vui lòng nhập họ tên để tạo hồ sơ sinh viên!"
        if not re.fullmatch(r"[\w.+-]+@[\w.-]+\.\w{2,}", email.strip()):
            return False, "Email không hợp lệ!"
        if not re.fullmatch(r"0\d{9}", sdt.strip()):
            return False, "Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 0!"
        ds_tv = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        ids = [int(m.group(1)) for x in ds_tv if (m := re.fullmatch(r"TV(\d+)", str(x.get("ma_dinh_danh", ""))))]
        ma_tv = f"TV{max(ids, default=0) + 1:03d}"
        if any(x.get("email", "").lower() == email.strip().lower() for x in ds_tv):
            return False, "Email đã được sử dụng trong hồ sơ thành viên!"
        from thanh_vien import QuanLyThanhVien, ThanhVien
        ds_ban = LuuTruJSON.doc_file(FILE_BAN, [])
        ten_ban = ds_ban[0].get("ten_ban", "") if ds_ban else DANH_SACH_BAN[0]
        ql_tv = QuanLyThanhVien()
        ok, msg = ql_tv.them(ThanhVien(ma_tv, ho_ten.strip(), email.strip(), sdt.strip(), ten_ban))
        if not ok:
            return False, msg
        tai_khoan = TaiKhoan(ten_dn, TaiKhoan.bam_mat_khau(mat_khau), "SinhVien", ma_tv)
        self.ds_tk.append(tai_khoan)
        if not self.luu_du_lieu():
            self.ds_tk.remove(tai_khoan)
            ql_tv.xoa(ma_tv)
            return False, "Không thể lưu tài khoản. Hồ sơ vừa tạo đã được hoàn tác."
        ghi_nhat_ky("account_registered", ten_dn, "SinhVien")
        return True, "Đăng ký tài khoản Sinh viên thành công!"

    def doi_mat_khau(self, ten_dn, mk_cu, mk_moi):
        if len(mk_moi) < 6:
            return False, "Mật khẩu mới phải có ít nhất 6 ký tự!"
        for t in self.ds_tk:
            if t.ten_dang_nhap == ten_dn:
                if not TaiKhoan.kiem_tra_mat_khau(mk_cu, t.mat_khau_hash):
                    return False, "Mật khẩu cũ không đúng!"
                hash_cu = t.mat_khau_hash
                t.mat_khau_hash = TaiKhoan.bam_mat_khau(mk_moi)
                if not self.luu_du_lieu():
                    t.mat_khau_hash = hash_cu
                    return False, "Không thể lưu mật khẩu mới. Vui lòng thử lại!"
                ghi_nhat_ky("password_changed", ten_dn)
                return True, "Đổi mật khẩu thành công!"
        return False, "Không tìm thấy tài khoản!"

    def cap_nhat_vai_tro(self, ten_dn, vai_tro):
        if vai_tro not in ("Admin", "SinhVien"):
            return False, "Vai trò không hợp lệ!"
        tai_khoan = next((tk_obj for tk_obj in self.ds_tk if tk_obj.ten_dang_nhap == ten_dn), None)
        if not tai_khoan:
            return False, "Không tìm thấy tài khoản!"
        if tai_khoan.vai_tro == vai_tro:
            return False, "Tài khoản đã có vai trò này."
        if tai_khoan.vai_tro == "Admin" and vai_tro != "Admin":
            if sum(t.vai_tro == "Admin" for t in self.ds_tk) <= 1:
                return False, "Hệ thống phải còn ít nhất một tài khoản Admin!"
        vai_tro_cu = tai_khoan.vai_tro
        tai_khoan.vai_tro = vai_tro
        if not self.luu_du_lieu():
            tai_khoan.vai_tro = vai_tro_cu
            return False, "Không thể lưu phân quyền; thay đổi đã được hoàn tác."
        ghi_nhat_ky("account_role_changed", ten_dn, vai_tro)
        return True, "Đã cập nhật vai trò tài khoản."

    def xoa_tai_khoan(self, ten_dn):
        tai_khoan = next((tk_obj for tk_obj in self.ds_tk if tk_obj.ten_dang_nhap == ten_dn), None)
        if not tai_khoan:
            return False, "Không tìm thấy tài khoản!"
        if tai_khoan.vai_tro == "Admin" and sum(t.vai_tro == "Admin" for t in self.ds_tk) <= 1:
            return False, "Không thể xóa Admin cuối cùng!"
        self.ds_tk.remove(tai_khoan)
        if not self.luu_du_lieu():
            self.ds_tk.append(tai_khoan)
            return False, "Không thể lưu việc xóa tài khoản; thao tác đã được hoàn tác."
        ghi_nhat_ky("account_deleted", ten_dn, tai_khoan.vai_tro)
        return True, "Đã xóa tài khoản. Hồ sơ thành viên và dữ liệu liên quan được giữ nguyên."


class KhoanThuHoiPhi:
    def __init__(self, ma_phieu, ma_tv, ten_tv, so_tien, ngay_thu="", trang_thai="Chưa đóng", ky_thu="Hội phí"):
        self.ma_phieu = ma_phieu
        self.ma_tv = ma_tv
        self.ten_tv = ten_tv
        try:
            self.so_tien = float(so_tien)
        except (TypeError, ValueError):
            self.so_tien = 0.0
        self.trang_thai = trang_thai if trang_thai in ("Đã đóng", "Chưa đóng") else "Chưa đóng"
        self.ngay_thu = ngay_thu if self.trang_thai == "Đã đóng" else ""
        self.ky_thu = str(ky_thu or "Hội phí").strip()

    def to_dict(self):
        return {
            "ma_phieu": self.ma_phieu,
            "ma_tv": self.ma_tv,
            "ten_tv": self.ten_tv,
            "so_tien": self.so_tien,
            "ngay_thu": self.ngay_thu,
            "trang_thai": self.trang_thai,
            "ky_thu": self.ky_thu,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            d["ma_phieu"], d["ma_tv"], d["ten_tv"], d["so_tien"],
            d.get("ngay_thu", ""), d.get("trang_thai", "Chưa đóng"),
            d.get("ky_thu", "Hội phí"),
        )


class QuanLyHoiPhi:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_HOI_PHI, [])
        self.ds_hp = [KhoanThuHoiPhi.from_dict(x) for x in du_lieu]

    def luu_du_lieu(self):
        return LuuTruJSON.ghi_file(FILE_HOI_PHI, [hp.to_dict() for hp in self.ds_hp])

    def them_phieu(self, phieu):
        if any(p.ma_phieu == phieu.ma_phieu for p in self.ds_hp):
            return False, "Mã phiếu thu đã tồn tại!"
        if not phieu.ma_phieu or not phieu.ma_tv:
            return False, "Mã phiếu và mã thành viên không được để trống!"
        if not phieu.ky_thu:
            return False, "Vui lòng nhập kỳ hoặc nội dung thu!"
        if any(p.ma_tv == phieu.ma_tv and p.ky_thu.casefold() == phieu.ky_thu.casefold() for p in self.ds_hp):
            return False, "Thành viên đã có khoản thu cho kỳ/nội dung này!"
        if not math.isfinite(phieu.so_tien) or phieu.so_tien <= 0:
            return False, "Số tiền phải là số dương!"
        if phieu.trang_thai == "Đã đóng":
            phieu.ngay_thu = phieu.ngay_thu or datetime.now().strftime("%d/%m/%Y")
            try:
                datetime.strptime(phieu.ngay_thu, "%d/%m/%Y")
            except (TypeError, ValueError):
                return False, "Ngày thu không hợp lệ!"
        else:
            phieu.ngay_thu = ""
        self.ds_hp.append(phieu)
        if not self.luu_du_lieu():
            self.ds_hp.pop()
            return False, "Không thể lưu phiếu thu. Vui lòng thử lại!"
        return True, "Đã thêm phiếu thu hội phí!"

    def xoa_phieu(self, ma_phieu):
        truoc_do = list(self.ds_hp)
        self.ds_hp = [p for p in truoc_do if p.ma_phieu != ma_phieu]
        if len(self.ds_hp) == len(truoc_do):
            return False, "Không tìm thấy phiếu thu cần xóa!"
        if not self.luu_du_lieu():
            self.ds_hp = truoc_do
            return False, "Không thể lưu thay đổi; phiếu thu đã được khôi phục."
        return True, "Đã xóa phiếu thu."

    def tim_phieu(self, ma_phieu):
        for phieu in self.ds_hp:
            if phieu.ma_phieu == ma_phieu:
                return phieu
        return None

    def cap_nhat_phieu(self, ma_phieu, ma_tv, ten_tv, so_tien, trang_thai, ky_thu=None):
        phieu = self.tim_phieu(ma_phieu)
        if not phieu:
            return False, "Không tìm thấy phiếu thu!"
        try:
            so_tien = float(so_tien)
        except (TypeError, ValueError):
            return False, "Số tiền không hợp lệ!"
        if not math.isfinite(so_tien) or so_tien <= 0:
            return False, "Số tiền phải là số dương!"
        if not ma_tv:
            return False, "Mã thành viên không được để trống!"
        if trang_thai not in ("Đã đóng", "Chưa đóng"):
            return False, "Trạng thái phiếu thu không hợp lệ!"
        ky_thu = str(ky_thu if ky_thu is not None else phieu.ky_thu).strip()
        if not ky_thu:
            return False, "Vui lòng nhập kỳ hoặc nội dung thu!"
        if any(p is not phieu and p.ma_tv == ma_tv and p.ky_thu.casefold() == ky_thu.casefold() for p in self.ds_hp):
            return False, "Thành viên đã có khoản thu cho kỳ/nội dung này!"
        gia_tri_cu = (phieu.ma_tv, phieu.ten_tv, phieu.so_tien, phieu.trang_thai, phieu.ngay_thu, phieu.ky_thu)
        ngay_thu = (
            phieu.ngay_thu or datetime.now().strftime("%d/%m/%Y")
            if trang_thai == "Đã đóng"
            else ""
        )
        phieu.ma_tv = ma_tv
        phieu.ten_tv = ten_tv
        phieu.so_tien = so_tien
        phieu.trang_thai = trang_thai
        phieu.ngay_thu = ngay_thu
        phieu.ky_thu = ky_thu
        if not self.luu_du_lieu():
            phieu.ma_tv, phieu.ten_tv, phieu.so_tien, phieu.trang_thai, phieu.ngay_thu, phieu.ky_thu = gia_tri_cu
            return False, "Không thể lưu cập nhật phiếu thu. Vui lòng thử lại!"
        return True, "Cập nhật phiếu thu thành công!"

    def tim_kiem(self, tu_khoa=""):
        tu_khoa = tu_khoa.lower().strip()
        return [
            p for p in self.ds_hp
            if tu_khoa in p.ma_phieu.lower()
            or tu_khoa in p.ma_tv.lower()
            or tu_khoa in p.ten_tv.lower()
            or tu_khoa in p.ky_thu.lower()
        ]

    def tong_da_thu(self):
        return sum(p.so_tien for p in self.ds_hp if p.trang_thai == "Đã đóng")


class CuaSoDangNhap(tk.Tk):
    def __init__(self, ql_tk, on_login_success):
        super().__init__()
        self.ql_tk = ql_tk
        self.on_login_success = on_login_success
        self.vai_tro_chon = tk.StringVar(value="Admin")

        self.title("Đăng nhập - Quản lý CLB Sinh viên (Nhóm 9)")
        self.geometry("540x590")
        self.resizable(False, False)
        ap_dung_giao_dien(self)
        self.configure(bg=MAU_GIAO_DIEN["nen"])

        header = tk.Frame(self, bg=MAU_GIAO_DIEN["navy"], padx=34, pady=16)
        header.pack(fill="x")
        tk.Label(header, text="CÂU LẠC BỘ SINH VIÊN", bg=MAU_GIAO_DIEN["navy"], fg="white", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(header, text="CỔNG QUẢN LÝ • NHÓM 9", bg=MAU_GIAO_DIEN["navy"], fg="#B9CBE2", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(5, 0))

        card = tk.Frame(self, bg="white", padx=32, pady=24, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"])
        card.pack(fill="x", padx=36, pady=(16, 10))
        tk.Label(card, text="Chào mừng bạn", bg="white", fg=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(card, text="Chọn vai trò và đăng nhập để tiếp tục.", bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 10))

        tk.Label(card, text="VAI TRÒ", bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))
        frm_role = tk.Frame(card, bg="white")
        frm_role.pack(fill="x", pady=(0, 8))

        self.btn_admin = tk.Button(
            frm_role,
            text="Quản trị viên (Admin)",
            width=20,
            height=1,
            font=("Segoe UI", 9, "bold"),
            bd=0,
            cursor="hand2",
            command=lambda: self.chon_quyen("Admin"),
        )
        self.btn_admin.pack(side="left", padx=8)

        self.btn_sv = tk.Button(
            frm_role,
            text="Sinh viên",
            width=20,
            height=1,
            font=("Segoe UI", 9, "bold"),
            bd=0,
            cursor="hand2",
            command=lambda: self.chon_quyen("SinhVien"),
        )
        self.btn_sv.pack(side="left", padx=8)

        self.lbl_role_note = tk.Label(card, text="", font=("Segoe UI", 9), bg="white", fg=MAU_GIAO_DIEN["phu"])
        self.lbl_role_note.pack(anchor="w", pady=(0, 8))

        frm_form = tk.Frame(card, bg="white")
        frm_form.pack(fill="x")

        tk.Label(frm_form, text="TÊN ĐĂNG NHẬP", bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.ent_user = tk.Entry(frm_form, width=35, font=("Segoe UI", 10), relief="flat", bd=0, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"], highlightcolor=MAU_GIAO_DIEN["xanh"])
        self.ent_user.grid(row=1, column=0, sticky="ew", ipady=5, pady=(0, 9))

        tk.Label(frm_form, text="MẬT KHẨU", bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8, "bold")).grid(row=2, column=0, sticky="w", pady=(0, 5))
        self.ent_pass = tk.Entry(frm_form, width=35, font=("Segoe UI", 10), show="*", relief="flat", bd=0, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"], highlightcolor=MAU_GIAO_DIEN["xanh"])
        self.ent_pass.grid(row=3, column=0, sticky="ew", ipady=5)
        self.ent_pass.bind("<Return>", lambda e: self.xu_ly_dang_nhap())
        frm_form.columnconfigure(0, weight=1)

        frm_btn = tk.Frame(card, bg="white")
        frm_btn.pack(fill="x", pady=(12, 0))
        tk.Button(frm_btn, text="ĐĂNG NHẬP", bg=MAU_GIAO_DIEN["xanh"], fg="white", activebackground=MAU_GIAO_DIEN["xanh_hover"], activeforeground="white", relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"), command=self.xu_ly_dang_nhap).pack(fill="x", ipady=7)
        self.btn_reg = tk.Button(frm_btn, text="Chưa có tài khoản?  Đăng ký sinh viên", bg="white", fg=MAU_GIAO_DIEN["xanh"], activebackground=MAU_GIAO_DIEN["chon"], relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"), command=self.xu_ly_dang_ky)
        self.btn_reg.pack(fill="x", ipady=4, pady=(3, 0))

        tk.Label(
            self,
            text="Tài khoản demo: admin / 123456   •   sinhvien / 123456",
            font=("Segoe UI", 8),
            bg=MAU_GIAO_DIEN["nen"],
            fg=MAU_GIAO_DIEN["phu"],
        ).pack(side="bottom", pady=(0, 7))

        self.chon_quyen("Admin")

    def chon_quyen(self, quyen):
        self.vai_tro_chon.set(quyen)
        if quyen == "Admin":
            self.btn_admin.config(bg=MAU_GIAO_DIEN["navy"], fg="white", activebackground=MAU_GIAO_DIEN["navy"])
            self.btn_sv.config(bg="#EEF2F7", fg=MAU_GIAO_DIEN["chu"], activebackground="#E4EAF2")
            self.lbl_role_note.config(text="Quản trị viên • Quản lý dữ liệu và hệ thống")
            self.btn_reg.config(state="normal", fg=MAU_GIAO_DIEN["xanh"])
        else:
            self.btn_sv.config(bg=MAU_GIAO_DIEN["xanh"], fg="white", activebackground=MAU_GIAO_DIEN["xanh"])
            self.btn_admin.config(bg="#EEF2F7", fg=MAU_GIAO_DIEN["chu"], activebackground="#E4EAF2")
            self.lbl_role_note.config(text="Sinh viên • Sự kiện, hồ sơ và hoạt động CLB")
            self.btn_reg.config(state="normal", fg=MAU_GIAO_DIEN["xanh"])

    def xu_ly_dang_nhap(self):
        user = self.ent_user.get().strip()
        pwd = self.ent_pass.get().strip()
        tk_obj, msg = self.ql_tk.dang_nhap(user, pwd, self.vai_tro_chon.get())
        if tk_obj:
            self.destroy()
            self.on_login_success(tk_obj)
        else:
            messagebox.showerror("Đăng nhập thất bại", msg)

    def xu_ly_dang_ky(self):
        dialog = tk.Toplevel(self)
        dialog.title("Đăng ký tài khoản sinh viên")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=MAU_GIAO_DIEN["nen"])
        dialog.geometry("440x570")

        card = tk.Frame(dialog, bg="white", padx=28, pady=24, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"])
        card.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(card, text="Tạo tài khoản sinh viên", bg="white", fg=MAU_GIAO_DIEN["navy"], font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(card, text="Tài khoản mới được cấp quyền Sinh viên.", bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 16))

        fields = []
        for label, secret in (("Tên đăng nhập", False), ("Mật khẩu", True), ("Nhập lại mật khẩu", True), ("Họ và tên", False), ("Email", False), ("Số điện thoại", False)):
            tk.Label(card, text=label.upper(), bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(6, 4))
            entry = tk.Entry(card, font=("Segoe UI", 10), show="*" if secret else "", relief="flat", bd=0, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"], highlightcolor=MAU_GIAO_DIEN["xanh"])
            entry.pack(fill="x", ipady=6)
            fields.append(entry)

        def submit():
            user, password, confirm, name, email, phone = [field.get().strip() for field in fields]
            if password != confirm:
                messagebox.showwarning("Mật khẩu không khớp", "Vui lòng nhập lại mật khẩu xác nhận.", parent=dialog)
                return
            ok, msg = self.ql_tk.dang_ky_sinh_vien(user, password, name, email, phone)
            if not ok:
                messagebox.showwarning("Chưa thể đăng ký", msg, parent=dialog)
                return
            messagebox.showinfo("Đăng ký thành công", f"{msg}\nBạn có thể đăng nhập bằng tài khoản vừa tạo.", parent=dialog)
            dialog.destroy()

        tk.Button(card, text="TẠO TÀI KHOẢN", bg=MAU_GIAO_DIEN["xanh"], fg="white", activebackground=MAU_GIAO_DIEN["xanh_hover"], activeforeground="white", relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"), command=submit).pack(fill="x", ipady=9, pady=(18, 0))
        fields[0].focus_set()


class TabTaiKhoanAdmin(ttk.Frame):
    """Quản lý tài khoản và vai trò; không cho tự khóa quyền trong phiên hiện tại."""
    def __init__(self, master, ql_tk, ten_admin):
        super().__init__(master, padding=10)
        self.ql_tk = ql_tk
        self.ten_admin = ten_admin
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="Cấp quyền Admin", command=lambda: self.doi_quyen("Admin")).pack(side="left", padx=4)
        ttk.Button(bar, text="Chuyển về Sinh viên", command=lambda: self.doi_quyen("SinhVien")).pack(side="left", padx=4)
        ttk.Button(bar, text="Xóa tài khoản", command=self.xoa_tai_khoan).pack(side="left", padx=4)
        self.tree = ttk.Treeview(self, columns=("ten", "vai_tro", "ma_tv"), show="headings", height=16)
        for col, title, width in (("ten", "Tên đăng nhập", 240), ("vai_tro", "Vai trò", 160), ("ma_tv", "Mã thành viên", 160)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for tk_obj in self.ql_tk.ds_tk:
            self.tree.insert("", "end", values=(tk_obj.ten_dang_nhap, tk_obj.vai_tro, tk_obj.ma_tv or "—"))

    def _tai_khoan_chon(self):
        sel = self.tree.selection()
        return self.tree.item(sel[0])["values"][0] if sel else None

    def doi_quyen(self, vai_tro):
        ten_dn = self._tai_khoan_chon()
        if not ten_dn:
            messagebox.showwarning("Chọn tài khoản", "Hãy chọn tài khoản cần cập nhật.", parent=self)
            return
        if ten_dn == self.ten_admin:
            messagebox.showwarning("Không thể thay đổi", "Không thể thay đổi vai trò của tài khoản đang đăng nhập.", parent=self)
            return
        ok, msg = self.ql_tk.cap_nhat_vai_tro(ten_dn, vai_tro)
        (messagebox.showinfo if ok else messagebox.showwarning)("Phân quyền", msg, parent=self)
        self.tai_du_lieu()

    def xoa_tai_khoan(self):
        ten_dn = self._tai_khoan_chon()
        if not ten_dn:
            messagebox.showwarning("Chọn tài khoản", "Hãy chọn tài khoản cần xóa.", parent=self)
            return
        if ten_dn == self.ten_admin:
            messagebox.showwarning("Không thể xóa", "Không thể xóa tài khoản đang đăng nhập.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa tài khoản {ten_dn}? Hồ sơ thành viên sẽ được giữ lại.", parent=self):
            return
        ok, msg = self.ql_tk.xoa_tai_khoan(ten_dn)
        (messagebox.showinfo if ok else messagebox.showwarning)("Quản lý tài khoản", msg, parent=self)
        self.tai_du_lieu()


class TabBanAdmin(ttk.Frame):
    def __init__(self, master, ql_ban, callback_refresh_ban):
        super().__init__(master, padding=10)
        self.ql_ban = ql_ban
        self.callback_refresh_ban = callback_refresh_ban

        frm = ttk.LabelFrame(self, text="Quản lý Ban phụ trách", padding=8)
        frm.pack(fill="x", pady=(0, 8))

        ttk.Label(frm, text="Tên ban:").grid(row=0, column=0, sticky="w", padx=4, pady=3)
        self.ent_ten = ttk.Entry(frm, width=28)
        self.ent_ten.grid(row=0, column=1, padx=4)

        ttk.Label(frm, text="Mô tả:").grid(row=1, column=0, sticky="w", padx=4, pady=3)
        self.ent_mo_ta = ttk.Entry(frm, width=48)
        self.ent_mo_ta.grid(row=1, column=1, columnspan=3, padx=4)

        ttk.Button(frm, text="Thêm", command=self.them_ban).grid(row=0, column=2, padx=4)
        ttk.Button(frm, text="Cập nhật", command=self.sua_ban).grid(row=0, column=3, padx=4)
        ttk.Button(frm, text="Xóa", command=self.xoa_ban).grid(row=1, column=4, padx=4)

        self.tree = ttk.Treeview(self, columns=("ten", "mo_ta"), show="headings", height=14)
        self.tree.heading("ten", text="Tên ban")
        self.tree.heading("mo_ta", text="Mô tả")
        self.tree.column("ten", width=220, anchor="w")
        self.tree.column("mo_ta", width=500, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.chon_ban)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for ban in self.ql_ban.ds_ban:
            self.tree.insert("", "end", values=(ban.ten_ban, ban.mo_ta))

    def chon_ban(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ten, mo_ta = self.tree.item(sel[0])["values"]
        self.ent_ten.delete(0, tk.END)
        self.ent_ten.insert(0, ten)
        self.ent_mo_ta.delete(0, tk.END)
        self.ent_mo_ta.insert(0, mo_ta)

    def them_ban(self):
        ten = self.ent_ten.get().strip()
        if not ten:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng nhập tên ban!")
            return
        ok, msg = self.ql_ban.them(BanPhuTrach(ten, self.ent_mo_ta.get().strip()))
        if ok:
            self.tai_du_lieu()
            self.callback_refresh_ban()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_ban(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chú ý", "Chọn ban cần cập nhật!")
            return
        ten_cu = self.tree.item(sel[0])["values"][0]
        ten_moi = self.ent_ten.get().strip()
        if not ten_moi:
            messagebox.showwarning("Thiếu dữ liệu", "Tên ban không được để trống!")
            return
        ok, msg = self.ql_ban.cap_nhat(ten_cu, ten_moi, self.ent_mo_ta.get().strip())
        if ok:
            self.tai_du_lieu()
            self.callback_refresh_ban()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_ban(self):
        sel = self.tree.selection()
        if not sel:
            return
        ten = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Xóa ban {ten}?"):
            ok, msg = self.ql_ban.xoa(ten)
            if ok:
                self.tai_du_lieu()
                self.callback_refresh_ban()
                messagebox.showinfo("Thành công", msg)
            else:
                messagebox.showerror("Lỗi", msg)


class TabHoiPhiAdmin(ttk.Frame):
    def __init__(self, master, ql_hp, ql_tv):
        super().__init__(master, padding=10)
        self.ql_hp = ql_hp
        self.ql_tv = ql_tv
        self.ma_phieu_dang_chon = None
        self.tao_giao_dien()
        self.tai_du_lieu()

    def tao_giao_dien(self):
        frm = ttk.LabelFrame(self, text="Quản lý Khoản thu Hội phí (Admin)", padding=8)
        frm.pack(fill="x", pady=(0, 8))

        ttk.Label(frm, text="Mã phiếu:").grid(row=0, column=0, sticky="w", padx=4, pady=3)
        self.ent_ma = ttk.Entry(frm, width=14)
        self.ent_ma.grid(row=0, column=1, padx=4)

        ttk.Label(frm, text="Mã TV:").grid(row=0, column=2, sticky="w", padx=4)
        self.ent_matv = ttk.Entry(frm, width=14)
        self.ent_matv.grid(row=0, column=3, padx=4)

        ttk.Label(frm, text="Kỳ/Nội dung thu:").grid(row=0, column=4, sticky="w", padx=4)
        self.ent_ky_thu = ttk.Entry(frm, width=24)
        self.ent_ky_thu.grid(row=0, column=5, padx=4)

        ttk.Label(frm, text="Số tiền (VNĐ):").grid(row=0, column=6, sticky="w", padx=4)
        self.ent_tien = ttk.Entry(frm, width=14)
        self.ent_tien.grid(row=0, column=7, padx=4)

        ttk.Label(frm, text="Trạng thái:").grid(row=0, column=8, sticky="w", padx=4)
        self.cbo_tt = ttk.Combobox(frm, values=["Chưa đóng", "Đã đóng"], state="readonly", width=12)
        self.cbo_tt.set("Chưa đóng")
        self.cbo_tt.grid(row=0, column=9, padx=4)

        frm_tim = ttk.Frame(frm)
        frm_tim.grid(row=2, column=0, columnspan=10, sticky="w", pady=4)
        ttk.Label(frm_tim, text="Tìm phiếu/Mã TV/Họ tên:").pack(side="left")
        self.ent_tim = ttk.Entry(frm_tim, width=28)
        self.ent_tim.pack(side="left", padx=4)
        self.ent_tim.bind("<KeyRelease>", self.loc_phieu)

        frm_btn = ttk.Frame(frm)
        frm_btn.grid(row=1, column=0, columnspan=10, pady=6, sticky="w")
        ttk.Button(frm_btn, text="Thêm phiếu thu", command=self.them_phieu).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Cập nhật phiếu", command=self.sua_phieu).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Xóa phiếu chọn", command=self.xoa_phieu).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Làm mới", command=self.xoa_form).pack(side="left", padx=4)
        self.lbl_tong = ttk.Label(frm_btn, text="Tổng đã thu: 0 VNĐ", font=("Arial", 10, "bold"), foreground="#1E8449")
        self.lbl_tong.pack(side="left", padx=20)

        cols = ("ma_phieu", "ma_tv", "ky_thu", "ten_tv", "so_tien", "ngay_thu", "trang_thai")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=14)
        headers = ["Mã phiếu", "Mã TV", "Kỳ/Nội dung thu", "Họ tên", "Số tiền (VNĐ)", "Ngày thu", "Trạng thái"]
        widths = [100, 90, 190, 170, 130, 110, 115]
        for c, h, width in zip(cols, headers, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.chon_phieu)
        ttk.Label(self, text="Khoản mới mặc định Chưa đóng. Khi đổi sang Đã đóng, hệ thống tự ghi ngày thu.", style="Muted.TLabel").pack(anchor="w", pady=(5, 0))

    def loc_phieu(self, _event=None):
        self.xoa_form()
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for p in self.ql_hp.tim_kiem(self.ent_tim.get()):
            self.tree.insert("", "end", values=(p.ma_phieu, p.ma_tv, p.ky_thu, p.ten_tv, f"{p.so_tien:,.0f}", p.ngay_thu or "—", p.trang_thai))
        self.lbl_tong.config(text=f"Tổng đã thu: {self.ql_hp.tong_da_thu():,.0f} VNĐ")

    def chon_phieu(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ma, ma_tv, ky_thu, _, so_tien, _, trang_thai = self.tree.item(sel[0])["values"]
        self.ma_phieu_dang_chon = str(ma)
        self.ent_ma.configure(state="normal")
        self.ent_ma.delete(0, tk.END)
        self.ent_ma.insert(0, ma)
        self.ent_ma.configure(state="readonly")
        self.ent_matv.delete(0, tk.END)
        self.ent_matv.insert(0, ma_tv)
        self.ent_ky_thu.delete(0, tk.END)
        self.ent_ky_thu.insert(0, ky_thu)
        self.ent_tien.delete(0, tk.END)
        self.ent_tien.insert(0, str(so_tien).replace(",", ""))
        self.cbo_tt.set(trang_thai)

    def xoa_form(self):
        self.ma_phieu_dang_chon = None
        self.ent_ma.configure(state="normal")
        for ent in (self.ent_ma, self.ent_matv, self.ent_ky_thu, self.ent_tien):
            ent.delete(0, tk.END)
        self.cbo_tt.set("Chưa đóng")
        for item in self.tree.selection():
            self.tree.selection_remove(item)

    def them_phieu(self):
        if self.ma_phieu_dang_chon:
            messagebox.showinfo("Tạo phiếu mới", "Bấm Làm mới trước khi nhập phiếu thu mới.", parent=self)
            return
        ma = self.ent_ma.get().strip().upper()
        ma_tv = self.ent_matv.get().strip().upper()
        ky_thu = self.ent_ky_thu.get().strip()
        if not ma or not ma_tv or not ky_thu:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng nhập Mã phiếu, Mã TV và kỳ/nội dung thu!", parent=self)
            return
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showerror("Lỗi", f"Không tìm thấy thành viên mã {ma_tv}!")
            return
        try:
            so_tien = float(self.ent_tien.get())
            if not math.isfinite(so_tien) or so_tien <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Số tiền phải là số dương!")
            return

        trang_thai = self.cbo_tt.get()
        ngay = datetime.now().strftime("%d/%m/%Y") if trang_thai == "Đã đóng" else ""
        phieu = KhoanThuHoiPhi(ma, ma_tv, tv.ho_ten, so_tien, ngay, trang_thai, ky_thu)
        ok, msg = self.ql_hp.them_phieu(phieu)
        if ok:
            self.tai_du_lieu()
            self.xoa_form()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_phieu(self):
        ma_phieu = self.ma_phieu_dang_chon
        if not ma_phieu:
            messagebox.showwarning("Chú ý", "Chọn phiếu cần cập nhật!")
            return
        ma_tv = self.ent_matv.get().strip().upper()
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showerror("Lỗi", f"Không tìm thấy thành viên mã {ma_tv}!")
            return
        try:
            so_tien = float(self.ent_tien.get())
            if not math.isfinite(so_tien) or so_tien <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Số tiền phải là số dương!")
            return
        ky_thu = self.ent_ky_thu.get().strip()
        ok, msg = self.ql_hp.cap_nhat_phieu(ma_phieu, ma_tv, tv.ho_ten, so_tien, self.cbo_tt.get(), ky_thu)
        if ok:
            self.tai_du_lieu()
            self.xoa_form()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_phieu(self):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Xóa phiếu thu {ma}?"):
            ok, msg = self.ql_hp.xoa_phieu(ma)
            if ok:
                self.tai_du_lieu()
                self.xoa_form()
                messagebox.showinfo("Thành công", msg)
            else:
                messagebox.showerror("Lỗi", msg)


class TabHoiPhiSinhVien(ttk.Frame):
    def __init__(self, master, ql_hp, ma_tv=None):
        super().__init__(master, padding=10)
        self.ql_hp = ql_hp
        self.ma_tv = ma_tv

        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", pady=(0, 8))
        ttk.Label(frm_top, text="Tình trạng hội phí cá nhân").pack(side="left")

        cols = ("ma_phieu", "ky_thu", "so_tien", "ngay_thu", "trang_thai")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=16)
        headers = ["Mã phiếu", "Kỳ/Nội dung thu", "Số tiền (VNĐ)", "Ngày thu", "Trạng thái"]
        widths = [130, 240, 150, 150, 140]
        for c, h, width in zip(cols, headers, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        if not self.ma_tv:
            return
        for p in self.ql_hp.ds_hp:
            if p.ma_tv != self.ma_tv:
                continue
            self.tree.insert("", "end", values=(p.ma_phieu, p.ky_thu, f"{p.so_tien:,.0f}", p.ngay_thu or "—", p.trang_thai))
