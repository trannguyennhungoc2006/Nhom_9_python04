import json
import random
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox
from ban_va_quyen import LuuTruJSON, FILE_SU_KIEN, FILE_DANG_KY, FILE_CRAWL

try:
    from tkcalendar import DateEntry
    CO_TKCALENDAR = True
except ImportError:
    CO_TKCALENDAR = False


class SuKien:
    def __init__(self, ma_sk, ten_sk, ngay_to_chuc, dia_diem, diem_cong=10):
        self.ma_sk = ma_sk
        self.ten_sk = ten_sk
        self.ngay_to_chuc = ngay_to_chuc
        self.dia_diem = dia_diem
        self.diem_cong = int(diem_cong)

    def to_dict(self):
        return {
            "ma_sk": self.ma_sk,
            "ten_sk": self.ten_sk,
            "ngay_to_chuc": self.ngay_to_chuc,
            "dia_diem": self.dia_diem,
            "diem_cong": self.diem_cong
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["ma_sk"], d["ten_sk"], d["ngay_to_chuc"], d["dia_diem"], d.get("diem_cong", 10))


class DangKySuKien:
    def __init__(self, ma_sk, ma_tv, da_diem_danh=False):
        self.ma_sk = ma_sk
        self.ma_tv = ma_tv
        self.da_diem_danh = bool(da_diem_danh)

    def to_dict(self):
        return {"ma_sk": self.ma_sk, "ma_tv": self.ma_tv, "da_diem_danh": self.da_diem_danh}

    @classmethod
    def from_dict(cls, d):
        return cls(d["ma_sk"], d["ma_tv"], d.get("da_diem_danh", False))


class QuanLySuKien:
    def __init__(self):
        self.ds_sk = [SuKien.from_dict(d) for d in LuuTruJSON.doc_file(FILE_SU_KIEN, [])]
        self.ds_dk = [DangKySuKien.from_dict(d) for d in LuuTruJSON.doc_file(FILE_DANG_KY, [])]

    def luu_du_lieu(self):
        LuuTruJSON.ghi_file(FILE_SU_KIEN, [sk.to_dict() for sk in self.ds_sk])
        LuuTruJSON.ghi_file(FILE_DANG_KY, [dk.to_dict() for dk in self.ds_dk])

    def tim_sk(self, ma_sk):
        for sk in self.ds_sk:
            if sk.ma_sk == ma_sk:
                return sk
        return None

    def them_su_kien(self, sk):
        if self.tim_sk(sk.ma_sk):
            return False, "Mã sự kiện đã tồn tại."
        self.ds_sk.append(sk)
        self.luu_du_lieu()
        return True, "Tạo sự kiện thành công."

    def dang_ky_tham_gia(self, ma_sk, ma_tv):
        if any(dk.ma_sk == ma_sk and dk.ma_tv == ma_tv for dk in self.ds_dk):
            return False, "Thành viên đã đăng ký sự kiện này."
        self.ds_dk.append(DangKySuKien(ma_sk, ma_tv, False))
        self.luu_du_lieu()
        return True, "Đăng ký tham gia thành công."

    def diem_danh(self, ma_sk, ma_tv, ql_tv):
        for dk in self.ds_dk:
            if dk.ma_sk == ma_sk and dk.ma_tv == ma_tv:
                if dk.da_diem_danh:
                    return False, "Thành viên này đã được điểm danh trước đó."
                dk.da_diem_danh = True
                sk = self.tim_sk(ma_sk)
                tv = ql_tv.tim_theo_ma(ma_tv)
                if sk and tv:
                    tv.diem_hoat_dong += sk.diem_cong
                    ql_tv.luu_du_lieu()
                self.luu_du_lieu()
                return True, f"Điểm danh thành công! Đã cộng {sk.diem_cong} điểm hoạt động."
        return False, "Không tìm thấy lượt đăng ký."

    @staticmethod
    def crawl_tin_tuc_api():
        """Lấy dữ liệu sự kiện/bài viết mẫu từ API công khai JSONPlaceholder và lưu JSON."""
        url = "https://jsonplaceholder.typicode.com/posts?_limit=5"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            ket_qua = [{"id": item["id"], "tieu_de": item["title"], "noi_dung": item["body"]} for item in raw]
            LuuTruJSON.ghi_file(FILE_CRAWL, ket_qua)
            return True, f"Đã lấy và lưu {len(ket_qua)} tin tức từ API vào {FILE_CRAWL}."
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            return False, f"Lỗi kết nối API: {e}"


class TabSuKien(ttk.Frame):
    def __init__(self, parent, ql_sk, ql_tv, vai_tro, callback_refresh_tv):
        super().__init__(parent, padding=10)
        self.ql_sk = ql_sk
        self.ql_tv = ql_tv
        self.vai_tro = vai_tro
        self.callback_refresh_tv = callback_refresh_tv
        self.tao_giao_dien()
        self.hien_thi_su_kien()

    def tao_giao_dien(self):
        # Phần 1: Tạo sự kiện
        frm_sk = ttk.LabelFrame(self, text="Tạo sự kiện mới", padding=8)
        frm_sk.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(frm_sk, text="Mã SK:").grid(row=0, column=0, padx=4, pady=3)
        self.ent_ma_sk = ttk.Entry(frm_sk, width=12)
        self.ent_ma_sk.grid(row=0, column=1, padx=4, pady=3)

        ttk.Label(frm_sk, text="Tên sự kiện:").grid(row=0, column=2, padx=4, pady=3)
        self.ent_ten_sk = ttk.Entry(frm_sk, width=25)
        self.ent_ten_sk.grid(row=0, column=3, padx=4, pady=3)

        ttk.Label(frm_sk, text="Ngày:").grid(row=0, column=4, padx=4, pady=3)
        if CO_TKCALENDAR:
            self.ent_ngay = DateEntry(frm_sk, width=12, date_pattern="yyyy-mm-dd")
        else:
            self.ent_ngay = ttk.Entry(frm_sk, width=14)
            self.ent_ngay.insert(0, "2026-12-20")
        self.ent_ngay.grid(row=0, column=5, padx=4, pady=3)

        ttk.Label(frm_sk, text="Địa điểm:").grid(row=1, column=0, padx=4, pady=3)
        self.ent_dia_diem = ttk.Entry(frm_sk, width=18)
        self.ent_dia_diem.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=4, pady=3)

        ttk.Label(frm_sk, text="Điểm cộng:").grid(row=1, column=3, sticky=tk.E, padx=4, pady=3)
        self.ent_diem = ttk.Entry(frm_sk, width=8)
        self.ent_diem.insert(0, "10")
        self.ent_diem.grid(row=1, column=4, sticky=tk.W, padx=4, pady=3)

        btn_admin = tk.NORMAL if self.vai_tro == "Admin" else tk.DISABLED
        ttk.Button(frm_sk, text="Tạo sự kiện", command=self.tao_su_kien, state=btn_admin).grid(row=1, column=5, padx=4, pady=3)

        # Phần 2: Đăng ký, Điểm danh & Nâng cao
        frm_dk = ttk.LabelFrame(self, text="Đăng ký, Điểm danh & Tiện ích nâng cao", padding=8)
        frm_dk.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(frm_dk, text="Mã TV:").pack(side=tk.LEFT, padx=4)
        self.ent_dk_tv = ttk.Entry(frm_dk, width=12)
        self.ent_dk_tv.pack(side=tk.LEFT, padx=4)

        ttk.Button(frm_dk, text="Đăng ký tham gia", command=self.dang_ky).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_dk, text="Điểm danh (+Điểm)", command=self.diem_danh, state=btn_admin).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_dk, text="Tạo mã QR giả lập", command=self.mo_qr_gia_lap).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_dk, text="Gửi thông báo", command=self.gui_thong_bao, state=btn_admin).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_dk, text="Crawl Tin tức (API)", command=self.chay_crawl).pack(side=tk.LEFT, padx=4)

        # Phần 3: Bảng Sự kiện & Bảng Đăng ký
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        self.tree_sk = ttk.Treeview(paned, columns=("ma", "ten", "ngay", "dd", "diem"), show="headings", height=12)
        for c, h in zip(("ma", "ten", "ngay", "dd", "diem"), ["Mã SK", "Tên sự kiện", "Ngày", "Địa điểm", "Điểm"]):
            self.tree_sk.heading(c, text=h)
            self.tree_sk.column(c, width=100, anchor=tk.CENTER)
        self.tree_sk.bind("<<TreeviewSelect>>", lambda e: self.hien_thi_dang_ky())
        paned.add(self.tree_sk, weight=3)

        self.tree_dk = ttk.Treeview(paned, columns=("ma_tv", "trang_thai"), show="headings", height=12)
        self.tree_dk.heading("ma_tv", text="Mã TV đăng ký")
        self.tree_dk.heading("trang_thai", text="Điểm danh")
        self.tree_dk.column("ma_tv", width=110, anchor=tk.CENTER)
        self.tree_dk.column("trang_thai", width=110, anchor=tk.CENTER)
        paned.add(self.tree_dk, weight=2)

    def hien_thi_su_kien(self):
        for i in self.tree_sk.get_children():
            self.tree_sk.delete(i)
        for sk in self.ql_sk.ds_sk:
            self.tree_sk.insert("", tk.END, values=(sk.ma_sk, sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, sk.diem_cong))

    def hien_thi_dang_ky(self):
        for i in self.tree_dk.get_children():
            self.tree_dk.delete(i)
        sel = self.tree_sk.selection()
        if not sel:
            return
        ma_sk = str(self.tree_sk.item(sel[0])["values"][0])
        for dk in self.ql_sk.ds_dk:
            if dk.ma_sk == ma_sk:
                tt = "Đã điểm danh" if dk.da_diem_danh else "Chưa điểm danh"
                self.tree_dk.insert("", tk.END, values=(dk.ma_tv, tt))

    def tao_su_kien(self):
        ma, ten, dd = self.ent_ma_sk.get().strip(), self.ent_ten_sk.get().strip(), self.ent_dia_diem.get().strip()
        if not ma or not ten:
            messagebox.showwarning("Thiếu thông tin", "Nhập mã và tên sự kiện.")
            return
        try:
            diem = int(self.ent_diem.get().strip())
            if diem < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Điểm cộng phải là số nguyên không âm.")
            return
        ok, msg = self.ql_sk.them_su_kien(SuKien(ma, ten, self.ent_ngay.get(), dd, diem))
        if ok:
            self.hien_thi_su_kien()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def dang_ky(self):
        sel = self.tree_sk.selection()
        ma_tv = self.ent_dk_tv.get().strip()
        if not sel or not ma_tv:
            messagebox.showwarning("Thông báo", "Chọn sự kiện và nhập Mã TV.")
            return
        if not self.ql_tv.tim_theo_ma(ma_tv):
            messagebox.showerror("Lỗi", "Mã thành viên không tồn tại.")
            return
        ma_sk = str(self.tree_sk.item(sel[0])["values"][0])
        ok, msg = self.ql_sk.dang_ky_tham_gia(ma_sk, ma_tv)
        if ok:
            self.hien_thi_dang_ky()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showwarning("Thông báo", msg)

    def diem_danh(self):
        sel_sk = self.tree_sk.selection()
        sel_dk = self.tree_dk.selection()
        if not sel_sk or not sel_dk:
            messagebox.showwarning("Thông báo", "Chọn sự kiện và thành viên cần điểm danh.")
            return
        ma_sk = str(self.tree_sk.item(sel_sk[0])["values"][0])
        ma_tv = str(self.tree_dk.item(sel_dk[0])["values"][0])
        ok, msg = self.ql_sk.diem_danh(ma_sk, ma_tv, self.ql_tv)
        if ok:
            self.hien_thi_dang_ky()
            self.callback_refresh_tv()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showwarning("Thông báo", msg)

    def mo_qr_gia_lap(self):
        ma_tv = self.ent_dk_tv.get().strip() or "TV001"
        win = tk.Toplevel(self)
        win.title(f"Thẻ QR Thành viên - {ma_tv}")
        win.geometry("240x270")
        canvas = tk.Canvas(win, width=200, height=200, bg="white")
        canvas.pack(pady=10)
        # Vẽ ma trận QR giả lập theo seed của mã thành viên
        rng = random.Random(ma_tv)
        size = 10
        for r in range(20):
            for c in range(20):
                if rng.choice([True, False]):
                    canvas.create_rectangle(c*size, r*size, (c+1)*size, (r+1)*size, fill="black", outline="")
        ttk.Label(win, text=f"Mã QR điểm danh: {ma_tv}", font=("Arial", 10, "bold")).pack()

    def gui_thong_bao(self):
        sel = self.tree_sk.selection()
        ten_sk = self.tree_sk.item(sel[0])["values"][1] if sel else "Hoạt động CLB tuần này"
        messagebox.showinfo("Thông báo CLB đã gửi", f"[THÔNG BÁO NỘI BỘ]\nKính mời toàn thể thành viên tham gia: {ten_sk}!")

    def chay_crawl(self):
        ok, msg = QuanLySuKien.crawl_tin_tuc_api()
        messagebox.showinfo("Crawl API", msg) if ok else messagebox.showerror("Lỗi Crawl", msg)
