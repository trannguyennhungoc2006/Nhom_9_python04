import os
import json
import shutil
import hashlib
import datetime
import tkinter as tk
from tkinter import ttk, messagebox

# --- CẤU HÌNH HẰNG SỐ ---
DATA_DIR = "data"
BACKUP_DIR = os.path.join(DATA_DIR, "backup")
FILE_TAI_KHOAN = os.path.join(DATA_DIR, "tai_khoan.json")
FILE_THANH_VIEN = os.path.join(DATA_DIR, "thanh_vien.json")
FILE_SU_KIEN = os.path.join(DATA_DIR, "su_kien.json")
FILE_DANG_KY = os.path.join(DATA_DIR, "dang_ky.json")
FILE_HOI_PHI = os.path.join(DATA_DIR, "hoi_phi.json")
FILE_CRAWL = os.path.join(DATA_DIR, "tin_tuc_api.json")

DANH_SACH_BAN = ["Ban Chủ Nhiệm", "Ban Chuyên Môn", "Ban Truyền Thông", "Ban Sự Kiện", "Ban Hậu Cần"]


# --- LỚP XỬ LÝ FILE JSON AN TOÀN ---
class LuuTruJSON:
    @staticmethod
    def dam_bao_thu_muc():
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(BACKUP_DIR, exist_ok=True)

    @staticmethod
    def doc_file(duong_dan, mac_dinh=None):
        LuuTruJSON.dam_bao_thu_muc()
        if mac_dinh is None:
            mac_dinh = []
        if not os.path.exists(duong_dan):
            return mac_dinh
        try:
            with open(duong_dan, "r", encoding="utf-8") as f:
                noi_dung = f.read().strip()
                if not noi_dung:
                    return mac_dinh
                return json.loads(noi_dung)
        except (json.JSONDecodeError, OSError) as e:
            messagebox.showwarning("Cảnh báo dữ liệu", f"File {os.path.basename(duong_dan)} bị lỗi định dạng ({e}). Sử dụng dữ liệu mặc định.")
            return mac_dinh

    @staticmethod
    def ghi_file(duong_dan, du_lieu):
        LuuTruJSON.dam_bao_thu_muc()
        try:
            # Sao lưu trước khi ghi đè
            if os.path.exists(duong_dan):
                ten_file = os.path.basename(duong_dan)
                shutil.copy2(duong_dan, os.path.join(BACKUP_DIR, f"bak_{ten_file}"))
            with open(duong_dan, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=4)
            return True
        except OSError as e:
            messagebox.showerror("Lỗi lưu file", f"Không thể ghi file {duong_dan}: {e}")
            return False


# --- CÁC LỚP NGHIỆP VỤ CỐT LÕI ---
class Nguoi:
    """Lớp cha cho các đối tượng con người trong hệ thống."""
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
    def ho_ten(self, gia_tri):
        if not gia_tri.strip():
            raise ValueError("Họ tên không được để trống.")
        self._ho_ten = gia_tri.strip()

    @property
    def email(self):
        return self._email

    @property
    def sdt(self):
        return self._sdt

    def to_dict(self):
        return {
            "ma_dinh_danh": self._ma_dinh_danh,
            "ho_ten": self._ho_ten,
            "email": self._email,
            "sdt": self._sdt
        }

    def hien_thi_thong_tin(self):
        return f"{self._ma_dinh_danh} - {self._ho_ten}"


class BanPhuTrach:
    def __init__(self, ma_ban, ten_ban, mo_ta=""):
        self.ma_ban = ma_ban
        self.ten_ban = ten_ban
        self.mo_ta = mo_ta


class KhoanThuHoiPhi:
    def __init__(self, ma_phieu, ma_tv, ten_tv, so_tien, ngay_thu, trang_thai="Đã đóng"):
        self.ma_phieu = ma_phieu
        self.ma_tv = ma_tv
        self.ten_tv = ten_tv
        self.so_tien = float(so_tien)
        self.ngay_thu = ngay_thu
        self.trang_thai = trang_thai

    def to_dict(self):
        return {
            "ma_phieu": self.ma_phieu,
            "ma_tv": self.ma_tv,
            "ten_tv": self.ten_tv,
            "so_tien": self.so_tien,
            "ngay_thu": self.ngay_thu,
            "trang_thai": self.trang_thai
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["ma_phieu"], d["ma_tv"], d["ten_tv"], d["so_tien"], d["ngay_thu"], d.get("trang_thai", "Đã đóng"))


class TaiKhoan:
    def __init__(self, ten_dang_nhap, mat_khau_hash, vai_tro="User", ma_dinh_danh=None):
        self.ten_dang_nhap = ten_dang_nhap
        self.mat_khau_hash = mat_khau_hash
        self.vai_tro = vai_tro  # "Admin" hoặc "User"
        self.ma_dinh_danh = ma_dinh_danh

    @staticmethod
    def bam_mat_khau(mat_khau):
        return hashlib.sha256(mat_khau.encode("utf-8")).hexdigest()

    def to_dict(self):
        return {
            "ten_dang_nhap": self.ten_dang_nhap,
            "mat_khau_hash": self.mat_khau_hash,
            "vai_tro": self.vai_tro,
            "ma_dinh_danh": self.ma_dinh_danh
        }

    def la_admin(self):
        return self.vai_tro == "Admin"

    def la_sinh_vien(self):
        return self.vai_tro == "User"


class QuanLyTaiKhoan:
    def __init__(self):
        self.ds_tk = self.tai_du_lieu()
        if not self.ds_tk:
            # Khởi tạo tài khoản mặc định
            self.ds_tk = [
                TaiKhoan("admin", TaiKhoan.bam_mat_khau("123456"), "Admin"),
                TaiKhoan("sinhvien", TaiKhoan.bam_mat_khau("123456"), "User")
            ]
            self.luu_du_lieu()

    def tai_du_lieu(self):
        data = LuuTruJSON.doc_file(FILE_TAI_KHOAN, [])
        return [
            TaiKhoan(
                d["ten_dang_nhap"],
                d["mat_khau_hash"],
                d["vai_tro"],
                d.get("ma_dinh_danh")
            )
            for d in data
        ]

    def luu_du_lieu(self):
        LuuTruJSON.ghi_file(FILE_TAI_KHOAN, [tk.to_dict() for tk in self.ds_tk])

    def dang_nhap(self, username, password, vai_tro=None):
        pw_hash = TaiKhoan.bam_mat_khau(password)
        for tk in self.ds_tk:
            if tk.ten_dang_nhap == username and tk.mat_khau_hash == pw_hash:
                if vai_tro is not None and tk.vai_tro != vai_tro:
                    return None
                return tk
        return None

    def tao_tai_khoan(self, username, password, vai_tro="User", ma_dinh_danh=None):
        if vai_tro != "User":
            return False, "Chỉ được đăng ký tài khoản Sinh viên."
        if not username.strip() or len(password) < 4:
            return False, "Tên đăng nhập không được trống và mật khẩu tối thiểu 4 ký tự."
        if any(tk.ten_dang_nhap == username for tk in self.ds_tk):
            return False, "Tên đăng nhập đã tồn tại."
        if ma_dinh_danh:
            if any(tk.ma_dinh_danh == ma_dinh_danh for tk in self.ds_tk):
                return False, "Thành viên này đã được liên kết với tài khoản khác."
        self.ds_tk.append(TaiKhoan(username.strip(), TaiKhoan.bam_mat_khau(password), "User", ma_dinh_danh))
        self.luu_du_lieu()
        return True, "Tạo tài khoản thành công!"

    def tao_tai_khoan_sinh_vien(self, username, password, ma_dinh_danh):
        ma_dinh_danh = ma_dinh_danh.strip()
        if not ma_dinh_danh:
            return False, "Vui lòng nhập mã thành viên."

        ds_thanh_vien = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        if not any(tv.get("ma_dinh_danh") == ma_dinh_danh for tv in ds_thanh_vien):
            return False, "Không tìm thấy thành viên với mã này."

        return self.tao_tai_khoan(username, password, "User", ma_dinh_danh)

    def doi_mat_khau(self, username, mk_cu, mk_moi):
        if len(mk_moi) < 4:
            return False, "Mật khẩu mới phải có ít nhất 4 ký tự."
        for tk in self.ds_tk:
            if tk.ten_dang_nhap == username:
                if tk.mat_khau_hash != TaiKhoan.bam_mat_khau(mk_cu):
                    return False, "Mật khẩu cũ không chính xác."
                tk.mat_khau_hash = TaiKhoan.bam_mat_khau(mk_moi)
                self.luu_du_lieu()
                return True, "Đổi mật khẩu thành công!"
        return False, "Không tìm thấy tài khoản."


# --- GIAO DIỆN ĐĂNG NHẬP ---
class CuaSoDangNhap(tk.Toplevel):
    def __init__(self, master, ql_tk, callback_thanh_cong):
        super().__init__(master)
        self.title("Đăng nhập - Quản lý CLB Sinh viên")
        self.geometry("380x270")
        self.resizable(False, False)
        self.ql_tk = ql_tk
        self.callback_thanh_cong = callback_thanh_cong
        self.protocol("WM_DELETE_WINDOW", master.destroy)

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="ĐĂNG NHẬP HỆ THỐNG CLB", font=("Arial", 13, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 15))

        ttk.Label(frame, text="Tên đăng nhập:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.ent_user = ttk.Entry(frame, width=25)
        self.ent_user.grid(row=1, column=1, pady=5)
        self.ent_user.insert(0, "admin")

        ttk.Label(frame, text="Mật khẩu:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.ent_pass = ttk.Entry(frame, width=25, show="*")
        self.ent_pass.grid(row=2, column=1, pady=5)
        self.ent_pass.insert(0, "123456")

        ttk.Label(frame, text="Mã TV (đăng ký SV):").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.ent_ma_tv = ttk.Entry(frame, width=25)
        self.ent_ma_tv.grid(row=3, column=1, pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=15)
        ttk.Button(btn_frame, text="Đăng nhập Admin", command=self.xu_ly_dang_nhap_admin).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Đăng nhập Sinh viên", command=self.xu_ly_dang_nhap).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Đăng ký Sinh viên", command=self.xu_ly_dang_ky).pack(side=tk.LEFT, padx=5)

        ttk.Label(
            frame,
            text="Mặc định: admin/123456 hoặc sinhvien/123456",
            font=("Arial", 8, "italic")
        ).grid(row=5, column=0, columnspan=2)
        self.bind("<Return>", lambda e: self.xu_ly_dang_nhap())

    def _xu_ly_dang_nhap_theo_vai_tro(self, vai_tro):
        tk_obj = self.ql_tk.dang_nhap(
            self.ent_user.get().strip(),
            self.ent_pass.get(),
            vai_tro
        )
        if tk_obj:
            self.destroy()
            if tk_obj.la_admin():
                self.callback_thanh_cong(tk_obj)
            else:
                CuaSoSinhVien(self.master, tk_obj)
        else:
            messagebox.showerror("Lỗi", "Sai tài khoản, mật khẩu hoặc vai trò đăng nhập!")

    def xu_ly_dang_nhap_admin(self):
        self._xu_ly_dang_nhap_theo_vai_tro("Admin")

    def xu_ly_dang_nhap(self):
        self._xu_ly_dang_nhap_theo_vai_tro("User")

    def xu_ly_dang_ky(self):
        ok, msg = self.ql_tk.tao_tai_khoan_sinh_vien(
            self.ent_user.get().strip(),
            self.ent_pass.get(),
            self.ent_ma_tv.get()
        )
        if ok:
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showwarning("Thông báo", msg)


class CuaSoSinhVien(tk.Toplevel):
    def __init__(self, master, tai_khoan):
        super().__init__(master)
        self.title("Thông tin cá nhân Sinh viên")
        self.geometry("430x390")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", master.destroy)

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            frame,
            text="HỒ SƠ CÁ NHÂN",
            font=("Arial", 13, "bold")
        ).pack(pady=(0, 15))

        ds_thanh_vien = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        thong_tin = next(
            (
                tv for tv in ds_thanh_vien
                if tv.get("ma_dinh_danh") == tai_khoan.ma_dinh_danh
            ),
            None
        )

        if thong_tin is None:
            ttk.Label(
                frame,
                text="Tài khoản chưa được liên kết với hồ sơ thành viên.",
                foreground="red",
                wraplength=360,
                justify=tk.CENTER
            ).pack(pady=20)
            return

        cac_truong = [
            ("Mã thành viên", thong_tin.get("ma_dinh_danh", "")),
            ("Họ tên", thong_tin.get("ho_ten", "")),
            ("Email", thong_tin.get("email", "")),
            ("Số điện thoại", thong_tin.get("sdt", "")),
            ("Ban", thong_tin.get("ban", "")),
            ("Chức vụ", thong_tin.get("chuc_vu", "")),
            ("Điểm hoạt động", thong_tin.get("diem_hoat_dong", 0))
        ]
        for nhan, gia_tri in cac_truong:
            dong = ttk.Frame(frame)
            dong.pack(fill=tk.X, pady=4)
            ttk.Label(dong, text=f"{nhan}:", width=18).pack(side=tk.LEFT)
            ttk.Label(dong, text=str(gia_tri), wraplength=260).pack(side=tk.LEFT)


# --- TAB QUẢN LÝ HỘI PHÍ ---
class TabHoiPhi(ttk.Frame):
    def __init__(self, parent, ql_tv, vai_tro):
        super().__init__(parent, padding=10)
        self.ql_tv = ql_tv
        self.vai_tro = vai_tro
        self.ds_hoi_phi = [KhoanThuHoiPhi.from_dict(d) for d in LuuTruJSON.doc_file(FILE_HOI_PHI, [])]
        self.tao_giao_dien()
        self.hien_thi_bang()

    def tao_giao_dien(self):
        frm_nhap = ttk.LabelFrame(self, text="Ghi nhận khoản thu hội phí", padding=10)
        frm_nhap.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(frm_nhap, text="Mã phiếu:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=4)
        self.ent_ma_phieu = ttk.Entry(frm_nhap, width=15)
        self.ent_ma_phieu.grid(row=0, column=1, padx=5, pady=4)

        ttk.Label(frm_nhap, text="Mã thành viên:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=4)
        self.ent_ma_tv = ttk.Entry(frm_nhap, width=15)
        self.ent_ma_tv.grid(row=0, column=3, padx=5, pady=4)

        ttk.Label(frm_nhap, text="Số tiền (VNĐ):").grid(row=0, column=4, sticky=tk.W, padx=5, pady=4)
        self.ent_so_tien = ttk.Entry(frm_nhap, width=15)
        self.ent_so_tien.grid(row=0, column=5, padx=5, pady=4)
        self.ent_so_tien.insert(0, "50000")

        ttk.Label(frm_nhap, text="Trạng thái:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=4)
        self.cbo_trang_thai = ttk.Combobox(frm_nhap, values=["Đã đóng", "Chưa đóng"], state="readonly", width=13)
        self.cbo_trang_thai.current(0)
        self.cbo_trang_thai.grid(row=1, column=1, padx=5, pady=4)

        btn_state = tk.NORMAL if self.vai_tro == "Admin" else tk.DISABLED
        ttk.Button(frm_nhap, text="Thêm khoản thu", command=self.them_khoan_thu, state=btn_state).grid(row=1, column=2, padx=5, pady=4)
        ttk.Button(frm_nhap, text="Xóa khoản thu", command=self.xoa_khoan_thu, state=btn_state).grid(row=1, column=3, padx=5, pady=4)
        self.lbl_tong = ttk.Label(frm_nhap, text="Tổng thu: 0 VNĐ", font=("Arial", 10, "bold"), foreground="blue")
        self.lbl_tong.grid(row=1, column=4, columnspan=2, sticky=tk.E, padx=5)

        cols = ("ma_phieu", "ma_tv", "ten_tv", "so_tien", "ngay_thu", "trang_thai")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        headers = ["Mã phiếu", "Mã TV", "Họ tên", "Số tiền (VNĐ)", "Ngày thu", "Trạng thái"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=120, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True)

    def hien_thi_bang(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        tong = 0
        for hp in self.ds_hoi_phi:
            self.tree.insert("", tk.END, values=(hp.ma_phieu, hp.ma_tv, hp.ten_tv, f"{hp.so_tien:,.0f}", hp.ngay_thu, hp.trang_thai))
            if hp.trang_thai == "Đã đóng":
                tong += hp.so_tien
        self.lbl_tong.config(text=f"Tổng đã thu: {tong:,.0f} VNĐ")

    def them_khoan_thu(self):
        ma_p = self.ent_ma_phieu.get().strip()
        ma_tv = self.ent_ma_tv.get().strip()
        if not ma_p or not ma_tv:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập mã phiếu và mã thành viên.")
            return
        if any(hp.ma_phieu == ma_p for hp in self.ds_hoi_phi):
            messagebox.showerror("Trùng mã", "Mã phiếu đã tồn tại.")
            return
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showerror("Lỗi", "Không tìm thấy thành viên với mã này.")
            return
        try:
            tien = float(self.ent_so_tien.get().strip())
            if tien <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Số tiền phải là số dương.")
            return

        ngay = datetime.date.today().strftime("%Y-%m-%d")
        self.ds_hoi_phi.append(KhoanThuHoiPhi(ma_p, tv.ma_dinh_danh, tv.ho_ten, tien, ngay, self.cbo_trang_thai.get()))
        LuuTruJSON.ghi_file(FILE_HOI_PHI, [x.to_dict() for x in self.ds_hoi_phi])
        self.hien_thi_bang()

    def xoa_khoan_thu(self):
        sel = self.tree.selection()
        if not sel:
            return
        ma_p = self.tree.item(sel[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Xóa phiếu thu {ma_p}?"):
            self.ds_hoi_phi = [x for x in self.ds_hoi_phi if x.ma_phieu != ma_p]
            LuuTruJSON.ghi_file(FILE_HOI_PHI, [x.to_dict() for x in self.ds_hoi_phi])
            self.hien_thi_bang()
