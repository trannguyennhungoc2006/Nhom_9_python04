import re
import os
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from ban_va_quyen import (
    DANH_SACH_BAN,
    FILE_BAN,
    FILE_DANG_KY,
    FILE_HOI_PHI,
    FILE_SU_KIEN,
    FILE_TAI_KHOAN,
    FILE_TIN_TUC,
    FILE_THANH_VIEN,
    LuuTruJSON,
    Nguoi,
    QuanLyBan,
    QuanLyHoiPhi,
    THU_MUC_BACKUP,
    TabBanAdmin,
    TabHoiPhiAdmin,
    TabHoiPhiSinhVien,
    ghi_nhat_ky,
)


class ThanhVien(Nguoi):
    def __init__(self, ma_dinh_danh, ho_ten, email, sdt, ban, chuc_vu="Thành viên", diem_hoat_dong=0):
        super().__init__(ma_dinh_danh, ho_ten, email, sdt)
        self.ban = ban
        self.chuc_vu = chuc_vu
        self.diem_hoat_dong = int(diem_hoat_dong)

    def to_dict(self):
        d = super().to_dict()
        d.update({"ban": self.ban, "chuc_vu": self.chuc_vu, "diem_hoat_dong": self.diem_hoat_dong})
        return d

    @classmethod
    def from_dict(cls, d):
        try:
            diem = max(0, int(d.get("diem_hoat_dong", 0)))
        except (TypeError, ValueError):
            diem = 0
        return cls(
            str(d.get("ma_dinh_danh", "")).strip().upper(),
            str(d.get("ho_ten", "")).strip(),
            str(d.get("email", "")).strip(),
            str(d.get("sdt", "")).strip(),
            d.get("ban", DANH_SACH_BAN[0]),
            d.get("chuc_vu", "Thành viên"),
            diem,
        )


class QuanLyThanhVien:
    def __init__(self):
        du_lieu = LuuTruJSON.doc_file(FILE_THANH_VIEN, [])
        self.ds_tv = [ThanhVien.from_dict(x) for x in du_lieu]

    def luu_du_lieu(self):
        LuuTruJSON.ghi_file(FILE_THANH_VIEN, [tv.to_dict() for tv in self.ds_tv])

    @staticmethod
    def kiem_tra_hop_le(ma, ten, email, sdt):
        if not re.match(r"^TV\d{3,}$", ma):
            return False, "Mã thành viên phải có dạng TVxxx (VD: TV001)!"
        if not ten:
            return False, "Họ tên không được để trống!"
        if not re.match(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$", email):
            return False, "Định dạng Email không hợp lệ!"
        if not re.match(r"^0\d{9}$", sdt):
            return False, "Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 0!"
        return True, ""

    def tim_theo_ma(self, ma):
        for tv in self.ds_tv:
            if tv.ma_dinh_danh == ma:
                return tv
        return None

    def them(self, tv):
        if self.tim_theo_ma(tv.ma_dinh_danh):
            return False, "Trùng mã thành viên!"
        self.ds_tv.append(tv)
        self.luu_du_lieu()
        ghi_nhat_ky("member_created", chi_tiet=tv.ma_dinh_danh)
        return True, "Thêm thành viên thành công!"

    def cap_nhat(self, ma, ten, email, sdt, ban, chuc_vu):
        tv = self.tim_theo_ma(ma)
        if not tv:
            return False, "Không tìm thấy mã thành viên cần sửa!"
        tv.ho_ten, tv.email, tv.sdt = ten, email, sdt
        tv.ban, tv.chuc_vu = ban, chuc_vu
        self.luu_du_lieu()
        ghi_nhat_ky("member_updated", chi_tiet=ma)
        return True, "Cập nhật thành công!"

    def xoa(self, ma):
        da_ton_tai = self.tim_theo_ma(ma) is not None
        self.ds_tv = [tv for tv in self.ds_tv if tv.ma_dinh_danh != ma]
        if da_ton_tai:
            self.luu_du_lieu()

            dang_ky = LuuTruJSON.doc_file(FILE_DANG_KY, [])
            dang_ky_conlai = [dk for dk in dang_ky if dk.get("ma_tv") != ma]
            if len(dang_ky_conlai) != len(dang_ky):
                LuuTruJSON.ghi_file(FILE_DANG_KY, dang_ky_conlai)

            hoi_phi = LuuTruJSON.doc_file(FILE_HOI_PHI, [])
            hoi_phi_conlai = [phieu for phieu in hoi_phi if phieu.get("ma_tv") != ma]
            if len(hoi_phi_conlai) != len(hoi_phi):
                LuuTruJSON.ghi_file(FILE_HOI_PHI, hoi_phi_conlai)

            ghi_nhat_ky("member_deleted", chi_tiet=ma)


class MemberCard(tk.Frame):
    """Custom Widget hiển thị thẻ thành viên CLB."""
    def __init__(self, master, **kwargs):
        super().__init__(master, bg="#EBF5FB", bd=2, relief="groove", padx=12, pady=10, **kwargs)
        tk.Label(self, text="THẺ THÀNH VIÊN CLB", bg="#2874A6", fg="white", font=("Arial", 10, "bold"), pady=4).pack(fill="x")
        self.lbl_ten = tk.Label(self, text="Chọn thành viên...", bg="#EBF5FB", fg="#1B365D", font=("Arial", 11, "bold"), pady=6)
        self.lbl_ten.pack(anchor="w")
        self.lbl_info = tk.Label(self, text="Mã: ---\nBan: ---\nChức vụ: ---\nĐiểm HĐ: 0", bg="#EBF5FB", justify="left", font=("Arial", 10))
        self.lbl_info.pack(anchor="w")

    def cap_nhat(self, tv):
        if not tv:
            self.lbl_ten.config(text="Chọn thành viên...")
            self.lbl_info.config(text="Mã: ---\nBan: ---\nChức vụ: ---\nĐiểm HĐ: 0")
            return
        self.lbl_ten.config(text=tv.ho_ten)
        self.lbl_info.config(text=f"Mã: {tv.ma_dinh_danh}\nBan: {tv.ban}\nChức vụ: {tv.chuc_vu}\nĐiểm HĐ: {tv.diem_hoat_dong}")


class TabThanhVienAdmin(ttk.Frame):
    def __init__(self, master, ql_tv):
        super().__init__(master, padding=10)
        self.ql_tv = ql_tv
        self.tao_giao_dien()
        self.tai_du_lieu()

    def tao_giao_dien(self):
        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", pady=(0, 8))

        frm_form = ttk.LabelFrame(frm_top, text="Thông tin thành viên (Admin)", padding=8)
        frm_form.pack(side="left", fill="both", expand=True, padx=(0, 8))

        ttk.Label(frm_form, text="Mã TV (TVxxx):").grid(row=0, column=0, sticky="w", pady=3, padx=4)
        self.ent_ma = ttk.Entry(frm_form, width=18)
        self.ent_ma.grid(row=0, column=1, padx=4)

        ttk.Label(frm_form, text="Họ tên:").grid(row=0, column=2, sticky="w", pady=3, padx=4)
        self.ent_ten = ttk.Entry(frm_form, width=22)
        self.ent_ten.grid(row=0, column=3, padx=4)

        ttk.Label(frm_form, text="Email:").grid(row=1, column=0, sticky="w", pady=3, padx=4)
        self.ent_email = ttk.Entry(frm_form, width=18)
        self.ent_email.grid(row=1, column=1, padx=4)

        ttk.Label(frm_form, text="Số ĐT:").grid(row=1, column=2, sticky="w", pady=3, padx=4)
        self.ent_sdt = ttk.Entry(frm_form, width=22)
        self.ent_sdt.grid(row=1, column=3, padx=4)

        ttk.Label(frm_form, text="Ban:").grid(row=2, column=0, sticky="w", pady=3, padx=4)
        self.cbo_ban = ttk.Combobox(frm_form, values=DANH_SACH_BAN, state="readonly", width=16)
        self.cbo_ban.current(0)
        self.cbo_ban.grid(row=2, column=1, padx=4)

        ttk.Label(frm_form, text="Chức vụ:").grid(row=2, column=2, sticky="w", pady=3, padx=4)
        self.cbo_cv = ttk.Combobox(frm_form, values=["Thành viên", "Trưởng ban", "Phó chủ nhiệm", "Chủ nhiệm"], state="readonly", width=20)
        self.cbo_cv.current(0)
        self.cbo_cv.grid(row=2, column=3, padx=4)

        frm_btn = ttk.Frame(frm_form)
        frm_btn.grid(row=3, column=0, columnspan=4, pady=8)
        ttk.Button(frm_btn, text="Thêm", command=self.them_tv).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Cập nhật", command=self.sua_tv).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Xóa", command=self.xoa_tv).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Làm mới", command=self.xoa_form).pack(side="left", padx=4)

        self.card = MemberCard(frm_top, width=230)
        self.card.pack(side="right", fill="y")

        frm_loc = ttk.Frame(self)
        frm_loc.pack(fill="x", pady=4)
        ttk.Label(frm_loc, text="Tìm kiếm (Mã/Tên/Email):").pack(side="left")
        self.ent_tim = ttk.Entry(frm_loc, width=24)
        self.ent_tim.pack(side="left", padx=6)
        self.ent_tim.bind("<KeyRelease>", lambda e: self.tai_du_lieu())

        ttk.Label(frm_loc, text="Lọc theo Ban:").pack(side="left", padx=(12, 4))
        self.cbo_loc = ttk.Combobox(frm_loc, values=["Tất cả"] + DANH_SACH_BAN, state="readonly", width=18)
        self.cbo_loc.current(0)
        self.cbo_loc.pack(side="left")
        self.cbo_loc.bind("<<ComboboxSelected>>", lambda e: self.tai_du_lieu())

        cols = ("ma", "ten", "email", "sdt", "ban", "cv", "diem")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        headers = ["Mã TV", "Họ tên", "Email", "SĐT", "Ban phụ trách", "Chức vụ", "Điểm HĐ"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=120, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.chon_dong)

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        kw = self.ent_tim.get().lower().strip()
        ban = self.cbo_loc.get()
        for tv in self.ql_tv.ds_tv:
            khop_kw = kw in tv.ma_dinh_danh.lower() or kw in tv.ho_ten.lower() or kw in tv.email.lower()
            khop_ban = ban == "Tất cả" or tv.ban == ban
            if khop_kw and khop_ban:
                self.tree.insert("", "end", values=(tv.ma_dinh_danh, tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu, tv.diem_hoat_dong))

    def tai_lai_danh_sach_ban(self):
        self.cbo_ban.config(values=DANH_SACH_BAN)
        self.cbo_loc.config(values=["Tất cả"] + DANH_SACH_BAN)
        if self.cbo_ban.get() not in DANH_SACH_BAN:
            self.cbo_ban.current(0)
        if self.cbo_loc.get() not in ["Tất cả"] + DANH_SACH_BAN:
            self.cbo_loc.current(0)

    def chon_dong(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        tv = self.ql_tv.tim_theo_ma(ma)
        if tv:
            self.ent_ma.delete(0, tk.END); self.ent_ma.insert(0, tv.ma_dinh_danh)
            self.ent_ten.delete(0, tk.END); self.ent_ten.insert(0, tv.ho_ten)
            self.ent_email.delete(0, tk.END); self.ent_email.insert(0, tv.email)
            self.ent_sdt.delete(0, tk.END); self.ent_sdt.insert(0, tv.sdt)
            self.cbo_ban.set(tv.ban)
            self.cbo_cv.set(tv.chuc_vu)
            self.card.cap_nhat(tv)

    def xoa_form(self):
        for ent in (self.ent_ma, self.ent_ten, self.ent_email, self.ent_sdt):
            ent.delete(0, tk.END)
        self.card.cap_nhat(None)

    def them_tv(self):
        ma = self.ent_ma.get().strip().upper()
        ten, email, sdt = self.ent_ten.get().strip(), self.ent_email.get().strip(), self.ent_sdt.get().strip()
        ok, err = QuanLyThanhVien.kiem_tra_hop_le(ma, ten, email, sdt)
        if not ok:
            messagebox.showerror("Lỗi định dạng", err)
            return
        ok, msg = self.ql_tv.them(ThanhVien(ma, ten, email, sdt, self.cbo_ban.get(), self.cbo_cv.get()))
        if ok:
            self.tai_du_lieu()
            self.xoa_form()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_tv(self):
        ma = self.ent_ma.get().strip().upper()
        ten, email, sdt = self.ent_ten.get().strip(), self.ent_email.get().strip(), self.ent_sdt.get().strip()
        ok, err = QuanLyThanhVien.kiem_tra_hop_le(ma, ten, email, sdt)
        if not ok:
            messagebox.showerror("Lỗi định dạng", err)
            return
        ok, msg = self.ql_tv.cap_nhat(ma, ten, email, sdt, self.cbo_ban.get(), self.cbo_cv.get())
        if ok:
            self.tai_du_lieu()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_tv(self):
        ma = self.ent_ma.get().strip().upper()
        if not ma:
            return
        if messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc muốn xóa thành viên {ma}?"):
            self.ql_tv.xoa(ma)
            self.tai_du_lieu()
            self.xoa_form()


class TabThanhVienSinhVien(ttk.Frame):
    """Giao diện chỉ xem danh sách thành viên dành riêng cho Sinh viên."""
    def __init__(self, master, ql_tv):
        super().__init__(master, padding=10)
        self.ql_tv = ql_tv

        frm_loc = ttk.Frame(self)
        frm_loc.pack(fill="x", pady=(0, 8))
        ttk.Label(frm_loc, text="Tìm kiếm thành viên:").pack(side="left")
        self.ent_tim = ttk.Entry(frm_loc, width=26)
        self.ent_tim.pack(side="left", padx=6)
        self.ent_tim.bind("<KeyRelease>", lambda e: self.tai_du_lieu())

        ttk.Label(frm_loc, text="Lọc theo Ban:").pack(side="left", padx=(12, 4))
        self.cbo_loc = ttk.Combobox(frm_loc, values=["Tất cả"] + DANH_SACH_BAN, state="readonly", width=18)
        self.cbo_loc.current(0)
        self.cbo_loc.pack(side="left")
        self.cbo_loc.bind("<<ComboboxSelected>>", lambda e: self.tai_du_lieu())

        frm_body = ttk.Frame(self)
        frm_body.pack(fill="both", expand=True)

        cols = ("ma", "ten", "email", "sdt", "ban", "cv", "diem")
        self.tree = ttk.Treeview(frm_body, columns=cols, show="headings", height=16)
        headers = ["Mã TV", "Họ tên", "Email", "SĐT", "Ban phụ trách", "Chức vụ", "Điểm HĐ"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=105, anchor="center")
        self.tree.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self.chon_dong)

        self.card = MemberCard(frm_body, width=220)
        self.card.pack(side="right", fill="y")
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        kw = self.ent_tim.get().lower().strip()
        ban = self.cbo_loc.get()
        for tv in self.ql_tv.ds_tv:
            if (kw in tv.ma_dinh_danh.lower() or kw in tv.ho_ten.lower() or kw in tv.email.lower()) and (ban == "Tất cả" or tv.ban == ban):
                self.tree.insert("", "end", values=(tv.ma_dinh_danh, tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu, tv.diem_hoat_dong))

    def chon_dong(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        self.card.cap_nhat(self.ql_tv.tim_theo_ma(ma))


class GiaoDienAdmin(tk.Tk):
    """Cửa sổ chính dành riêng cho Quản trị viên (Toàn quyền chỉnh sửa)."""
    def __init__(self, tai_khoan, ql_tk, on_logout):
        super().__init__()
        self.tai_khoan = tai_khoan
        self.ql_tk = ql_tk
        self.on_logout = on_logout

        self.title(f"QUẢN TRỊ CLB SINH VIÊN (ADMIN) | {tai_khoan.ten_dang_nhap}")
        self.geometry("1040x650")

        from su_kien import QuanLySuKien, TabSuKienAdmin
        from Bao_cao_Thong_ke import TabThongKeAdmin, ThongKeHoatDong

        ql_ban = QuanLyBan()
        self.ql_tv = QuanLyThanhVien()
        self.ql_hp = QuanLyHoiPhi()
        self.ql_sk = QuanLySuKien()
        self.tk_hd = ThongKeHoatDong(self.ql_tv, self.ql_sk)

        self.tao_menu()
        tk.Label(
            self,
            text=f"BẢNG ĐIỀU KHIỂN QUẢN TRỊ VIÊN (ADMIN) — Xin chào: {tai_khoan.ten_dang_nhap}",
            bg="#1B365D",
            fg="white",
            font=("Arial", 11, "bold"),
            pady=8,
        ).pack(fill="x")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_tv = TabThanhVienAdmin(nb, self.ql_tv)
        self.tab_sk = TabSuKienAdmin(nb, self.ql_sk, self.ql_tv, self.tab_tv.tai_du_lieu)
        self.tab_hp = TabHoiPhiAdmin(nb, self.ql_hp, self.ql_tv)
        self.tab_ban = TabBanAdmin(nb, ql_ban, self.tab_tv.tai_lai_danh_sach_ban)
        self.tab_tk = TabThongKeAdmin(nb, self.tk_hd, self.lam_moi_tat_ca)

        nb.add(self.tab_tv, text="Quản lý Thành viên")
        nb.add(self.tab_sk, text="Sự kiện & Điểm danh")
        nb.add(self.tab_hp, text="Khoản thu Hội phí")
        nb.add(self.tab_ban, text="Quản lý Ban")
        nb.add(self.tab_tk, text="Thống kê & Báo cáo")

        self.protocol("WM_DELETE_WINDOW", self.thoat)

    def tao_menu(self):
        menubar = tk.Menu(self)
        m_sys = tk.Menu(menubar, tearoff=0)
        m_sys.add_command(label="Đổi mật khẩu", command=self.doi_mat_khau)
        m_sys.add_command(label="Khôi phục dữ liệu JSON...", command=self.khoi_phuc_du_lieu)
        m_sys.add_command(label="Đăng xuất", command=self.dang_xuat)
        m_sys.add_separator()
        m_sys.add_command(label="Thoát", command=self.thoat)
        menubar.add_cascade(label="Hệ thống", menu=m_sys)
        self.config(menu=menubar)

    def lam_moi_tat_ca(self):
        self.tab_tv.tai_du_lieu()
        self.tab_sk.tai_su_kien()
        self.tab_hp.tai_du_lieu()

    def doi_mat_khau(self):
        cu = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu cũ:", show="*")
        if cu is None:
            return
        moi = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu mới:", show="*")
        if moi is None:
            return
        ok, msg = self.ql_tk.doi_mat_khau(self.tai_khoan.ten_dang_nhap, cu, moi)
        messagebox.showinfo("Kết quả", msg) if ok else messagebox.showerror("Lỗi", msg)

    def khoi_phuc_du_lieu(self):
        duong_dan_sao_luu = filedialog.askopenfilename(
            parent=self,
            title="Chọn file JSON sao lưu",
            initialdir=THU_MUC_BACKUP,
            filetypes=[("File JSON sao lưu", "bak_*.json")],
        )
        if not duong_dan_sao_luu:
            return

        ten_file = os.path.basename(duong_dan_sao_luu)
        if not ten_file.startswith("bak_"):
            messagebox.showerror("Lỗi", "File đã chọn không phải file sao lưu.")
            return
        ten_goc = ten_file[4:]
        cac_file_du_lieu = {
            os.path.basename(duong_dan): duong_dan
            for duong_dan in (
                FILE_TAI_KHOAN,
                FILE_THANH_VIEN,
                FILE_SU_KIEN,
                FILE_DANG_KY,
                FILE_HOI_PHI,
                FILE_TIN_TUC,
                FILE_BAN,
            )
        }
        duong_dan_dich = cac_file_du_lieu.get(ten_goc)
        if not duong_dan_dich:
            messagebox.showerror(
                "Lỗi",
                "Tên file sao lưu không khớp với dữ liệu JSON của ứng dụng.",
            )
            return

        if not messagebox.askyesno(
            "Xác nhận khôi phục",
            f"Khôi phục {ten_goc} từ bản sao lưu?\n"
            "Dữ liệu hiện tại sẽ được lưu thành một bản sao lưu khác.",
            parent=self,
        ):
            return

        ok, msg = LuuTruJSON.khoi_phuc_file(duong_dan_dich, duong_dan_sao_luu)
        if not ok:
            messagebox.showerror("Khôi phục thất bại", msg)
            return

        messagebox.showinfo("Khôi phục thành công", msg)
        if duong_dan_dich == FILE_TAI_KHOAN:
            self.destroy()
            self.on_logout()
            return
        self.lam_moi_tat_ca()

    def dang_xuat(self):
        if messagebox.askyesno("Đăng xuất", "Quay lại màn hình đăng nhập?"):
            self.destroy()
            self.on_logout()

    def thoat(self):
        if messagebox.askyesno("Thoát", "Bạn có chắc muốn thoát ứng dụng?"):
            self.destroy()


class GiaoDienSinhVien(tk.Tk):
    """Cửa sổ hoàn toàn riêng biệt dành cho Sinh viên (Chỉ xem danh sách Admin đã thêm)."""
    def __init__(self, tai_khoan, ql_tk, on_logout):
        super().__init__()
        self.tai_khoan = tai_khoan
        self.ql_tk = ql_tk
        self.on_logout = on_logout

        self.title(f"CỔNG THÔNG TIN SINH VIÊN CLB | {tai_khoan.ten_dang_nhap}")
        self.geometry("1000x620")

        from su_kien import QuanLySuKien, TabSuKienSinhVien
        from Bao_cao_Thong_ke import TabThongKeSinhVien, ThongKeHoatDong

        self.ql_tv = QuanLyThanhVien()
        self.ql_hp = QuanLyHoiPhi()
        self.ql_sk = QuanLySuKien()
        self.tk_hd = ThongKeHoatDong(self.ql_tv, self.ql_sk)

        menubar = tk.Menu(self)
        m_sys = tk.Menu(menubar, tearoff=0)
        m_sys.add_command(label="Đổi mật khẩu", command=self.doi_mat_khau)
        m_sys.add_command(label="Đăng xuất", command=self.dang_xuat)
        m_sys.add_separator()
        m_sys.add_command(label="Thoát", command=self.thoat)
        menubar.add_cascade(label="Tài khoản", menu=m_sys)
        self.config(menu=menubar)

        tk.Label(
            self,
            text=f"CỔNG THÔNG TIN SINH VIÊN (CHẾ ĐỘ CHỈ XEM) — Tài khoản: {tai_khoan.ten_dang_nhap}",
            bg="#1E8449",
            fg="white",
            font=("Arial", 11, "bold"),
            pady=8,
        ).pack(fill="x")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        nb.add(TabThanhVienSinhVien(nb, self.ql_tv), text="Danh sách Thành viên")
        nb.add(TabSuKienSinhVien(nb, self.ql_sk, self.ql_tv), text="Lịch Sự kiện & Tin tức")
        nb.add(TabHoiPhiSinhVien(nb, self.ql_hp), text="Tra cứu Hội phí")
        nb.add(TabThongKeSinhVien(nb, self.tk_hd), text="Bảng xếp hạng & Thống kê")

        self.protocol("WM_DELETE_WINDOW", self.thoat)

    def doi_mat_khau(self):
        cu = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu cũ:", show="*")
        if cu is None:
            return
        moi = simpledialog.askstring("Đổi mật khẩu", "Nhập mật khẩu mới:", show="*")
        if moi is None:
            return
        ok, msg = self.ql_tk.doi_mat_khau(self.tai_khoan.ten_dang_nhap, cu, moi)
        messagebox.showinfo("Kết quả", msg) if ok else messagebox.showerror("Lỗi", msg)

    def dang_xuat(self):
        if messagebox.askyesno("Đăng xuất", "Quay lại màn hình đăng nhập?"):
            self.destroy()
            self.on_logout()

    def thoat(self):
        if messagebox.askyesno("Thoát", "Bạn có chắc muốn thoát ứng dụng?"):
            self.destroy()
