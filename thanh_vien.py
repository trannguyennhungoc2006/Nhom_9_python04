import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from ban_va_quyen import (
    Nguoi, LuuTruJSON, FILE_THANH_VIEN, DANH_SACH_BAN,
    QuanLyTaiKhoan, CuaSoDangNhap, TabHoiPhi
)

# --- LỚP THANH VIEN (KẾ THỪA LỚP NGUOI) ---
class ThanhVien(Nguoi):
    def __init__(self, ma_dinh_danh, ho_ten, email, sdt, ban, chuc_vu="Thành viên", diem_hoat_dong=0):
        super().__init__(ma_dinh_danh, ho_ten, email, sdt)
        self.ban = ban
        self.chuc_vu = chuc_vu
        self.diem_hoat_dong = int(diem_hoat_dong)

    # Ghi đè phương thức to_dict() của lớp cha (Đa hình / Ghi đè)
    def to_dict(self):
        data = super().to_dict()
        data.update({
            "ban": self.ban,
            "chuc_vu": self.chuc_vu,
            "diem_hoat_dong": self.diem_hoat_dong
        })
        return data

    @classmethod
    def from_dict(cls, d):
        return cls(
            d["ma_dinh_danh"], d["ho_ten"], d["email"], d["sdt"],
            d.get("ban", "Ban Chuyên Môn"), d.get("chuc_vu", "Thành viên"),
            d.get("diem_hoat_dong", 0)
        )


# --- LỚP QUẢN LÝ THÀNH VIÊN ---
class QuanLyThanhVien:
    REGEX_MA = r"^TV\d{3,}$"
    REGEX_EMAIL = r"^[\w\.-]+@[\w\.-]+\.\w{2,}$"
    REGEX_SDT = r"^0\d{9}$"

    def __init__(self):
        self.ds_tv = self.tai_du_lieu()

    def tai_du_lieu(self):
        data = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        return [ThanhVien.from_dict(d) for d in data]

    def luu_du_lieu(self):
        return LuuTruJSON.ghi_file(FILE_THANH_VIEN, [tv.to_dict() for tv in self.ds_tv])

    def kiem_tra_hop_le(self, ma, ten, email, sdt):
        if not re.match(self.REGEX_MA, ma):
            return False, "Mã thành viên phải có dạng TV + ít nhất 3 chữ số (VD: TV001)."
        if not ten.strip():
            return False, "Họ tên không được để trống."
        if not re.match(self.REGEX_EMAIL, email):
            return False, "Email không đúng định dạng."
        if not re.match(self.REGEX_SDT, sdt):
            return False, "Số điện thoại phải gồm 10 chữ số, bắt đầu bằng 0."
        return True, ""

    def tim_theo_ma(self, ma):
        for tv in self.ds_tv:
            if tv.ma_dinh_danh == ma:
                return tv
        return None

    def them(self, tv):
        if self.tim_theo_ma(tv.ma_dinh_danh):
            return False, "Mã thành viên đã tồn tại!"
        self.ds_tv.append(tv)
        self.luu_du_lieu()
        return True, "Thêm thành viên thành công."

    def cap_nhat(self, ma, ho_ten, email, sdt, ban, chuc_vu):
        tv = self.tim_theo_ma(ma)
        if not tv:
            return False, "Không tìm thấy thành viên."
        tv.ho_ten = ho_ten
        tv._email = email
        tv._sdt = sdt
        tv.ban = ban
        tv.chuc_vu = chuc_vu
        self.luu_du_lieu()
        return True, "Cập nhật thành công."

    def xoa(self, ma):
        tv = self.tim_theo_ma(ma)
        if not tv:
            return False, "Không tìm thấy thành viên."
        self.ds_tv.remove(tv)
        self.luu_du_lieu()
        return True, "Đã xóa thành viên."

    def tim_kiem(self, tu_khoa="", ban_loc="Tất cả"):
        tk = tu_khoa.lower().strip()
        ket_qua = []
        for tv in self.ds_tv:
            khop_tu_khoa = (tk in tv.ma_dinh_danh.lower() or tk in tv.ho_ten.lower() or tk in tv.email.lower())
            khop_ban = (ban_loc == "Tất cả" or tv.ban == ban_loc)
            if khop_tu_khoa and khop_ban:
                ket_qua.append(tv)
        return ket_qua


# --- CUSTOM WIDGET: MEMBER CARD ---
class MemberCard(tk.Frame):
    """Custom Widget hiển thị thẻ thành viên trực quan."""
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg="#EBF5FB", bd=2, relief=tk.RIDGE, padx=12, pady=10, **kwargs)
        self.lbl_tieu_de = tk.Label(self, text="THẺ THÀNH VIÊN CLB", font=("Arial", 10, "bold"), bg="#2E86C1", fg="white", pady=3)
        self.lbl_tieu_de.pack(fill=tk.X, pady=(0, 8))

        self.lbl_ten = tk.Label(self, text="Chọn thành viên...", font=("Arial", 11, "bold"), bg="#EBF5FB", fg="#1B4F72")
        self.lbl_ten.pack(anchor=tk.W)

        self.lbl_chi_tiet = tk.Label(self, text="Mã: ---\nBan: ---\nChức vụ: ---\nĐiểm HĐ: 0", justify=tk.LEFT, bg="#EBF5FB", font=("Arial", 9))
        self.lbl_chi_tiet.pack(anchor=tk.W, pady=4)

    def cap_nhat_the(self, tv: ThanhVien):
        self.lbl_ten.config(text=tv.ho_ten)
        self.lbl_chi_tiet.config(
            text=f"Mã TV: {tv.ma_dinh_danh}\nBan: {tv.ban}\nChức vụ: {tv.chuc_vu}\nEmail: {tv.email}\nSĐT: {tv.sdt}\nĐiểm hoạt động: {tv.diem_hoat_dong}"
        )


# --- TAB QUẢN LÝ THÀNH VIÊN ---
class TabThanhVien(ttk.Frame):
    def __init__(self, parent, ql_tv, vai_tro):
        super().__init__(parent, padding=10)
        self.ql_tv = ql_tv
        self.vai_tro = vai_tro
        self.tao_giao_dien()
        self.hien_thi_danh_sach()

    def tao_giao_dien(self):
        # Khung trên: Form nhập + MemberCard
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, pady=(0, 10))

        frm_form = ttk.LabelFrame(top_frame, text="Thông tin thành viên", padding=10)
        frm_form.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        ttk.Label(frm_form, text="Mã TV (TVxxx):").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.ent_ma = ttk.Entry(frm_form, width=18)
        self.ent_ma.grid(row=0, column=1, padx=5, pady=3)

        ttk.Label(frm_form, text="Họ tên:").grid(row=0, column=2, sticky=tk.W, pady=3)
        self.ent_ten = ttk.Entry(frm_form, width=22)
        self.ent_ten.grid(row=0, column=3, padx=5, pady=3)

        ttk.Label(frm_form, text="Email:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.ent_email = ttk.Entry(frm_form, width=18)
        self.ent_email.grid(row=1, column=1, padx=5, pady=3)

        ttk.Label(frm_form, text="Số ĐT:").grid(row=1, column=2, sticky=tk.W, pady=3)
        self.ent_sdt = ttk.Entry(frm_form, width=22)
        self.ent_sdt.grid(row=1, column=3, padx=5, pady=3)

        ttk.Label(frm_form, text="Ban:").grid(row=2, column=0, sticky=tk.W, pady=3)
        self.cbo_ban = ttk.Combobox(frm_form, values=DANH_SACH_BAN, state="readonly", width=16)
        self.cbo_ban.current(1)
        self.cbo_ban.grid(row=2, column=1, padx=5, pady=3)

        ttk.Label(frm_form, text="Chức vụ:").grid(row=2, column=2, sticky=tk.W, pady=3)
        self.cbo_chuc_vu = ttk.Combobox(frm_form, values=["Thành viên", "Phó ban", "Trưởng ban", "Chủ nhiệm"], state="readonly", width=20)
        self.cbo_chuc_vu.current(0)
        self.cbo_chuc_vu.grid(row=2, column=3, padx=5, pady=3)

        # Nút CRUD
        btn_state = tk.NORMAL if self.vai_tro == "Admin" else tk.DISABLED
        frm_btn = ttk.Frame(frm_form)
        frm_btn.grid(row=3, column=0, columnspan=4, pady=8)
        ttk.Button(frm_btn, text="Thêm", command=self.them_tv, state=btn_state).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_btn, text="Cập nhật", command=self.sua_tv, state=btn_state).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_btn, text="Xóa", command=self.xoa_tv, state=btn_state).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_btn, text="Làm mới", command=self.xoa_form).pack(side=tk.LEFT, padx=4)

        # Custom Widget MemberCard bên phải
        self.card = MemberCard(top_frame, width=240)
        self.card.pack(side=tk.RIGHT, fill=tk.Y)

        # Thanh tìm kiếm & lọc
        frm_tim = ttk.Frame(self)
        frm_tim.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(frm_tim, text="Tìm kiếm (Mã/Tên/Email):").pack(side=tk.LEFT)
        self.ent_tim = ttk.Entry(frm_tim, width=25)
        self.ent_tim.pack(side=tk.LEFT, padx=5)
        self.ent_tim.bind("<KeyRelease>", lambda e: self.hien_thi_danh_sach())

        ttk.Label(frm_tim, text="Lọc theo Ban:").pack(side=tk.LEFT, padx=(10, 5))
        self.cbo_loc_ban = ttk.Combobox(frm_tim, values=["Tất cả"] + DANH_SACH_BAN, state="readonly", width=18)
        self.cbo_loc_ban.current(0)
        self.cbo_loc_ban.pack(side=tk.LEFT)
        self.cbo_loc_ban.bind("<<ComboboxSelected>>", lambda e: self.hien_thi_danh_sach())

        # Bảng Treeview
        cols = ("ma", "ten", "email", "sdt", "ban", "chuc_vu", "diem")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=11)
        headers = ["Mã TV", "Họ tên", "Email", "SĐT", "Ban phụ trách", "Chức vụ", "Điểm HĐ"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=115, anchor=tk.CENTER)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.chon_dong)

    def hien_thi_danh_sach(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        ds = self.ql_tv.tim_kiem(self.ent_tim.get(), self.cbo_loc_ban.get())
        for tv in ds:
            self.tree.insert("", tk.END, values=(tv.ma_dinh_danh, tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu, tv.diem_hoat_dong))

    def chon_dong(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        tv = self.ql_tv.tim_theo_ma(str(ma))
        if tv:
            self.ent_ma.delete(0, tk.END); self.ent_ma.insert(0, tv.ma_dinh_danh)
            self.ent_ten.delete(0, tk.END); self.ent_ten.insert(0, tv.ho_ten)
            self.ent_email.delete(0, tk.END); self.ent_email.insert(0, tv.email)
            self.ent_sdt.delete(0, tk.END); self.ent_sdt.insert(0, tv.sdt)
            self.cbo_ban.set(tv.ban)
            self.cbo_chuc_vu.set(tv.chuc_vu)
            self.card.cap_nhat_the(tv)

    def them_tv(self):
        ma, ten, email, sdt = self.ent_ma.get().strip(), self.ent_ten.get().strip(), self.ent_email.get().strip(), self.ent_sdt.get().strip()
        ok, err = self.ql_tv.kiem_tra_hop_le(ma, ten, email, sdt)
        if not ok:
            messagebox.showerror("Dữ liệu không hợp lệ", err)
            return
        ok, msg = self.ql_tv.them(ThanhVien(ma, ten, email, sdt, self.cbo_ban.get(), self.cbo_chuc_vu.get()))
        if ok:
            self.hien_thi_danh_sach()
            self.xoa_form()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_tv(self):
        ma, ten, email, sdt = self.ent_ma.get().strip(), self.ent_ten.get().strip(), self.ent_email.get().strip(), self.ent_sdt.get().strip()
        ok, err = self.ql_tv.kiem_tra_hop_le(ma, ten, email, sdt)
        if not ok:
            messagebox.showerror("Lỗi", err)
            return
        ok, msg = self.ql_tv.cap_nhat(ma, ten, email, sdt, self.cbo_ban.get(), self.cbo_chuc_vu.get())
        if ok:
            self.hien_thi_danh_sach()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_tv(self):
        ma = self.ent_ma.get().strip()
        if not ma:
            return
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn xóa thành viên {ma}?"):
            ok, msg = self.ql_tv.xoa(ma)
            if ok:
                self.hien_thi_danh_sach()
                self.xoa_form()
            else:
                messagebox.showerror("Lỗi", msg)

    def xoa_form(self):
        for ent in (self.ent_ma, self.ent_ten, self.ent_email, self.ent_sdt):
            ent.delete(0, tk.END)


# --- CỬA SỔ CHÍNH CỦA ỨNG DỤNG ---
class UngDungCLB(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Hệ thống Quản lý Câu lạc bộ Sinh viên - Nhóm 9")
        self.geometry("1020x660")
        self.withdraw()  # Ẩn cửa sổ chính chờ đăng nhập

        self.ql_tk = QuanLyTaiKhoan()
        self.tai_khoan_hien_tai = None
        CuaSoDangNhap(self, self.ql_tk, self.khoi_tao_giao_dien_chinh)

    def khoi_tao_giao_dien_chinh(self, tk_obj):
        # Import cục bộ để tránh vòng lặp import giữa các module
        from su_kien import QuanLySuKien, TabSuKien
        from Bao_cao_Thong_ke import TabThongKe

        self.tai_khoan_hien_tai = tk_obj
        self.deiconify()
        self.title(f"Quản lý CLB Sinh viên | Tài khoản: {tk_obj.ten_dang_nhap} ({tk_obj.vai_tro})")

        self.ql_tv = QuanLyThanhVien()
        self.ql_sk = QuanLySuKien()

        # Thanh Menu
        menubar = tk.Menu(self)
        menu_ht = tk.Menu(menubar, tearoff=0)
        menu_ht.add_command(label="Đổi mật khẩu", command=self.doi_mat_khau)
        menu_ht.add_separator()
        menu_ht.add_command(label="Thoát", command=self.thoat_ung_dung)
        menubar.add_cascade(label="Hệ thống", menu=menu_ht)
        self.config(menu=menubar)

        # Notebook nhiều tab
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        self.tab_tv = TabThanhVien(self.notebook, self.ql_tv, tk_obj.vai_tro)
        self.tab_sk = TabSuKien(self.notebook, self.ql_sk, self.ql_tv, tk_obj.vai_tro, self.tab_tv.hien_thi_danh_sach)
        self.tab_hp = TabHoiPhi(self.notebook, self.ql_tv, tk_obj.vai_tro)
        self.tab_tk = TabThongKe(self.notebook, self.ql_tv, self.ql_sk, self.lam_moi_tat_ca)

        self.notebook.add(self.tab_tv, text="Quản lý Thành viên")
        self.notebook.add(self.tab_sk, text="Sự kiện & Điểm danh")
        self.notebook.add(self.tab_hp, text="Khoản thu Hội phí")
        self.notebook.add(self.tab_tk, text="Thống kê & Báo cáo")

        self.protocol("WM_DELETE_WINDOW", self.thoat_ung_dung)

    def lam_moi_tat_ca(self):
        self.tab_tv.hien_thi_danh_sach()
        self.tab_sk.hien_thi_su_kien()
        self.tab_hp.hien_thi_bang()

    def doi_mat_khau(self):
        mk_cu = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu cũ:", show="*")
        if mk_cu is None:
            return
        mk_moi = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu mới:", show="*")
        if mk_moi is None:
            return
        ok, msg = self.ql_tk.doi_mat_khau(self.tai_khoan_hien_tai.ten_dang_nhap, mk_cu, mk_moi)
        messagebox.showinfo("Thông báo", msg) if ok else messagebox.showerror("Lỗi", msg)

    def thoat_ung_dung(self):
        if messagebox.askyesno("Xác nhận", "Bạn có muốn thoát ứng dụng không?"):
            self.destroy()
