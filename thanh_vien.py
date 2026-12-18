import re
import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, simpledialog, ttk

from ban_va_quyen import (
    DANH_SACH_BAN,
    FILE_BAN,
    FILE_DANG_KY,
    FILE_HOI_PHI,
    FILE_KHOAN_THU_HOI_PHI,
    FILE_GIAO_DICH_HOI_PHI,
    FILE_NHAT_KY,
    FILE_SU_KIEN,
    FILE_TAI_KHOAN,
    FILE_TIN_TUC,
    FILE_THONG_BAO,
    FILE_THANH_VIEN,
    LuuTruJSON,
    MAU_GIAO_DIEN,
    Nguoi,
    QuanLyBan,
    QuanLyHoiPhi,
    TabTaiKhoanAdmin,
    TaiKhoan,
    ap_dung_giao_dien,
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
        return LuuTruJSON.ghi_file(FILE_THANH_VIEN, [tv.to_dict() for tv in self.ds_tv])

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

    def email_da_ton_tai(self, email, bo_qua_ma=None):
        email = (email or "").strip().casefold()
        return any(
            tv.ma_dinh_danh != bo_qua_ma and tv.email.strip().casefold() == email
            for tv in self.ds_tv
        )

    def them(self, tv):
        ok, msg = self.kiem_tra_hop_le(tv.ma_dinh_danh, tv.ho_ten, tv.email, tv.sdt)
        if not ok:
            return False, msg
        if self.tim_theo_ma(tv.ma_dinh_danh):
            return False, "Trùng mã thành viên!"
        if self.email_da_ton_tai(tv.email):
            return False, "Email này đã được sử dụng bởi thành viên khác!"
        self.ds_tv.append(tv)
        if not self.luu_du_lieu():
            self.ds_tv.pop()
            return False, "Không thể lưu thành viên. Dữ liệu trong bộ nhớ đã được hoàn tác."
        ghi_nhat_ky("member_created", chi_tiet=tv.ma_dinh_danh)
        return True, "Thêm thành viên thành công!"

    def cap_nhat(self, ma, ten, email, sdt, ban, chuc_vu):
        tv = self.tim_theo_ma(ma)
        if not tv:
            return False, "Không tìm thấy mã thành viên cần sửa!"
        ok, msg = self.kiem_tra_hop_le(ma, ten, email, sdt)
        if not ok:
            return False, msg
        if self.email_da_ton_tai(email, bo_qua_ma=ma):
            return False, "Email này đã được sử dụng bởi thành viên khác!"
        du_lieu_cu = (tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu)
        tv.ho_ten, tv.email, tv.sdt = ten, email, sdt
        tv.ban, tv.chuc_vu = ban, chuc_vu
        if not self.luu_du_lieu():
            tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu = du_lieu_cu
            return False, "Không thể lưu cập nhật thành viên; thay đổi đã được hoàn tác."
        ghi_nhat_ky("member_updated", chi_tiet=ma)
        return True, "Cập nhật thành công!"

    def xoa(self, ma):
        if not self.tim_theo_ma(ma):
            return False, "Không tìm thấy thành viên cần xóa!"
        paths = (FILE_THANH_VIEN, FILE_DANG_KY, FILE_HOI_PHI, FILE_KHOAN_THU_HOI_PHI, FILE_GIAO_DICH_HOI_PHI, FILE_TAI_KHOAN)
        old_data = {path: LuuTruJSON.doc_file(path, []) for path in paths}
        new_data = {
            FILE_THANH_VIEN: [row for row in old_data[FILE_THANH_VIEN] if row.get("ma_dinh_danh") != ma],
            FILE_DANG_KY: [row for row in old_data[FILE_DANG_KY] if row.get("ma_tv") != ma],
            FILE_HOI_PHI: [row for row in old_data[FILE_HOI_PHI] if row.get("ma_tv") != ma],
            FILE_KHOAN_THU_HOI_PHI: [row for row in old_data[FILE_KHOAN_THU_HOI_PHI] if "*" in row.get("doi_tuong", ["*"]) or ma not in row.get("doi_tuong", [])],
            FILE_GIAO_DICH_HOI_PHI: [row for row in old_data[FILE_GIAO_DICH_HOI_PHI] if row.get("ma_tv") != ma],
            FILE_TAI_KHOAN: [row for row in old_data[FILE_TAI_KHOAN] if row.get("ma_tv") != ma],
        }
        da_ghi = []
        for path in paths:
            if new_data[path] == old_data[path]:
                continue
            if not LuuTruJSON.ghi_file(path, new_data[path]):
                for da_luu in reversed(da_ghi):
                    LuuTruJSON.ghi_file(da_luu, old_data[da_luu])
                self.ds_tv = [ThanhVien.from_dict(row) for row in old_data[FILE_THANH_VIEN]]
                return False, "Không thể xóa đồng bộ dữ liệu; các thay đổi đã được hoàn tác nếu có thể."
            da_ghi.append(path)
        self.ds_tv = [tv for tv in self.ds_tv if tv.ma_dinh_danh != ma]
        ghi_nhat_ky("member_deleted", chi_tiet=ma)
        return True, "Đã xóa hồ sơ, tài khoản liên kết, đăng ký và phiếu hội phí của thành viên."


class MemberCard(tk.Frame):
    """Custom Widget hiển thị thẻ thành viên CLB."""
    def __init__(self, master, **kwargs):
        super().__init__(master, bg="white", bd=0, highlightthickness=1, highlightbackground=MAU_GIAO_DIEN["vien"], padx=12, pady=10, **kwargs)
        tk.Label(self, text="THẺ THÀNH VIÊN", bg=MAU_GIAO_DIEN["navy"], fg="white", font=("Segoe UI", 9, "bold"), pady=7).pack(fill="x")
        self.lbl_ten = tk.Label(self, text="Chọn thành viên...", bg="white", fg=MAU_GIAO_DIEN["navy"], font=("Segoe UI", 11, "bold"), pady=8)
        self.lbl_ten.pack(anchor="w")
        self.lbl_info = tk.Label(self, text="Mã: ---\nBan: ---\nChức vụ: ---\nĐiểm HĐ: 0", bg="white", fg=MAU_GIAO_DIEN["phu"], justify="left", font=("Segoe UI", 9))
        self.lbl_info.pack(anchor="w")

    def cap_nhat(self, tv):
        if not tv:
            self.lbl_ten.config(text="Chọn thành viên...")
            self.lbl_info.config(text="Mã: ---\nBan: ---\nChức vụ: ---\nĐiểm HĐ: 0")
            return
        self.lbl_ten.config(text=tv.ho_ten)
        self.lbl_info.config(text=f"Mã: {tv.ma_dinh_danh}\nBan: {tv.ban}\nChức vụ: {tv.chuc_vu}\nĐiểm HĐ: {tv.diem_hoat_dong}")


class TabThanhVienAdmin(ttk.Frame):
    def __init__(self, master, ql_tv, callback_refresh_accounts=None):
        super().__init__(master, padding=10)
        self.ql_tv = ql_tv
        self.callback_refresh_accounts = callback_refresh_accounts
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
        if messagebox.askyesno(
            "Xác nhận xóa",
            f"Xóa thành viên {ma}, tài khoản đăng nhập liên kết, đăng ký sự kiện và phiếu hội phí?",
            parent=self,
        ):
            ok, msg = self.ql_tv.xoa(ma)
            if ok:
                self.tai_du_lieu()
                self.xoa_form()
                if self.callback_refresh_accounts:
                    self.callback_refresh_accounts()
                messagebox.showinfo("Xóa thành viên", msg, parent=self)
            else:
                messagebox.showerror("Không thể xóa", msg, parent=self)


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

        cols = ("ma", "ten", "ban", "cv", "diem")
        self.tree = ttk.Treeview(frm_body, columns=cols, show="headings", height=16)
        headers = ["Mã TV", "Họ tên", "Ban phụ trách", "Chức vụ", "Điểm HĐ"]
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=135, anchor="center")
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
                self.tree.insert("", "end", values=(tv.ma_dinh_danh, tv.ho_ten, tv.ban, tv.chuc_vu, tv.diem_hoat_dong))

    def chon_dong(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        ma = self.tree.item(sel[0])["values"][0]
        self.card.cap_nhat(self.ql_tv.tim_theo_ma(ma))


class TrangChuAdmin(ttk.Frame):
    """Tổng quan quản trị với chỉ số, thao tác thành viên, biểu đồ và nhật ký."""
    def __init__(self, master, ql_tv, ql_sk, ql_hp, on_action):
        super().__init__(master, padding=16)
        self.ql_tv, self.ql_sk, self.ql_hp = ql_tv, ql_sk, ql_hp
        self.on_action = on_action

        top = tk.Frame(self, bg=MAU_GIAO_DIEN["nen"])
        top.pack(fill="x", pady=(0, 12))
        self.metrics = []
        for idx, (label, tint, icon) in enumerate((
            ("Tổng thành viên", "#E8F1FF", "♧"),
            ("Sự kiện sắp tới", "#E8F8EE", "▦"),
            ("Lượt đăng ký", "#FFF5DF", "✓"),
            ("Thành viên tích cực", "#F2EAFE", "♜"),
        )):
            top.columnconfigure(idx, weight=1, uniform="admin_metric")
            card = tk.Frame(top, bg=tint, padx=14, pady=10, highlightthickness=1, highlightbackground="#E2E8F0")
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            tk.Label(card, text=icon, bg=tint, fg="#3478E5", font=("Segoe UI Symbol", 20, "bold")).pack(side="left", padx=(0, 12))
            text_box = tk.Frame(card, bg=tint)
            text_box.pack(side="left")
            tk.Label(text_box, text=label, bg=tint, fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w")
            value = tk.Label(text_box, text="0", bg=tint, fg=MAU_GIAO_DIEN["navy"], font=("Segoe UI", 18, "bold"))
            value.pack(anchor="w", pady=(1, 0))
            self.metrics.append(value)

        middle = ttk.Frame(self)
        middle.pack(fill="both", expand=True, pady=(0, 12))
        middle.columnconfigure(0, weight=7, uniform="admin_middle")
        middle.columnconfigure(1, weight=3, uniform="admin_middle")
        members = ttk.LabelFrame(middle, text="  Quản lý thành viên  ", padding=10)
        members.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.tree = ttk.Treeview(members, columns=("ma", "ten", "ban", "cv", "diem", "tt"), show="headings", height=5)
        for col, title, width in (("ma", "Mã TV", 85), ("ten", "Họ và tên", 175), ("ban", "Ban phụ trách", 150), ("cv", "Chức vụ", 115), ("diem", "Điểm hoạt động", 105), ("tt", "Trạng thái", 100)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="center" if col != "ten" else "w")
        self.tree.pack(fill="both", expand=True)

        actions = ttk.LabelFrame(middle, text="  Thao tác nhanh  ", padding=10)
        actions.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        for title, action, style in (
            ("＋  Thêm thành viên", "add_member", "Primary.TButton"),
            ("✎  Cập nhật", "edit_member", "TButton"),
            ("⌫  Xóa", "delete_member", "Danger.TButton"),
            ("⌕  Xem chi tiết", "members", "TButton"),
            ("⇧  Nhập từ CSV", "data", "TButton"),
            ("⇩  Xuất ra CSV", "export_csv", "TButton"),
        ):
            ttk.Button(actions, text=title, style=style, command=lambda value=action: self.on_action(value)).pack(fill="x", pady=3)

        bottom = ttk.Frame(self)
        bottom.pack(fill="both", expand=True)
        bottom.columnconfigure(0, weight=6, uniform="admin_bottom")
        bottom.columnconfigure(1, weight=4, uniform="admin_bottom")
        chart_box = ttk.LabelFrame(bottom, text="  Thống kê điểm hoạt động  ", padding=10)
        chart_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.chart = tk.Canvas(chart_box, bg="white", height=185, highlightthickness=0)
        self.chart.pack(fill="both", expand=True)
        self.chart.bind("<Configure>", lambda _event: self.ve_bieu_do())
        recent = ttk.LabelFrame(bottom, text="  Hoạt động gần đây  ", padding=10)
        recent.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.recent_box = tk.Frame(recent, bg="white")
        self.recent_box.pack(fill="both", expand=True)
        self.tai_du_lieu()

    def ma_thanh_vien_chon(self):
        sel = self.tree.selection()
        return str(self.tree.item(sel[0])["values"][0]) if sel else None

    def tai_du_lieu(self):
        today = datetime.now().date()
        upcoming = 0
        for sk in self.ql_sk.ds_sk:
            try:
                upcoming += datetime.strptime(sk.ngay_to_chuc, "%d/%m/%Y").date() >= today
            except ValueError:
                continue
        active = sum(tv.diem_hoat_dong > 0 for tv in self.ql_tv.ds_tv)
        for label, value in zip(self.metrics, (len(self.ql_tv.ds_tv), upcoming, len(self.ql_sk.ds_dk), active)):
            label.config(text=str(value))
        for item in self.tree.get_children():
            self.tree.delete(item)
        for tv in sorted(self.ql_tv.ds_tv, key=lambda member: member.diem_hoat_dong, reverse=True)[:5]:
            self.tree.insert("", "end", values=(tv.ma_dinh_danh, tv.ho_ten, tv.ban, tv.chuc_vu, tv.diem_hoat_dong, "Đang hoạt động" if tv.diem_hoat_dong > 0 else "Tạm ngưng"))

        for widget in self.recent_box.winfo_children():
            widget.destroy()
        rows = []
        try:
            with open(FILE_NHAT_KY, "r", encoding="utf-8") as log:
                rows = log.readlines()[-4:]
        except OSError:
            pass
        names = {
            "member_created": "Thêm thành viên",
            "member_updated": "Cập nhật thành viên",
            "member_deleted": "Xóa thành viên",
            "event_created": "Tạo sự kiện",
            "event_updated": "Cập nhật sự kiện",
            "event_attendance": "Điểm danh sự kiện",
            "account_registered": "Tạo tài khoản",
            "account_role_changed": "Cập nhật phân quyền",
        }
        parsed = []
        for line in reversed(rows):
            detail = line.strip().split(" | ", 1)
            if len(detail) < 2:
                continue
            timestamp, info = detail
            fields = dict(re.findall(r"(action|user|detail)=([^ ]*)", info))
            action = names.get(fields.get("action"), fields.get("action", "Hoạt động"))
            parsed.append((action, fields.get("detail", ""), timestamp[-8:-3]))
        if not parsed:
            parsed = [("Chưa có hoạt động mới", "Dữ liệu quản lý sẽ hiện ở đây", "")]
        for action, detail, time_text in parsed:
            row = tk.Frame(self.recent_box, bg="white")
            row.pack(fill="x", pady=5)
            tk.Label(row, text="●", bg="white", fg="#25A56A", font=("Segoe UI", 10, "bold")).pack(side="left", padx=(2, 8))
            tk.Label(row, text=f"{action}: {detail}", bg="white", fg=MAU_GIAO_DIEN["chu"], anchor="w", font=("Segoe UI", 9), wraplength=360).pack(side="left", fill="x", expand=True)
            tk.Label(row, text=time_text, bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8)).pack(side="right", padx=4)
        self.ve_bieu_do()

    def ve_bieu_do(self):
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        width, height = max(canvas.winfo_width(), 300), max(canvas.winfo_height(), 150)
        left, right, top, bottom = 34, width - 14, 14, height - 52
        canvas.create_line(left, bottom, right, bottom, fill="#D8E1ED")
        members = sorted(self.ql_tv.ds_tv, key=lambda tv: tv.diem_hoat_dong, reverse=True)[:6]
        if not members:
            canvas.create_text(width / 2, height / 2, text="Chưa có dữ liệu thành viên", fill=MAU_GIAO_DIEN["phu"])
            return
        max_score = max(max(tv.diem_hoat_dong, 1) for tv in members)
        slot = (right - left) / len(members)
        for idx, tv in enumerate(members):
            x0 = left + idx * slot + slot * .2
            x1 = left + (idx + 1) * slot - slot * .2
            y1 = bottom - 18
            max_bar_height = max(20, y1 - top - 12)
            y0 = y1 - max_bar_height * tv.diem_hoat_dong / max_score
            canvas.create_rectangle(x0, y0, x1, y1, fill="#65A9ED" if idx < len(members) - 1 else "#3478E5", outline="")
            canvas.create_text((x0 + x1) / 2, y0 - 8, text=str(tv.diem_hoat_dong), fill=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 8, "bold"))
            canvas.create_text((x0 + x1) / 2, bottom + 4, text=tv.ho_ten, width=max(42, slot - 4),
                               anchor="n", justify="center", fill=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 7))


def mo_form_doi_mat_khau(parent, ql_tk, ten_dang_nhap):
    """Mở form đổi mật khẩu có ô mật khẩu cũ, mới và xác nhận."""
    dialog = tk.Toplevel(parent)
    dialog.title("Đổi mật khẩu")
    dialog.transient(parent)
    dialog.grab_set()
    dialog.resizable(False, False)
    dialog.configure(bg=MAU_GIAO_DIEN["nen"])
    dialog.geometry("520x430")
    dialog.minsize(520, 430)

    header = tk.Frame(dialog, bg=MAU_GIAO_DIEN["navy"], padx=22, pady=14)
    header.pack(fill="x")
    tk.Label(header, text="ĐỔI MẬT KHẨU", bg=MAU_GIAO_DIEN["navy"], fg="white",
             font=("Segoe UI", 14, "bold")).pack(anchor="w")
    tk.Label(header, text=f"Tài khoản: {ten_dang_nhap}", bg=MAU_GIAO_DIEN["navy"],
             fg="#C5D6EA", font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))

    form = ttk.LabelFrame(dialog, text="Thông tin mật khẩu", padding=(18, 14))
    form.pack(fill="x", padx=18, pady=16)
    entries = {}
    for row, (key, label) in enumerate((
        ("old", "Mật khẩu cũ"),
        ("new", "Mật khẩu mới"),
        ("confirm", "Nhập lại mật khẩu mới"),
    )):
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=7)
        entry = ttk.Entry(form, show="*", width=34)
        entry.grid(row=row, column=1, sticky="ew", pady=7)
        entries[key] = entry
    form.columnconfigure(1, weight=1)

    actions = ttk.Frame(dialog, padding=(18, 0, 18, 14))
    actions.pack(fill="x")

    def save():
        old = entries["old"].get()
        new = entries["new"].get()
        confirm = entries["confirm"].get()
        if not old or not new or not confirm:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đủ ba ô mật khẩu.", parent=dialog)
            return
        if len(new) < 6:
            messagebox.showwarning("Mật khẩu chưa hợp lệ", "Mật khẩu mới phải có ít nhất 6 ký tự.", parent=dialog)
            return
        if new != confirm:
            messagebox.showwarning("Mật khẩu không khớp", "Hai ô mật khẩu mới không giống nhau.", parent=dialog)
            entries["confirm"].focus_set()
            return
        ok, msg = ql_tk.doi_mat_khau(ten_dang_nhap, old, new)
        if not ok:
            messagebox.showerror("Không đổi được mật khẩu", msg, parent=dialog)
            return
        dialog.destroy()
        messagebox.showinfo("Đổi mật khẩu", msg, parent=parent)

    ttk.Button(actions, text="Hủy", command=dialog.destroy).pack(side="right", padx=(8, 0))
    ttk.Button(actions, text="Đổi mật khẩu", style="Primary.TButton", command=save).pack(side="right")
    entries["old"].focus_set()
    dialog.bind("<Return>", lambda _event: save())


class GiaoDienAdmin(tk.Tk):
    """Cửa sổ chính dành riêng cho Quản trị viên (Toàn quyền chỉnh sửa)."""
    def __init__(self, tai_khoan, ql_tk, on_logout):
        super().__init__()
        self.tai_khoan = tai_khoan
        self.ql_tk = ql_tk
        self.on_logout = on_logout

        self.title(f"QUẢN TRỊ CLB SINH VIÊN (ADMIN) | {tai_khoan.ten_dang_nhap}")
        self.geometry("1280x720")
        self.minsize(1000, 620)
        ap_dung_giao_dien(self)

        from su_kien import QuanLySuKien, TabSuKienAdmin
        from Bao_cao_Thong_ke import TabThongKeAdmin, ThongKeHoatDong
        from thanh_toan_hoi_phi import TabHoiPhiAdmin

        ql_ban = QuanLyBan()
        self.ql_tv = QuanLyThanhVien()
        self.ql_hp = QuanLyHoiPhi()
        self.ql_sk = QuanLySuKien()
        self.tk_hd = ThongKeHoatDong(self.ql_tv, self.ql_sk)
        shell = tk.Frame(self, bg=MAU_GIAO_DIEN["nen"])
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg="#173D70", width=238)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg="#173D70", padx=20, pady=22)
        brand.pack(fill="x")
        tk.Label(brand, text="⚙", bg="#173D70", fg="white", font=("Segoe UI Symbol", 27, "bold")).pack(side="left", padx=(0, 10))
        tk.Label(brand, text="Câu lạc bộ\nSinh viên", bg="#173D70", fg="white", justify="left", font=("Segoe UI", 13, "bold")).pack(side="left")

        self.nav_buttons = {}
        nav = tk.Frame(sidebar, bg="#173D70", padx=10, pady=8)
        nav.pack(fill="x")
        nav_items = (
            ("Trang chủ", "⌂"),
            ("Quản lý thành viên", "♧"),
            ("Quản lý sự kiện", "▦"),
            ("Quản lý ban", "♟"),
            ("Quản lý hội phí", "▤"),
            ("Thống kê - Báo cáo", "▥"),
            ("Dữ liệu (Nhập/Xuất)", "▱"),
            ("Cài đặt hệ thống", "⚙"),
        )
        for title, icon in nav_items:
            button = tk.Button(nav, text=f"{icon}   {title}", anchor="w", command=lambda item=title: self.mo_trang(item), bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=14, pady=10, cursor="hand2", font=("Segoe UI", 9, "bold"))
            button.pack(fill="x", pady=2)
            self.nav_buttons[title] = button
        tk.Frame(sidebar, bg="#6C8DB4", height=1).pack(side="bottom", fill="x", padx=18, pady=(0, 8))
        tk.Button(sidebar, text="⚿   Đổi mật khẩu", anchor="w", command=self.doi_mat_khau, bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=24, pady=10, cursor="hand2", font=("Segoe UI", 9)).pack(side="bottom", fill="x")
        tk.Button(sidebar, text="⇥   Đăng xuất", anchor="w", command=self.dang_xuat, bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=24, pady=10, cursor="hand2", font=("Segoe UI", 9)).pack(side="bottom", fill="x", pady=(0, 4))

        main_area = tk.Frame(shell, bg=MAU_GIAO_DIEN["nen"])
        main_area.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main_area, bg="#DCEAFF", padx=24, pady=15)
        header.pack(fill="x")
        intro = tk.Frame(header, bg="#DCEAFF")
        intro.pack(side="left", fill="x", expand=True)
        tk.Label(intro, text="Trang quản trị (Admin)", bg="#DCEAFF", fg=MAU_GIAO_DIEN["navy"], font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(intro, text="Quản lý toàn bộ hoạt động của Câu lạc bộ sinh viên", bg="#DCEAFF", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))
        tk.Label(header, text=f"◉   {tai_khoan.ten_dang_nhap}  ▾", bg="#DCEAFF", fg=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 9, "bold")).pack(side="right", padx=10)

        self.content = tk.Frame(main_area, bg=MAU_GIAO_DIEN["nen"])
        self.content.pack(fill="both", expand=True)
        # Mục quản lý đã có trên thanh điều hướng trái; ẩn dải tab ngang để tránh lặp menu.
        style = ttk.Style(self)
        style.layout("AdminHidden.TNotebook.Tab", [])
        self.management = ttk.Notebook(self.content, style="AdminHidden.TNotebook")
        self.tab_tv = TabThanhVienAdmin(self.management, self.ql_tv, self.lam_moi_tai_khoan)
        self.tab_sk = TabSuKienAdmin(self.management, self.ql_sk, self.ql_tv, self.tab_tv.tai_du_lieu)
        self.tab_ban = TabBanAdmin(self.management, ql_ban, self.tab_tv.tai_lai_danh_sach_ban)
        self.tab_hp = TabHoiPhiAdmin(self.management, self.ql_tv, self.ql_sk)
        self.tab_tk = TabThongKeAdmin(self.management, self.tk_hd, self.lam_moi_tat_ca)

        self.settings_page = ttk.Frame(self.management)
        settings_actions = ttk.Frame(self.settings_page, padding=10)
        settings_actions.pack(fill="x")
        ttk.Button(settings_actions, text="Khôi phục dữ liệu JSON...", command=self.khoi_phuc_du_lieu).pack(side="left")
        self.tab_tai_khoan = TabTaiKhoanAdmin(self.settings_page, self.ql_tk, tai_khoan.ten_dang_nhap)
        self.tab_tai_khoan.pack(fill="both", expand=True)
        self.management.add(self.tab_tv, text="Thành viên")
        self.management.add(self.tab_sk, text="Sự kiện & Điểm danh")
        self.management.add(self.tab_ban, text="Ban phụ trách")
        self.management.add(self.tab_hp, text="Hội phí")
        self.management.add(self.tab_tk, text="Thống kê & Dữ liệu")
        self.management.add(self.settings_page, text="Tài khoản & Cài đặt")
        self.home = TrangChuAdmin(self.content, self.ql_tv, self.ql_sk, self.ql_hp, self.hanh_dong_nhanh)
        self.pages = {
            "Trang chủ": self.home,
            "Quản lý thành viên": self.management,
            "Quản lý sự kiện": self.management,
            "Quản lý ban": self.management,
            "Quản lý hội phí": self.management,
            "Thống kê - Báo cáo": self.management,
            "Dữ liệu (Nhập/Xuất)": self.management,
            "Cài đặt hệ thống": self.management,
        }
        self.management_tabs = {
            "Quản lý thành viên": self.tab_tv,
            "Quản lý sự kiện": self.tab_sk,
            "Quản lý ban": self.tab_ban,
            "Quản lý hội phí": self.tab_hp,
            "Thống kê - Báo cáo": self.tab_tk,
            "Dữ liệu (Nhập/Xuất)": self.tab_tk,
            "Cài đặt hệ thống": self.settings_page,
        }
        self.mo_trang("Trang chủ")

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
        if hasattr(self, "home"):
            self.home.tai_du_lieu()

    def lam_moi_tai_khoan(self):
        rows = LuuTruJSON.doc_file(FILE_TAI_KHOAN, [])
        self.ql_tk.ds_tk = [TaiKhoan.from_dict(row) for row in rows]
        self.tab_tai_khoan.tai_du_lieu()

    def mo_trang(self, ten_trang):
        for page in {id(item): item for item in self.pages.values()}.values():
            page.pack_forget()
        page = self.pages[ten_trang]
        page.pack(fill="both", expand=True)
        if page is self.management:
            self.management.select(self.management_tabs[ten_trang])
        for ten, button in self.nav_buttons.items():
            active = ten == ten_trang
            button.configure(bg="#2F80ED" if active else "#173D70", fg="white" if active else "#E7F0FC")
        if ten_trang == "Trang chủ":
            self.home.tai_du_lieu()
        elif ten_trang == "Quản lý thành viên":
            self.tab_tv.tai_du_lieu()
        elif ten_trang == "Quản lý sự kiện":
            self.tab_sk.tai_su_kien()
        elif ten_trang == "Quản lý hội phí":
            self.tab_hp.tai_du_lieu()
        elif ten_trang in ("Thống kê - Báo cáo", "Dữ liệu (Nhập/Xuất)"):
            self.tab_tk.ve_tv()
        elif ten_trang == "Cài đặt hệ thống":
            self.tab_tai_khoan.tai_du_lieu()

    def hanh_dong_nhanh(self, action):
        if action == "add_member":
            self.mo_trang("Quản lý thành viên")
            self.tab_tv.xoa_form()
            self.after_idle(self.tab_tv.ent_ma.focus_set)
            return
        if action == "members":
            self.mo_trang("Quản lý thành viên")
            return
        if action == "data":
            self.mo_trang("Dữ liệu (Nhập/Xuất)")
            return
        if action == "export_csv":
            self.tab_tk.xuat_csv()
            return
        ma_tv = self.home.ma_thanh_vien_chon()
        if not ma_tv:
            messagebox.showwarning("Chọn thành viên", "Hãy chọn thành viên trong bảng trước.", parent=self)
            return
        if action == "edit_member":
            self.mo_trang("Quản lý thành viên")
            for item in self.tab_tv.tree.get_children():
                if self.tab_tv.tree.item(item)["values"][0] == ma_tv:
                    self.tab_tv.tree.selection_set(item)
                    self.tab_tv.tree.focus(item)
                    self.tab_tv.chon_dong(None)
                    break
            return
        if action == "delete_member" and messagebox.askyesno(
            "Xác nhận xóa",
            f"Xóa thành viên {ma_tv}, tài khoản liên kết, đăng ký sự kiện và phiếu hội phí?",
            parent=self,
        ):
            ok, msg = self.ql_tv.xoa(ma_tv)
            if ok:
                self.lam_moi_tat_ca()
                self.lam_moi_tai_khoan()
                messagebox.showinfo("Xóa thành viên", msg, parent=self)
            else:
                messagebox.showerror("Không thể xóa", msg, parent=self)

    def doi_mat_khau(self):
        mo_form_doi_mat_khau(self, self.ql_tk, self.tai_khoan.ten_dang_nhap)

    def khoi_phuc_du_lieu(self):
        duong_dan_sao_luu = filedialog.askopenfilename(
            parent=self,
            title="Chọn file JSON sao lưu",
            initialdir=THU_MUC_BACKUP,
            filetypes=[("File JSON sao lưu", "bak_*.json")],
        )
        if not duong_dan_sao_luu:
            return

        cac_file_du_lieu = {
            os.path.basename(duong_dan): duong_dan
            for duong_dan in (
                FILE_TAI_KHOAN,
                FILE_THANH_VIEN,
                FILE_THONG_BAO,
                FILE_SU_KIEN,
                FILE_DANG_KY,
                FILE_HOI_PHI,
                FILE_KHOAN_THU_HOI_PHI,
                FILE_GIAO_DICH_HOI_PHI,
                FILE_TIN_TUC,
                FILE_BAN,
            )
        }
        ten_file = os.path.basename(duong_dan_sao_luu)
        duong_dan_dich = None
        ten_goc = None
        for ten_du_lieu, duong_dan in cac_file_du_lieu.items():
            stem, ext = os.path.splitext(ten_du_lieu)
            mau_ban_moi = rf"bak_{re.escape(stem)}_\d{{8}}_\d{{6}}_\d+{re.escape(ext)}"
            mau_ban_cu = rf"bak_{re.escape(ten_du_lieu)}_\d{{8}}_\d{{6}}_\d+"
            if re.fullmatch(mau_ban_moi, ten_file) or re.fullmatch(mau_ban_cu, ten_file) or ten_file == f"bak_{ten_du_lieu}":
                duong_dan_dich = duong_dan
                ten_goc = ten_du_lieu
                break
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


class TabHoSoSinhVien(ttk.Frame):
    """Hồ sơ cá nhân chỉ đọc, cho phép cập nhật các thông tin liên hệ."""
    def __init__(self, master, ql_tv, ma_tv, callback_cap_nhat):
        super().__init__(master, padding=22)
        self.ql_tv = ql_tv
        self.ma_tv = ma_tv
        self.callback_cap_nhat = callback_cap_nhat

        card = ttk.LabelFrame(self, text="HỒ SƠ THÀNH VIÊN", padding=(24, 18))
        card.pack(fill="x", anchor="n")
        self.labels = {}
        for row, (key, caption) in enumerate((
            ("ma", "Mã thành viên"),
            ("ten", "Họ và tên"),
            ("email", "Email"),
            ("sdt", "Số điện thoại"),
            ("ban", "Ban phụ trách"),
            ("chuc_vu", "Chức vụ"),
            ("diem", "Điểm hoạt động"),
        )):
            ttk.Label(card, text=caption, style="Muted.TLabel").grid(row=row, column=0, sticky="w", padx=(4, 30), pady=8)
            value = ttk.Label(card, text="—", style="Card.TLabel", font=("Segoe UI", 10, "bold"))
            value.grid(row=row, column=1, sticky="w", pady=8)
            self.labels[key] = value
        card.columnconfigure(1, weight=1)

        ttk.Button(self, text="Cập nhật thông tin liên hệ", style="Primary.TButton", command=self.cap_nhat).pack(anchor="w", pady=(14, 0))
        self.tai_du_lieu()

    def tai_du_lieu(self):
        tv = self.ql_tv.tim_theo_ma(self.ma_tv) if self.ma_tv else None
        values = {
            "ma": tv.ma_dinh_danh,
            "ten": tv.ho_ten,
            "email": tv.email,
            "sdt": tv.sdt,
            "ban": tv.ban,
            "chuc_vu": tv.chuc_vu,
            "diem": str(tv.diem_hoat_dong),
        } if tv else {key: "Chưa liên kết hồ sơ" for key in self.labels}
        for key, value in values.items():
            self.labels[key].config(text=value)

    def cap_nhat(self):
        if not self.ma_tv:
            messagebox.showinfo("Hồ sơ", "Tài khoản chưa được liên kết với hồ sơ thành viên. Vui lòng liên hệ Admin.", parent=self)
            return
        self.callback_cap_nhat()
        self.tai_du_lieu()


class TabLichSuThamGiaSinhVien(ttk.Frame):
    def __init__(self, master, ql_sk, ma_tv):
        super().__init__(master, padding=20)
        self.ql_sk = ql_sk
        self.ma_tv = ma_tv
        ttk.Label(self, text="LỊCH SỬ THAM GIA", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 12))
        self.tree = ttk.Treeview(self, columns=("ma", "ten", "ngay", "dd", "diem"), show="headings")
        for col, title, width in (("ma", "Mã sự kiện", 100), ("ten", "Sự kiện", 280), ("ngay", "Ngày tổ chức", 150), ("dd", "Địa điểm", 220), ("diem", "Điểm", 90)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor="center" if col != "ten" else "w")
        self.tree.pack(fill="both", expand=True)
        self.tai_du_lieu()

    def tai_du_lieu(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for dk in self.ql_sk.ds_dk:
            if dk.ma_tv != self.ma_tv or not dk.da_diem_danh:
                continue
            sk = self.ql_sk.tim_sk(dk.ma_sk)
            if sk:
                self.tree.insert("", "end", values=(sk.ma_sk, sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, f"+{sk.diem_cong}"))


class TrangChuSinhVien(ttk.Frame):
    """Dashboard tổng quan sinh viên với sự kiện, điểm hoạt động và hội phí cá nhân."""
    def __init__(self, master, ql_tv, ql_sk, ql_hp, ma_tv, payment_service=None):
        super().__init__(master, padding=18)
        self.ql_tv, self.ql_sk, self.ql_hp, self.ma_tv = ql_tv, ql_sk, ql_hp, ma_tv
        self.payment_service = payment_service

        self.cards = tk.Frame(self, bg=MAU_GIAO_DIEN["nen"])
        self.cards.pack(fill="x", pady=(0, 14))
        self.metric_values = []
        for idx, (title, color, icon) in enumerate((
            ("Số sự kiện", "#E8F1FF", "◉"),
            ("Đã tham gia", "#E8F8EE", "✓"),
            ("Điểm hoạt động", "#FFF5DF", "☆"),
            ("Xếp hạng", "#F2EAFE", "♜"),
        )):
            self.cards.columnconfigure(idx, weight=1, uniform="metric")
            card = tk.Frame(self.cards, bg=color, padx=14, pady=12, highlightthickness=1, highlightbackground="#E2E8F0")
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            tk.Label(card, text=icon, bg=color, fg=MAU_GIAO_DIEN["xanh"], font=("Segoe UI", 17, "bold")).pack(side="left", padx=(0, 12))
            text_box = tk.Frame(card, bg=color)
            text_box.pack(side="left", anchor="w")
            tk.Label(text_box, text=title, bg=color, fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w")
            value = tk.Label(text_box, text="0", bg=color, fg=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 17, "bold"))
            value.pack(anchor="w", pady=(2, 0))
            self.metric_values.append(value)

        self.middle = ttk.Frame(self)
        self.middle.pack(fill="both", expand=True, pady=(0, 14))
        self.middle.columnconfigure(0, weight=6, uniform="middle")
        self.middle.columnconfigure(1, weight=4, uniform="middle")
        events_card = ttk.LabelFrame(self.middle, text="  Sự kiện sắp diễn ra  ", padding=12)
        events_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        columns = ("ten", "ngay", "dd", "tt")
        self.tree_events = ttk.Treeview(events_card, columns=columns, show="headings", height=5)
        for col, title, width in (("ten", "Tên sự kiện", 250), ("ngay", "Thời gian", 120), ("dd", "Địa điểm", 150), ("tt", "Trạng thái", 120)):
            self.tree_events.heading(col, text=title)
            self.tree_events.column(col, width=width, anchor="w" if col in ("ten", "dd") else "center")
        self.tree_events.pack(fill="both", expand=True)

        notices_card = ttk.LabelFrame(self.middle, text="  Thông báo  ", padding=12)
        notices_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.notice_box = tk.Frame(notices_card, bg="white")
        self.notice_box.pack(fill="both", expand=True)

        self.bottom = ttk.Frame(self)
        self.bottom.pack(fill="both", expand=True)
        self.bottom.columnconfigure(0, weight=6, uniform="bottom")
        self.bottom.columnconfigure(1, weight=4, uniform="bottom")
        chart_card = ttk.LabelFrame(self.bottom, text="  Điểm hoạt động gần đây  ", padding=12)
        chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.chart = tk.Canvas(chart_card, bg="white", height=170, highlightthickness=0)
        self.chart.pack(fill="both", expand=True)
        self.chart.bind("<Configure>", lambda _event: self.ve_bieu_do())
        dues_card = ttk.LabelFrame(self.bottom, text="  Tình trạng hội phí  ", padding=16)
        dues_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        self.dues_label = ttk.Label(dues_card, text="", style="Card.TLabel", font=("Segoe UI", 11, "bold"), wraplength=330, justify="left")
        self.dues_label.pack(anchor="w", pady=(10, 0))
        self.tai_du_lieu()

    def tai_du_lieu(self):
        if self.payment_service:
            self.payment_service.tai_lai_du_lieu()
        tv = self.ql_tv.tim_theo_ma(self.ma_tv) if self.ma_tv else None
        ds_diem = sorted(self.ql_tv.ds_tv, key=lambda item: item.diem_hoat_dong, reverse=True)
        rank = next((i for i, item in enumerate(ds_diem, 1) if self.ma_tv and item.ma_dinh_danh == self.ma_tv), None)
        registrations = [dk for dk in self.ql_sk.ds_dk if dk.ma_tv == self.ma_tv]
        attended = [dk for dk in registrations if dk.da_diem_danh]
        self.metric_values[0].config(text=str(len(self.ql_sk.ds_sk)))
        self.metric_values[1].config(text=str(len(attended)))
        self.metric_values[2].config(text=str(tv.diem_hoat_dong if tv else 0))
        self.metric_values[3].config(text=f"#{rank}" if rank else "—")

        for item in self.tree_events.get_children():
            self.tree_events.delete(item)
        upcoming = []
        for sk in self.ql_sk.ds_sk:
            try:
                ngay = datetime.strptime(sk.ngay_to_chuc, "%d/%m/%Y").date()
            except ValueError:
                continue
            if ngay >= datetime.now().date():
                upcoming.append((ngay, sk))
        registered_ids = {dk.ma_sk for dk in registrations}
        for _, sk in sorted(upcoming, key=lambda item: item[0])[:6]:
            status = "Đang đăng ký" if sk.ma_sk in registered_ids else "Sắp diễn ra"
            self.tree_events.insert("", "end", values=(sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, status))

        for widget in self.notice_box.winfo_children():
            widget.destroy()
        notices = []
        app_notices = LuuTruJSON.doc_file(FILE_THONG_BAO, [])
        for item in reversed(app_notices[-3:]):
            title = item.get("ten_sk") or "Thông báo CLB"
            notices.append((title, item.get("noi_dung", "")))
        if upcoming:
            notices.append(("Mở đăng ký", f"{len(upcoming)} sự kiện đang hoặc sắp diễn ra."))
        fee_summary = self.payment_service.tong_quan(self.ma_tv) if self.payment_service and self.ma_tv else None
        if fee_summary and fee_summary["so_khoan_chua_dong"]:
            note = f"Bạn còn {fee_summary['so_khoan_chua_dong']} khoản hội phí chưa hoàn tất."
            if fee_summary["so_cho_xac_nhan"]:
                note += f" {fee_summary['so_cho_xac_nhan']} khoản đang chờ Admin xác nhận."
            notices.append(("Nhắc nhở hội phí", note))
        if not notices:
            notices.append(("Cập nhật hoạt động", "Bạn đã xem các thông tin mới nhất của câu lạc bộ."))
        for title, body in notices[:4]:
            tk.Label(self.notice_box, text="●", bg="white", fg="#3478E5", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 0))
            tk.Label(self.notice_box, text=title, bg="white", fg=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=18)
            tk.Label(self.notice_box, text=body, bg="white", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9), wraplength=300, justify="left").pack(anchor="w", padx=18, pady=(0, 8))

        if not self.ma_tv:
            self.dues_label.config(text="Tài khoản chưa liên kết hồ sơ thành viên.")
        elif not fee_summary or not fee_summary["tong_phai_dong"]:
            self.dues_label.config(text="Chưa có phiếu hội phí cho thành viên này.")
        else:
            paid = fee_summary["da_dong"]
            due = fee_summary["con_phai_dong"]
            status = "✓  Đã đóng" if due == 0 else "!  Còn hội phí"
            detail = f"{status}\n\nĐã đóng: {paid:,.0f} VNĐ\nCòn phải đóng: {due:,.0f} VNĐ"
            if fee_summary["so_cho_xac_nhan"]:
                detail += f"\nChờ Admin xác nhận: {fee_summary['so_cho_xac_nhan']} khoản"
            self.dues_label.config(text=detail)
        self.ve_bieu_do()

    def ve_bieu_do(self):
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        width = max(canvas.winfo_width(), 280)
        height = max(canvas.winfo_height(), 150)
        left, right, top, bottom = 32, width - 14, 12, height - 27
        canvas.create_line(left, bottom, right, bottom, fill="#D8E1ED")
        attended = [dk for dk in self.ql_sk.ds_dk if dk.ma_tv == self.ma_tv and dk.da_diem_danh]
        data = []
        for dk in attended:
            sk = self.ql_sk.tim_sk(dk.ma_sk)
            if sk:
                data.append((sk.ngay_to_chuc, sk.diem_cong))
        data = sorted(data, key=lambda x: datetime.strptime(x[0], "%d/%m/%Y"))[-6:]
        if not data:
            canvas.create_text(width / 2, height / 2, text="Chưa có hoạt động được điểm danh", fill=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9))
            return
        max_value = max(points for _, points in data) or 1
        slot = (right - left) / len(data)
        for i, (date_text, points) in enumerate(data):
            x0 = left + i * slot + slot * 0.22
            x1 = left + (i + 1) * slot - slot * 0.22
            y1 = bottom - 18
            y0 = y1 - (height - top - 46) * points / max_value
            canvas.create_rectangle(x0, y0, x1, y1, fill="#65A9ED" if i < len(data) - 1 else "#3478E5", outline="")
            canvas.create_text((x0 + x1) / 2, bottom - 8, text=date_text[:5], fill=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 8))


class GiaoDienSinhVien(tk.Tk):
    """Dashboard riêng dành cho sinh viên với thanh điều hướng và trang tổng quan."""
    def __init__(self, tai_khoan, ql_tk, on_logout):
        super().__init__()
        self.tai_khoan = tai_khoan
        self.ql_tk = ql_tk
        self.on_logout = on_logout

        self.title(f"CỔNG THÔNG TIN SINH VIÊN CLB | {tai_khoan.ten_dang_nhap}")
        self.geometry("1200x760")
        self.minsize(980, 620)
        ap_dung_giao_dien(self)

        from su_kien import QuanLySuKien, TabSuKienSinhVien
        from Bao_cao_Thong_ke import TabThongKeSinhVien, ThongKeHoatDong
        from thanh_toan_hoi_phi import QuanLyThanhToanHoiPhi, TabHoiPhiSinhVien

        self.ql_tv = QuanLyThanhVien()
        self.ql_sk = QuanLySuKien()
        self.ql_hp = QuanLyHoiPhi()
        self.ql_thanh_toan_hp = QuanLyThanhToanHoiPhi(self.ql_tv, self.ql_sk)
        self.tk_hd = ThongKeHoatDong(self.ql_tv, self.ql_sk)
        # Tương thích tài khoản demo cũ chưa có trường ma_tv.
        if not tai_khoan.ma_tv and tai_khoan.ten_dang_nhap == "sinhvien" and self.ql_tv.ds_tv:
            tai_khoan.ma_tv = self.ql_tv.ds_tv[0].ma_dinh_danh
            if not ql_tk.luu_du_lieu():
                tai_khoan.ma_tv = None
                messagebox.showerror(
                    "Không thể liên kết hồ sơ",
                    "Không lưu được mã thành viên cho tài khoản demo. Hồ sơ cá nhân và QR sẽ bị giới hạn đến khi lưu được liên kết.",
                    parent=self,
                )

        shell = tk.Frame(self, bg=MAU_GIAO_DIEN["nen"])
        shell.pack(fill="both", expand=True)
        sidebar = tk.Frame(shell, bg="#173D70", width=224)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        brand = tk.Frame(sidebar, bg="#173D70", padx=20, pady=22)
        brand.pack(fill="x")
        tk.Label(brand, text="◈", bg="#173D70", fg="white", font=("Segoe UI Symbol", 28, "bold")).pack(side="left", padx=(0, 10))
        tk.Label(brand, text="Câu lạc bộ\nSinh viên", bg="#173D70", fg="white", justify="left", font=("Segoe UI", 13, "bold")).pack(side="left")

        self.nav_buttons = {}
        nav = tk.Frame(sidebar, bg="#173D70", padx=10, pady=8)
        nav.pack(fill="x")
        nav_items = (
            ("Trang chủ", "⌂"),
            ("Thông tin cá nhân", "♙"),
            ("Danh sách thành viên", "♧"),
            ("Sự kiện", "▦"),
            ("Lịch sử tham gia", "◷"),
            ("Hội phí", "▤"),
            ("Bảng xếp hạng", "♜"),
        )
        for title, icon in nav_items:
            button = tk.Button(nav, text=f"{icon}   {title}", anchor="w", command=lambda item=title: self.mo_trang(item), bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=14, pady=11, cursor="hand2", font=("Segoe UI", 9, "bold"))
            button.pack(fill="x", pady=2)
            self.nav_buttons[title] = button

        tk.Frame(sidebar, bg="#6C8DB4", height=1).pack(side="bottom", fill="x", padx=18, pady=(0, 8))
        tk.Button(sidebar, text="⚿   Đổi mật khẩu", anchor="w", command=self.doi_mat_khau, bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=24, pady=10, cursor="hand2", font=("Segoe UI", 9)).pack(side="bottom", fill="x")
        tk.Button(sidebar, text="⇥   Đăng xuất", anchor="w", command=self.dang_xuat, bg="#173D70", fg="#E7F0FC", activebackground="#2862A7", activeforeground="white", relief="flat", bd=0, padx=24, pady=10, cursor="hand2", font=("Segoe UI", 9)).pack(side="bottom", fill="x", pady=(0, 4))

        main_area = tk.Frame(shell, bg=MAU_GIAO_DIEN["nen"])
        main_area.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main_area, bg="#DCEAFF", padx=24, pady=15)
        header.pack(fill="x")
        tv_hien_tai = self.ql_tv.tim_theo_ma(tai_khoan.ma_tv) if tai_khoan.ma_tv else None
        ten_hien_thi = tv_hien_tai.ho_ten if tv_hien_tai else tai_khoan.ten_dang_nhap
        ban_hien_thi = f"Sinh viên - Thành viên {tv_hien_tai.ban}" if tv_hien_tai else "Sinh viên - Câu lạc bộ sinh viên"
        intro = tk.Frame(header, bg="#DCEAFF")
        intro.pack(side="left", fill="x", expand=True)
        self.lbl_welcome = tk.Label(intro, text=f"Chào mừng, {ten_hien_thi}", bg="#DCEAFF", fg=MAU_GIAO_DIEN["navy"], font=("Segoe UI", 15, "bold"))
        self.lbl_welcome.pack(anchor="w")
        tk.Label(intro, text=ban_hien_thi, bg="#DCEAFF", fg=MAU_GIAO_DIEN["phu"], font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))
        tk.Label(header, text=f"◉   {ten_hien_thi}  ▾", bg="#DCEAFF", fg=MAU_GIAO_DIEN["chu"], font=("Segoe UI", 9, "bold")).pack(side="right", padx=10)

        self.content = tk.Frame(main_area, bg=MAU_GIAO_DIEN["nen"])
        self.content.pack(fill="both", expand=True)
        self.tab_ho_so = TabHoSoSinhVien(self.content, self.ql_tv, tai_khoan.ma_tv, self.cap_nhat_ho_so)
        self.pages = {
            "Trang chủ": TrangChuSinhVien(self.content, self.ql_tv, self.ql_sk, self.ql_hp, tai_khoan.ma_tv, self.ql_thanh_toan_hp),
            "Thông tin cá nhân": self.tab_ho_so,
            "Danh sách thành viên": TabThanhVienSinhVien(self.content, self.ql_tv),
            "Sự kiện": TabSuKienSinhVien(self.content, self.ql_sk, self.ql_tv, tai_khoan.ma_tv),
            "Lịch sử tham gia": TabLichSuThamGiaSinhVien(self.content, self.ql_sk, tai_khoan.ma_tv),
            "Hội phí": TabHoiPhiSinhVien(self.content, self.ql_tv, tai_khoan.ma_tv, tai_khoan, self.ql_thanh_toan_hp),
            "Bảng xếp hạng": TabThongKeSinhVien(self.content, self.tk_hd),
        }
        self.mo_trang("Trang chủ")

        self.protocol("WM_DELETE_WINDOW", self.thoat)

    def mo_ho_so(self):
        self.mo_trang("Thông tin cá nhân")

    def mo_trang(self, ten_trang):
        for page in self.pages.values():
            page.pack_forget()
        page = self.pages[ten_trang]
        page.pack(fill="both", expand=True)
        for ten, button in self.nav_buttons.items():
            active = ten == ten_trang
            button.configure(bg="#2F80ED" if active else "#173D70", fg="white" if active else "#E7F0FC")
        refresh = getattr(page, "tai_du_lieu", None) or getattr(page, "tai_su_kien", None)
        if refresh:
            refresh()
        elif hasattr(page, "ve_tv"):
            page.after_idle(page.ve_tv)

    def doi_mat_khau(self):
        mo_form_doi_mat_khau(self, self.ql_tk, self.tai_khoan.ten_dang_nhap)

    def thong_tin_ca_nhan(self):
        tv = self.ql_tv.tim_theo_ma(self.tai_khoan.ma_tv) if self.tai_khoan.ma_tv else None
        if not tv:
            messagebox.showinfo("Hồ sơ", "Tài khoản chưa được liên kết với hồ sơ thành viên. Vui lòng liên hệ Admin.", parent=self)
            return
        messagebox.showinfo(
            "Thông tin cá nhân",
            f"Mã thành viên: {tv.ma_dinh_danh}\nHọ tên: {tv.ho_ten}\nEmail: {tv.email}\nSố điện thoại: {tv.sdt}\nBan: {tv.ban}\nChức vụ: {tv.chuc_vu}\nĐiểm hoạt động: {tv.diem_hoat_dong}",
            parent=self,
        )

    def cap_nhat_ho_so(self):
        tv = self.ql_tv.tim_theo_ma(self.tai_khoan.ma_tv) if self.tai_khoan.ma_tv else None
        if not tv:
            messagebox.showinfo("Hồ sơ", "Tài khoản chưa được liên kết với hồ sơ thành viên. Vui lòng liên hệ Admin.", parent=self)
            return
        dialog = tk.Toplevel(self)
        dialog.title("Cập nhật thông tin liên hệ")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(bg=MAU_GIAO_DIEN["nen"])
        dialog.geometry("520x390")

        header = tk.Frame(dialog, bg=MAU_GIAO_DIEN["navy"], padx=22, pady=16)
        header.pack(fill="x")
        tk.Label(header, text="CẬP NHẬT HỒ SƠ", bg=MAU_GIAO_DIEN["navy"], fg="white", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(header, text="Chỉnh sửa thông tin liên hệ của bạn.", bg=MAU_GIAO_DIEN["navy"], fg="#C5D6EA", font=("Segoe UI", 9)).pack(anchor="w", pady=(3, 0))

        form = ttk.LabelFrame(dialog, text=f"Mã thành viên: {tv.ma_dinh_danh}", padding=(20, 16))
        form.pack(fill="x", padx=20, pady=18)
        entries = {}
        for row, (key, label, value) in enumerate((
            ("ten", "Họ và tên", tv.ho_ten),
            ("email", "Email", tv.email),
            ("sdt", "Số điện thoại", tv.sdt),
        )):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=8)
            entry = ttk.Entry(form, width=42)
            entry.insert(0, value)
            entry.grid(row=row, column=1, sticky="ew", pady=8)
            entries[key] = entry
        form.columnconfigure(1, weight=1)

        actions = ttk.Frame(dialog, padding=(20, 0, 20, 16))
        actions.pack(fill="x")
        ttk.Button(actions, text="Hủy", command=dialog.destroy).pack(side="right", padx=(8, 0))

        def luu_thay_doi():
            ten = entries["ten"].get().strip()
            email = entries["email"].get().strip()
            sdt = entries["sdt"].get().strip()
            ok, msg = QuanLyThanhVien.kiem_tra_hop_le(tv.ma_dinh_danh, ten, email, sdt)
            if not ok:
                messagebox.showerror("Thông tin không hợp lệ", msg, parent=dialog)
                return
            trung_email = any(x.ma_dinh_danh != tv.ma_dinh_danh and x.email.lower() == email.lower() for x in self.ql_tv.ds_tv)
            if trung_email:
                messagebox.showerror("Email đã tồn tại", "Email này đang được dùng bởi thành viên khác.", parent=dialog)
                return
            ok, msg = self.ql_tv.cap_nhat(tv.ma_dinh_danh, ten, email, sdt, tv.ban, tv.chuc_vu)
            if not ok:
                messagebox.showerror("Cập nhật hồ sơ", msg, parent=dialog)
                return
            messagebox.showinfo("Cập nhật hồ sơ", msg, parent=dialog)
            self.tab_ho_so.tai_du_lieu()
            self.pages["Trang chủ"].tai_du_lieu()
            self.lbl_welcome.config(text=f"Chào mừng, {ten}")
            dialog.destroy()

        ttk.Button(actions, text="Lưu thay đổi", style="Primary.TButton", command=luu_thay_doi).pack(side="right")
        entries["ten"].focus_set()

    def dang_xuat(self):
        if messagebox.askyesno("Đăng xuất", "Quay lại màn hình đăng nhập?"):
            self.destroy()
            self.on_logout()

    def thoat(self):
        if messagebox.askyesno("Thoát", "Bạn có chắc muốn thoát ứng dụng?"):
            self.destroy()
