import csv
import sys
import random
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from ban_va_quyen import LuuTruJSON, DANH_SACH_BAN
from thanh_vien import ThanhVien
from su_kien import SuKien, DangKySuKien


class ThongKeHoatDong:
    def __init__(self, ql_tv, ql_sk):
        self.ql_tv = ql_tv
        self.ql_sk = ql_sk

    def top_thanh_vien_tich_cuc(self, top_n=5):
        return sorted(self.ql_tv.ds_tv, key=lambda tv: tv.diem_hoat_dong, reverse=True)[:top_n]

    def top_su_kien_dong_nguoi(self, top_n=5):
        dem = {}
        for dk in self.ql_sk.ds_dk:
            dem[dk.ma_sk] = dem.get(dk.ma_sk, 0) + 1
        ket_qua = []
        for sk in self.ql_sk.ds_sk:
            ket_qua.append((sk.ten_sk, dem.get(sk.ma_sk, 0)))
        return sorted(ket_qua, key=lambda x: x[1], reverse=True)[:top_n]

    def xuat_bao_cao_csv(self, duong_dan):
        try:
            with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Mã TV", "Họ tên", "Ban", "Chức vụ", "Điểm hoạt động"])
                for tv in self.ql_tv.ds_tv:
                    writer.writerow([tv.ma_dinh_danh, tv.ho_ten, tv.ban, tv.chuc_vu, tv.diem_hoat_dong])
            return True, "Xuất báo cáo CSV thành công!"
        except OSError as e:
            return False, f"Lỗi xuất CSV: {e}"

    def sinh_du_lieu_mau(self):
        ho = ["Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Vũ"]
        dem = ["Văn", "Thị", "Hoàng", "Minh", "Đăng", "Như"]
        ten = ["An", "Bình", "Khoa", "Ngọc", "Phúc", "Thư", "Linh", "Nam"]

        # Sinh 8 thành viên mẫu nếu chưa có
        for i in range(1, 9):
            ma = f"TV{i:03d}"
            if not self.ql_tv.tim_theo_ma(ma):
                ho_ten = f"{random.choice(ho)} {random.choice(dem)} {random.choice(ten)}"
                tv = ThanhVien(
                    ma, ho_ten, f"sv{i}@huit.edu.vn", f"09012345{i:02d}",
                    random.choice(DANH_SACH_BAN), "Thành viên", random.randint(10, 95)
                )
                self.ql_tv.ds_tv.append(tv)
        self.ql_tv.luu_du_lieu()

        # Sinh 4 sự kiện mẫu
        ten_sk_mau = ["Workshop Python", "Hội trại Tân SV", "Giải chạy bộ", "Talkshow AI"]
        for i, t_sk in enumerate(ten_sk_mau, start=1):
            ma_sk = f"SK{i:02d}"
            if not self.ql_sk.tim_sk(ma_sk):
                self.ql_sk.ds_sk.append(SuKien(ma_sk, t_sk, f"2026-12-{10+i}", f"Hội trường {i}", 15))
                # Sinh lượt đăng ký ngẫu nhiên
                for tv in random.sample(self.ql_tv.ds_tv, k=min(len(self.ql_tv.ds_tv), random.randint(2, 6))):
                    self.ql_sk.ds_dk.append(DangKySuKien(ma_sk, tv.ma_dinh_danh, random.choice([True, False])))
        self.ql_sk.luu_du_lieu()


class TabThongKe(ttk.Frame):
    def __init__(self, parent, ql_tv, ql_sk, callback_refresh_all):
        super().__init__(parent, padding=10)
        self.tk_hd = ThongKeHoatDong(ql_tv, ql_sk)
        self.callback_refresh_all = callback_refresh_all
        self.tao_giao_dien()

    def tao_giao_dien(self):
        frm_top = ttk.Frame(self)
        frm_top.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(frm_top, text="Vẽ biểu đồ TV tích cực", command=self.ve_bieu_do_tv).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_top, text="Vẽ biểu đồ SK đông người", command=self.ve_bieu_do_sk).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_top, text="Sinh dữ liệu mẫu (Random)", command=self.sinh_mau).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_top, text="Xuất báo cáo CSV", command=self.xuat_csv).pack(side=tk.LEFT, padx=4)
        ttk.Button(frm_top, text="Xuất JSON tổng hợp", command=self.xuat_json).pack(side=tk.LEFT, padx=4)

        self.canvas = tk.Canvas(self, bg="white", height=380, bd=1, relief=tk.SUNKEN)
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=5)

        thong_tin_sys = f"Môi trường: Python {sys.version.split()[0]} | Nền tảng: {sys.platform}"
        ttk.Label(self, text=thong_tin_sys, font=("Arial", 8, "italic")).pack(anchor=tk.E)

    def ve_bieu_do_cot(self, tieu_de, du_lieu, mau="#3498DB"):
        self.canvas.delete("all")
        w, h = 880, 360
        self.canvas.create_text(w // 2, 22, text=tieu_de, font=("Arial", 13, "bold"), fill="#2C3E50")

        if not du_lieu:
            self.canvas.create_text(w // 2, h // 2, text="Chưa có dữ liệu để thống kê.", font=("Arial", 11))
            return

        max_val = max(v for _, v in du_lieu) or 1
        bar_w = 80
        gap = 55
        start_x = 90
        base_y = 310
        max_bar_h = 220

        self.canvas.create_line(60, base_y, w - 40, base_y, width=2)
        for idx, (nhan, gia_tri) in enumerate(du_lieu):
            x0 = start_x + idx * (bar_w + gap)
            bar_h = (gia_tri / max_val) * max_bar_h
            y0 = base_y - bar_h
            self.canvas.create_rectangle(x0, y0, x0 + bar_w, base_y, fill=mau, outline="#1B4F72")
            self.canvas.create_text(x0 + bar_w // 2, y0 - 12, text=str(gia_tri), font=("Arial", 10, "bold"))
            self.canvas.create_text(x0 + bar_w // 2, base_y + 18, text=nhan[:14], font=("Arial", 9))

    def ve_bieu_do_tv(self):
        top_tv = self.tk_hd.top_thanh_vien_tich_cuc(5)
        du_lieu = [(tv.ho_ten.split()[-1] + f" ({tv.ma_dinh_danh})", tv.diem_hoat_dong) for tv in top_tv]
        self.ve_bieu_do_cot("TOP 5 THÀNH VIÊN TÍCH CỰC (THEO ĐIỂM HOẠT ĐỘNG)", du_lieu, "#2E86C1")

    def ve_bieu_do_sk(self):
        top_sk = self.tk_hd.top_su_kien_dong_nguoi(5)
        self.ve_bieu_do_cot("TOP 5 SỰ KIỆN ĐÔNG NGƯỜI THAM GIA", top_sk, "#27AE60")

    def sinh_mau(self):
        self.tk_hd.sinh_du_lieu_mau()
        self.callback_refresh_all()
        self.ve_bieu_do_tv()
        messagebox.showinfo("Thành công", "Đã sinh dữ liệu mẫu ngẫu nhiên thành công!")

    def xuat_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if path:
            ok, msg = self.tk_hd.xuat_bao_cao_csv(path)
            messagebox.showinfo("Xuất CSV", msg) if ok else messagebox.showerror("Lỗi", msg)

    def xuat_json(self):
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if path:
            tong_hop = {
                "tong_thanh_vien": len(self.tk_hd.ql_tv.ds_tv),
                "tong_su_kien": len(self.tk_hd.ql_sk.ds_sk),
                "top_thanh_vien": [tv.to_dict() for tv in self.tk_hd.top_thanh_vien_tich_cuc(5)]
            }
            if LuuTruJSON.ghi_file(path, tong_hop):
                messagebox.showinfo("Xuất JSON", "Đã xuất báo cáo JSON tổng hợp thành công!")


