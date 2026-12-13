import hashlib
import json
import logging
import os
import shutil
import sys
import tempfile
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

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
FILE_TIN_TUC = os.path.join(THU_MUC_DATA, "tin_tuc_api.json")
FILE_BAN = os.path.join(THU_MUC_DATA, "ban.json")

DANH_SACH_BAN = ["Ban Chuyên Môn", "Ban Sự Kiện", "Ban Truyền Thông", "Ban Hậu Cần"]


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
    @staticmethod
    def doc_file(duong_dan, mac_dinh):
        os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
        if not os.path.exists(duong_dan) or os.path.getsize(duong_dan) == 0:
            return mac_dinh
        try:
            with open(duong_dan, "r", encoding="utf-8") as f:
                du_lieu = json.load(f)
            if isinstance(mac_dinh, list) and not isinstance(du_lieu, list):
                return mac_dinh
            if isinstance(mac_dinh, list):
                du_lieu = [item for item in du_lieu if isinstance(item, dict)]
            return du_lieu
        except (json.JSONDecodeError, OSError):
            return mac_dinh

    @staticmethod
    def ghi_file(duong_dan, du_lieu):
        os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
        os.makedirs(THU_MUC_BACKUP, exist_ok=True)
        tep_tam = None
        try:
            if os.path.exists(duong_dan):
                ten_file = os.path.basename(duong_dan)
                shutil.copy2(duong_dan, os.path.join(THU_MUC_BACKUP, f"bak_{ten_file}"))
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
        ban.ten_ban, ban.mo_ta = ten_moi, mo_ta
        if self.luu_du_lieu():
            danh_sach_tv = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
            da_thay_doi_tv = False
            for tv in danh_sach_tv:
                if tv.get("ban") == ten_cu:
                    tv["ban"] = ten_moi
                    da_thay_doi_tv = True
            if da_thay_doi_tv:
                LuuTruJSON.ghi_file(FILE_THANH_VIEN, danh_sach_tv)
            return True, "Cập nhật ban thành công!"
        ban.ten_ban, ban.mo_ta = ban_cu
        self.luu_du_lieu()
        return False, "Không thể lưu danh sách ban!"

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
    def __init__(self, ten_dang_nhap, mat_khau_hash, vai_tro="SinhVien"):
        self.ten_dang_nhap = ten_dang_nhap
        self.mat_khau_hash = mat_khau_hash
        self.vai_tro = vai_tro  # "Admin" hoặc "SinhVien"

    @staticmethod
    def bam_mat_khau(mat_khau):
        return hashlib.sha256(mat_khau.encode("utf-8")).hexdigest()

    def to_dict(self):
        return {
            "ten_dang_nhap": self.ten_dang_nhap,
            "mat_khau_hash": self.mat_khau_hash,
            "vai_tro": self.vai_tro,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["ten_dang_nhap"], d["mat_khau_hash"], d.get("vai_tro", "SinhVien"))


class QuanLyTaiKhoan:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_TAI_KHOAN, [])
        self.ds_tk = [TaiKhoan.from_dict(x) for x in du_lieu]
        if not self.ds_tk:
            self.ds_tk = [
                TaiKhoan("admin", TaiKhoan.bam_mat_khau("123456"), "Admin"),
                TaiKhoan("sinhvien", TaiKhoan.bam_mat_khau("123456"), "SinhVien"),
            ]
            self.luu_du_lieu()

    def luu_du_lieu(self):
        LuuTruJSON.ghi_file(FILE_TAI_KHOAN, [tk_obj.to_dict() for tk_obj in self.ds_tk])

    def dang_nhap(self, ten_dn, mat_khau, vai_tro_chon):
        mk_hash = TaiKhoan.bam_mat_khau(mat_khau)
        for tk_obj in self.ds_tk:
            if tk_obj.ten_dang_nhap == ten_dn and tk_obj.mat_khau_hash == mk_hash:
                if tk_obj.vai_tro != vai_tro_chon:
                    ghi_nhat_ky("login_failed", ten_dn, "role_mismatch")
                    return None, f"Tài khoản này thuộc quyền {tk_obj.vai_tro}, không khớp quyền bạn đang chọn!"
                ghi_nhat_ky("login_success", ten_dn, tk_obj.vai_tro)
                return tk_obj, "Đăng nhập thành công!"
        ghi_nhat_ky("login_failed", ten_dn, "invalid_credentials")
        return None, "Sai tên đăng nhập hoặc mật khẩu!"

    def dang_ky_sinh_vien(self, ten_dn, mat_khau):
        ten_dn = ten_dn.strip()
        if len(ten_dn) < 3 or len(mat_khau) < 4:
            return False, "Tên đăng nhập >= 3 ký tự và mật khẩu >= 4 ký tự!"
        if any(t.ten_dang_nhap == ten_dn for t in self.ds_tk):
            return False, "Tên đăng nhập đã tồn tại!"
        self.ds_tk.append(TaiKhoan(ten_dn, TaiKhoan.bam_mat_khau(mat_khau), "SinhVien"))
        self.luu_du_lieu()
        ghi_nhat_ky("account_registered", ten_dn, "SinhVien")
        return True, "Đăng ký tài khoản Sinh viên thành công!"

    def doi_mat_khau(self, ten_dn, mk_cu, mk_moi):
        if len(mk_moi) < 4:
            return False, "Mật khẩu mới phải từ 4 ký tự trở lên!"
        for t in self.ds_tk:
            if t.ten_dang_nhap == ten_dn:
                if t.mat_khau_hash != TaiKhoan.bam_mat_khau(mk_cu):
                    return False, "Mật khẩu cũ không đúng!"
                t.mat_khau_hash = TaiKhoan.bam_mat_khau(mk_moi)
                self.luu_du_lieu()
                ghi_nhat_ky("password_changed", ten_dn)
                return True, "Đổi mật khẩu thành công!"
        return False, "Không tìm thấy tài khoản!"


class KhoanThuHoiPhi:
    def __init__(self, ma_phieu, ma_tv, ten_tv, so_tien, ngay_thu, trang_thai="Đã đóng"):
        self.ma_phieu = ma_phieu
        self.ma_tv = ma_tv
        self.ten_tv = ten_tv
        try:
            self.so_tien = float(so_tien)
        except (TypeError, ValueError):
            self.so_tien = 0.0
        self.ngay_thu = ngay_thu
        self.trang_thai = trang_thai

    def to_dict(self):
        return {
            "ma_phieu": self.ma_phieu,
            "ma_tv": self.ma_tv,
            "ten_tv": self.ten_tv,
            "so_tien": self.so_tien,
            "ngay_thu": self.ngay_thu,
            "trang_thai": self.trang_thai,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["ma_phieu"], d["ma_tv"], d["ten_tv"], d["so_tien"], d["ngay_thu"], d["trang_thai"])


class QuanLyHoiPhi:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_HOI_PHI, [])
        self.ds_hp = [KhoanThuHoiPhi.from_dict(x) for x in du_lieu]

    def luu_du_lieu(self):
        LuuTruJSON.ghi_file(FILE_HOI_PHI, [hp.to_dict() for hp in self.ds_hp])

    def them_phieu(self, phieu):
        if any(p.ma_phieu == phieu.ma_phieu for p in self.ds_hp):
            return False, "Mã phiếu thu đã tồn tại!"
        if not phieu.ma_phieu or not phieu.ma_tv:
            return False, "Mã phiếu và mã thành viên không được để trống!"
        if phieu.so_tien <= 0:
            return False, "Số tiền phải là số dương!"
        try:
            datetime.strptime(phieu.ngay_thu, "%d/%m/%Y")
        except (TypeError, ValueError):
            return False, "Ngày thu không hợp lệ!"
        self.ds_hp.append(phieu)
        self.luu_du_lieu()
        return True, "Đã thêm phiếu thu hội phí!"

    def xoa_phieu(self, ma_phieu):
        self.ds_hp = [p for p in self.ds_hp if p.ma_phieu != ma_phieu]
        self.luu_du_lieu()

    def tim_phieu(self, ma_phieu):
        for phieu in self.ds_hp:
            if phieu.ma_phieu == ma_phieu:
                return phieu
        return None

    def cap_nhat_phieu(self, ma_phieu, ma_tv, ten_tv, so_tien, trang_thai):
        phieu = self.tim_phieu(ma_phieu)
        if not phieu:
            return False, "Không tìm thấy phiếu thu!"
        try:
            so_tien = float(so_tien)
        except (TypeError, ValueError):
            return False, "Số tiền không hợp lệ!"
        if so_tien <= 0:
            return False, "Số tiền phải là số dương!"
        if not ma_tv:
            return False, "Mã thành viên không được để trống!"
        phieu.ma_tv = ma_tv
        phieu.ten_tv = ten_tv
        phieu.so_tien = so_tien
        phieu.trang_thai = trang_thai
        self.luu_du_lieu()
        return True, "Cập nhật phiếu thu thành công!"

    def tim_kiem(self, tu_khoa=""):
        tu_khoa = tu_khoa.lower().strip()
        return [
            p for p in self.ds_hp
            if tu_khoa in p.ma_phieu.lower()
            or tu_khoa in p.ma_tv.lower()
            or tu_khoa in p.ten_tv.lower()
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
        self.geometry("460x370")
        self.resizable(False, False)
        self.configure(bg="#F4F6F9")

        tk.Label(
            self,
            text="HỆ THỐNG QUẢN LÝ CLB SINH VIÊN",
            font=("Arial", 14, "bold"),
            bg="#1B365D",
            fg="white",
            pady=12,
        ).pack(fill="x")

        # 2 Button chọn quyền Admin hoặc Sinh viên
        tk.Label(self, text="Chọn quyền truy cập:", font=("Arial", 10, "bold"), bg="#F4F6F9").pack(pady=(14, 6))
        frm_role = tk.Frame(self, bg="#F4F6F9")
        frm_role.pack(pady=4)

        self.btn_admin = tk.Button(
            frm_role,
            text="Quản trị viên (Admin)",
            width=20,
            height=2,
            font=("Arial", 10, "bold"),
            command=lambda: self.chon_quyen("Admin"),
        )
        self.btn_admin.pack(side="left", padx=8)

        self.btn_sv = tk.Button(
            frm_role,
            text="Sinh viên",
            width=20,
            height=2,
            font=("Arial", 10, "bold"),
            command=lambda: self.chon_quyen("SinhVien"),
        )
        self.btn_sv.pack(side="left", padx=8)

        self.lbl_role_note = tk.Label(self, text="", font=("Arial", 9, "italic"), bg="#F4F6F9", fg="#1B4F72")
        self.lbl_role_note.pack(pady=(4, 8))

        # Form nhập tài khoản
        frm_form = tk.Frame(self, bg="#F4F6F9")
        frm_form.pack(pady=6)

        tk.Label(frm_form, text="Tên đăng nhập:", bg="#F4F6F9", font=("Arial", 10)).grid(row=0, column=0, sticky="w", pady=5, padx=6)
        self.ent_user = tk.Entry(frm_form, width=26, font=("Arial", 10))
        self.ent_user.grid(row=0, column=1, pady=5)

        tk.Label(frm_form, text="Mật khẩu:", bg="#F4F6F9", font=("Arial", 10)).grid(row=1, column=0, sticky="w", pady=5, padx=6)
        self.ent_pass = tk.Entry(frm_form, width=26, font=("Arial", 10), show="*")
        self.ent_pass.grid(row=1, column=1, pady=5)
        self.ent_pass.bind("<Return>", lambda e: self.xu_ly_dang_nhap())

        frm_btn = tk.Frame(self, bg="#F4F6F9")
        frm_btn.pack(pady=14)
        tk.Button(frm_btn, text="Đăng nhập", width=15, bg="#1B365D", fg="white", font=("Arial", 10, "bold"), command=self.xu_ly_dang_nhap).pack(side="left", padx=6)
        self.btn_reg = tk.Button(frm_btn, text="Đăng ký Sinh viên", width=16, bg="#1E8449", fg="white",disabledforeground="#555555", font=("Arial", 10), command=self.xu_ly_dang_ky)
        self.btn_reg.pack(side="left", padx=6)

        tk.Label(
            self,
            text="Mặc định: admin / 123456 (Admin)  |  sinhvien / 123456 (Sinh viên)",
            font=("Arial", 9),
            bg="#F4F6F9",
            fg="#555555",
        ).pack(side="bottom", pady=8)

        self.chon_quyen("Admin")

    def chon_quyen(self, quyen):
        self.vai_tro_chon.set(quyen)
        if quyen == "Admin":
            self.btn_admin.config(bg="#1B365D", fg="white", relief="sunken")
            self.btn_sv.config(bg="#D5DBDB", fg="#2C3E50", relief="raised")
            self.lbl_role_note.config(text="Đang chọn: Quyền Admin (Toàn quyền thêm, sửa, xóa, thống kê)")
            self.btn_reg.config(state="disabled", bg="#D5DBDB")
        else:
            self.btn_sv.config(bg="#1E8449", fg="white", relief="sunken")
            self.btn_admin.config(bg="#D5DBDB", fg="#2C3E50", relief="raised")
            self.lbl_role_note.config(text="Đang chọn: Quyền Sinh viên (Chỉ xem danh sách Admin đã thêm)")
            self.btn_reg.config(state="normal", bg="#1E8449", fg="white")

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
        user = self.ent_user.get().strip()
        pwd = self.ent_pass.get().strip()
        ok, msg = self.ql_tk.dang_ky_sinh_vien(user, pwd)
        if ok:
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showwarning("Lỗi đăng ký", msg)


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

        ttk.Label(frm, text="Số tiền (VNĐ):").grid(row=0, column=4, sticky="w", padx=4)
        self.ent_tien = ttk.Entry(frm, width=14)
        self.ent_tien.grid(row=0, column=5, padx=4)

        ttk.Label(frm, text="Trạng thái:").grid(row=0, column=6, sticky="w", padx=4)
        self.cbo_tt = ttk.Combobox(frm, values=["Đã đóng", "Chưa đóng"], state="readonly", width=12)
        self.cbo_tt.current(0)
        self.cbo_tt.grid(row=0, column=7, padx=4)

        frm_tim = ttk.Frame(frm)
        frm_tim.grid(row=2, column=0, columnspan=8, sticky="w", pady=4)
        ttk.Label(frm_tim, text="Tìm phiếu/Mã TV/Họ tên:").pack(side="left")
        self.ent_tim = ttk.Entry(frm_tim, width=28)
        self.ent_tim.pack(side="left", padx=4)
        self.ent_tim.bind("<KeyRelease>", lambda e: self.tai_du_lieu())

        frm_btn = ttk.Frame(frm)
        frm_btn.grid(row=1, column=0, columnspan=8, pady=6, sticky="w")
        ttk.Button(frm_btn, text="Thêm phiếu thu", command=self.them_phieu).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Cập nhật phiếu", command=self.sua_phieu).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Xóa phiếu chọn", command=self.xoa_phieu).pack(side="left", padx=4)
        self.lbl_tong = ttk.Label(frm_btn, text="Tổng đã thu: 0 VNĐ", font=("Arial", 10, "bold"), foreground="#1E8449")
        self.lbl_tong.pack(side="left", padx=20)

        cols = ("ma_phieu", "ma_tv", "ten_tv", "so_tien", "ngay_thu", "trang_thai")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=14)
        headers = ["Mã phiếu", "Mã TV", "Họ tên", "Số tiền (VNĐ)", "Ngày thu", "Trạng thái"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=130, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.chon_phieu)

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for p in self.ql_hp.tim_kiem(self.ent_tim.get()):
            self.tree.insert("", "end", values=(p.ma_phieu, p.ma_tv, p.ten_tv, f"{p.so_tien:,.0f}", p.ngay_thu, p.trang_thai))
        self.lbl_tong.config(text=f"Tổng đã thu: {self.ql_hp.tong_da_thu():,.0f} VNĐ")

    def chon_phieu(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ma, ma_tv, _, so_tien, _, trang_thai = self.tree.item(sel[0])["values"]
        self.ent_ma.delete(0, tk.END)
        self.ent_ma.insert(0, ma)
        self.ent_matv.delete(0, tk.END)
        self.ent_matv.insert(0, ma_tv)
        self.ent_tien.delete(0, tk.END)
        self.ent_tien.insert(0, str(so_tien).replace(",", ""))
        self.cbo_tt.set(trang_thai)

    def them_phieu(self):
        ma = self.ent_ma.get().strip().upper()
        ma_tv = self.ent_matv.get().strip().upper()
        if not ma or not ma_tv:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng nhập Mã phiếu và Mã TV!")
            return
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showerror("Lỗi", f"Không tìm thấy thành viên mã {ma_tv}!")
            return
        try:
            so_tien = float(self.ent_tien.get())
            if so_tien <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Số tiền phải là số dương!")
            return

        ngay = datetime.now().strftime("%d/%m/%Y")
        phieu = KhoanThuHoiPhi(ma, ma_tv, tv.ho_ten, so_tien, ngay, self.cbo_tt.get())
        ok, msg = self.ql_hp.them_phieu(phieu)
        if ok:
            self.tai_du_lieu()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_phieu(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Chú ý", "Chọn phiếu cần cập nhật!")
            return
        ma = self.ent_ma.get().strip().upper()
        ma_tv = self.ent_matv.get().strip().upper()
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showerror("Lỗi", f"Không tìm thấy thành viên mã {ma_tv}!")
            return
        try:
            so_tien = float(self.ent_tien.get())
            if so_tien <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Số tiền phải là số dương!")
            return
        ok, msg = self.ql_hp.cap_nhat_phieu(ma, ma_tv, tv.ho_ten, so_tien, self.cbo_tt.get())
        if ok:
            self.tai_du_lieu()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_phieu(self):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Xóa phiếu thu {ma}?"):
            self.ql_hp.xoa_phieu(ma)
            self.tai_du_lieu()


class TabHoiPhiSinhVien(ttk.Frame):
    def __init__(self, master, ql_hp):
        super().__init__(master, padding=10)
        self.ql_hp = ql_hp

        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", pady=(0, 8))
        ttk.Label(frm_top, text="Tra cứu Mã TV / Họ tên:").pack(side="left")
        self.ent_tim = ttk.Entry(frm_top, width=25)
        self.ent_tim.pack(side="left", padx=6)
        self.ent_tim.bind("<KeyRelease>", lambda e: self.tai_du_lieu())

        self.lbl_tong = ttk.Label(frm_top, text="", font=("Arial", 10, "bold"), foreground="#1E8449")
        self.lbl_tong.pack(side="right")

        cols = ("ma_phieu", "ma_tv", "ten_tv", "so_tien", "ngay_thu", "trang_thai")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=16)
        headers = ["Mã phiếu", "Mã TV", "Họ tên", "Số tiền (VNĐ)", "Ngày thu", "Trạng thái"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=130, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        kw = self.ent_tim.get().lower().strip()
        for p in self.ql_hp.ds_hp:
            if kw in p.ma_tv.lower() or kw in p.ten_tv.lower() or kw in p.ma_phieu.lower():
                self.tree.insert("", "end", values=(p.ma_phieu, p.ma_tv, p.ten_tv, f"{p.so_tien:,.0f}", p.ngay_thu, p.trang_thai))
        self.lbl_tong.config(text=f"Tổng quỹ CLB đã thu: {self.ql_hp.tong_da_thu():,.0f} VNĐ")
