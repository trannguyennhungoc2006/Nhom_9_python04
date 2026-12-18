import csv
import copy
import json
import random
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ban_va_quyen import DANH_SACH_BAN, LuuTruJSON
from su_kien import DangKySuKien, SuKien
from thanh_vien import QuanLyThanhVien, ThanhVien


class ThongKeHoatDong:
    def __init__(self, ql_tv, ql_sk):
        self.ql_tv = ql_tv
        self.ql_sk = ql_sk

    def top_thanh_vien_tich_cuc(self, top_n=5):
        return sorted(self.ql_tv.ds_tv, key=lambda tv: tv.diem_hoat_dong, reverse=True)[:top_n]

    def top_su_kien_dong_nguoi(self, top_n=5):
        return [(ten, dang_ky) for ten, dang_ky, _ in self.thong_ke_su_kien()[:top_n]]

    def thong_ke_su_kien(self):
        """Trả về (tên, lượt đăng ký, lượt đã điểm danh) cho từng sự kiện."""
        dem_dang_ky = {}
        dem_tham_du = {}
        for dk in self.ql_sk.ds_dk:
            dem_dang_ky[dk.ma_sk] = dem_dang_ky.get(dk.ma_sk, 0) + 1
            if dk.da_diem_danh:
                dem_tham_du[dk.ma_sk] = dem_tham_du.get(dk.ma_sk, 0) + 1
        rows = [
            (sk.ten_sk, dem_dang_ky.get(sk.ma_sk, 0), dem_tham_du.get(sk.ma_sk, 0))
            for sk in self.ql_sk.ds_sk
        ]
        return sorted(rows, key=lambda row: (row[1], row[0]), reverse=True)

    def top_su_kien_tham_du(self, top_n=5):
        rows = sorted(self.thong_ke_su_kien(), key=lambda row: (row[2], row[0]), reverse=True)
        return [(ten, da_tham_du) for ten, _, da_tham_du in rows[:top_n]]

    def xuat_bao_cao_csv(self, duong_dan):
        try:
            with open(duong_dan, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Mã TV", "Họ tên", "Email", "SĐT", "Ban", "Chức vụ", "Điểm HĐ"])
                for tv in self.ql_tv.ds_tv:
                    writer.writerow([tv.ma_dinh_danh, tv.ho_ten, tv.email, tv.sdt, tv.ban, tv.chuc_vu, tv.diem_hoat_dong])
            return True, "Xuất báo cáo CSV thành công!"
        except OSError as e:
            return False, f"Lỗi ghi file CSV: {e}"

    def nhap_du_lieu_tu_file(self, duong_dan):
        them_moi = 0
        bo_qua = 0
        ban_ghi_tho = []

        try:
            if duong_dan.lower().endswith(".csv"):
                with open(duong_dan, "r", encoding="utf-8-sig", newline="") as f:
                    reader = csv.reader(f)
                    for idx, row in enumerate(reader):
                        if not row or len(row) < 4:
                            continue
                        if idx == 0 and row[0].strip().lower() in ("mã tv", "ma_tv", "ma_dinh_danh", "mã"):
                            continue
                        ban_ghi_tho.append({
                            "ma": row[0].strip().upper(),
                            "ten": row[1].strip(),
                            "email": row[2].strip(),
                            "sdt": row[3].strip(),
                            "ban": row[4].strip() if len(row) > 4 else "",
                            "chuc_vu": row[5].strip() if len(row) > 5 else "Thành viên",
                            "diem": row[6].strip() if len(row) > 6 else 0,
                        })
            elif duong_dan.lower().endswith(".json"):
                with open(duong_dan, "r", encoding="utf-8-sig") as f:
                    ds = json.load(f)
                if not isinstance(ds, list):
                    return False, "File JSON phải chứa danh sách (list) thành viên!"
                for item in ds:
                    if not isinstance(item, dict):
                        bo_qua += 1
                        continue
                    ban_ghi_tho.append({
                        "ma": str(item.get("ma_dinh_danh") or item.get("ma_tv") or "").strip().upper(),
                        "ten": str(item.get("ho_ten") or "").strip(),
                        "email": str(item.get("email") or "").strip(),
                        "sdt": str(item.get("sdt") or "").strip(),
                        "ban": str(item.get("ban") or "").strip(),
                        "chuc_vu": str(item.get("chuc_vu") or "Thành viên").strip(),
                        "diem": item.get("diem_hoat_dong", 0),
                    })
            else:
                return False, "Chỉ hỗ trợ định dạng file .csv hoặc .json!"
        except (OSError, json.JSONDecodeError, csv.Error) as e:
            return False, f"Lỗi đọc file dữ liệu: {e}"

        thanh_vien_moi = []
        ma_da_co = {tv.ma_dinh_danh.upper() for tv in self.ql_tv.ds_tv}
        email_da_co = {tv.email.strip().casefold() for tv in self.ql_tv.ds_tv}
        for bg in ban_ghi_tho:
            ok, _ = QuanLyThanhVien.kiem_tra_hop_le(bg["ma"], bg["ten"], bg["email"], bg["sdt"])
            ma_chuan = bg["ma"].upper()
            email_chuan = bg["email"].strip().casefold()
            if not ok or ma_chuan in ma_da_co or email_chuan in email_da_co:
                bo_qua += 1
                continue

            ban = bg["ban"] if bg["ban"] in DANH_SACH_BAN else DANH_SACH_BAN[0]
            chuc_vu = bg["chuc_vu"] if bg["chuc_vu"] else "Thành viên"
            try:
                diem = max(0, int(bg["diem"]))
            except (ValueError, TypeError):
                diem = 0

            thanh_vien_moi.append(ThanhVien(ma_chuan, bg["ten"], bg["email"], bg["sdt"], ban, chuc_vu, diem))
            ma_da_co.add(ma_chuan)
            email_da_co.add(email_chuan)

        them_moi = len(thanh_vien_moi)
        if them_moi:
            self.ql_tv.ds_tv.extend(thanh_vien_moi)
            if not self.ql_tv.luu_du_lieu():
                del self.ql_tv.ds_tv[-them_moi:]
                return False, "Không thể lưu danh sách nhập; dữ liệu trong bộ nhớ đã được hoàn tác."
        return True, f"Đã nạp {them_moi} thành viên mới (bỏ qua {bo_qua} dòng lỗi hoặc trùng mã/email)."

    
    def sinh_du_lieu_mau(self, so_luong=30):
        tv_truoc = copy.deepcopy(self.ql_tv.ds_tv)
        sk_truoc = copy.deepcopy(self.ql_sk.ds_sk)
        dk_truoc = copy.deepcopy(self.ql_sk.ds_dk)
        ho = ["Nguyễn", "Trần", "Lê", "Phạm", "Vũ", "Huỳnh", "Đặng", "Bùi", "Đỗ", "Hồ"]
        dem = ["Văn", "Thị", "Hoàng", "Minh", "Ngọc", "Thanh", "Quốc", "Anh"]
        ten = ["An", "Bình", "Khoa", "Ngọc", "Phúc", "Thư", "Linh", "Nam", "Huy", "Trang", "Vy", "Đạt"]
        chuc_vu_mau = ["Thành viên", "Thành viên", "Thành viên", "Trưởng ban"]

        for i in range(1, so_luong + 1):
            ma = f"TV{i:03d}"
            if not self.ql_tv.tim_theo_ma(ma):
                ht = f"{random.choice(ho)} {random.choice(dem)} {random.choice(ten)}"
                self.ql_tv.ds_tv.append(
                    ThanhVien(
                        ma,
                        ht,
                        f"sv{i:02d}@huit.edu.vn",
                        f"09012345{i:02d}",
                        random.choice(DANH_SACH_BAN),
                        random.choice(chuc_vu_mau),
                        random.randint(10, 100),
                    )
                )

        sk_mau = [
            ("SK01", "Workshop Python", "20/12/2026", "Hội trường A", 15),
            ("SK02", "Hackathon HUIT", "25/12/2026", "Phòng Lab 302", 20),
            ("SK03", "Giao lưu Tân SV", "02/01/2027", "Sân trường", 10),
            ("SK04", "Seminar AI", "10/01/2027", "Hội trường B", 15),
            ("SK05", "Teambuilding CLB", "18/01/2027", "Công viên Đầm Sen", 25),
        ]
        for ma, ten_sk, ngay, dd, diem in sk_mau:
            if not self.ql_sk.tim_sk(ma):
                self.ql_sk.ds_sk.append(SuKien(ma, ten_sk, ngay, dd, diem))

        if self.ql_tv.ds_tv:
            for sk in self.ql_sk.ds_sk:
                so_ng = random.randint(1, min(22, len(self.ql_tv.ds_tv)))
                for tv in random.sample(self.ql_tv.ds_tv, so_ng):
                    if not any(d.ma_sk == sk.ma_sk and d.ma_tv == tv.ma_dinh_danh for d in self.ql_sk.ds_dk):
                        self.ql_sk.ds_dk.append(DangKySuKien(sk.ma_sk, tv.ma_dinh_danh, random.choice([True, False])))

        # Điểm được tính từ sự kiện đã điểm danh để hồ sơ không lệch dữ liệu đăng ký.
        tong_diem = {tv.ma_dinh_danh: 0 for tv in self.ql_tv.ds_tv}
        su_kien_theo_ma = {sk.ma_sk: sk for sk in self.ql_sk.ds_sk}
        for dk in self.ql_sk.ds_dk:
            sk = su_kien_theo_ma.get(dk.ma_sk)
            if dk.da_diem_danh and sk and dk.ma_tv in tong_diem:
                tong_diem[dk.ma_tv] += sk.diem_cong
        for tv in self.ql_tv.ds_tv:
            tv.diem_hoat_dong = tong_diem[tv.ma_dinh_danh]
        if not self.ql_tv.luu_du_lieu() or not self.ql_sk.luu_du_lieu():
            self.ql_tv.ds_tv = tv_truoc
            self.ql_sk.ds_sk = sk_truoc
            self.ql_sk.ds_dk = dk_truoc
            self.ql_tv.luu_du_lieu()
            self.ql_sk.luu_du_lieu()
            return False, "Không thể lưu đầy đủ dữ liệu mẫu; hãy kiểm tra file JSON và sao lưu."
        return True, "Đã tạo dữ liệu mẫu; điểm hoạt động khớp với lượt điểm danh."


def ve_bieu_do_cot_canvas(canvas, tieu_de, du_lieu, mau):
    canvas.delete("all")
    width = max(canvas.winfo_width(), 640)
    height = max(canvas.winfo_height(), 360)
    canvas.create_text(width / 2, 28, text=tieu_de, font=("Arial", 13, "bold"), fill="#1B365D")
    if not du_lieu:
        canvas.create_text(width / 2, height / 2, text="Chưa có dữ liệu để thống kê", font=("Arial", 11, "italic"), fill="gray")
        return

    max_val = max(v for _, v in du_lieu) or 1
    left, right = 64, width - 36
    base_y = height - 72
    max_h = max(80, base_y - 82)
    canvas.create_line(left, base_y, right, base_y, width=2)

    step = (right - left) / len(du_lieu)
    bar_w = min(68, step * 0.5)
    for idx, (nhan, val) in enumerate(du_lieu):
        center_x = left + (idx + 0.5) * step
        x0 = center_x - bar_w / 2
        bar_h = (val / max_val) * max_h
        canvas.create_rectangle(x0, base_y - bar_h, x0 + bar_w, base_y, fill=mau, outline="#1B365D")
        canvas.create_text(center_x, base_y - bar_h - 12, text=str(val), font=("Arial", 10, "bold"))
        canvas.create_text(center_x, base_y + 8, text=str(nhan), width=max(60, step - 10),
                           anchor="n", justify="center", font=("Arial", 9), fill="#1B365D")


class TabThongKeAdmin(ttk.Frame):
    def __init__(self, master, tk_hd, callback_refresh_all):
        super().__init__(master, padding=10)
        self.tk_hd = tk_hd
        self.callback_refresh_all = callback_refresh_all

        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", pady=(0, 8))
        ttk.Button(frm_btn, text="Biểu đồ TV tích cực", command=self.ve_tv).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Biểu đồ lượt đăng ký", command=self.ve_sk).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Biểu đồ lượt tham dự", command=self.ve_sk_tham_du).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Sinh dữ liệu mẫu (Random)", command=self.sinh_mau).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Xuất báo cáo CSV", command=self.xuat_csv).pack(side="right", padx=4)
        ttk.Button(frm_btn, text="Xuất JSON tổng hợp", command=self.xuat_json).pack(side="right", padx=4)
        ttk.Button(frm_btn, text="Nhập dữ liệu (CSV/JSON)", command=self.nhap_du_lieu).pack(side="left", padx=4)

        self.canvas = tk.Canvas(self, bg="white", height=360, bd=1, relief="solid")
        self.canvas.pack(fill="both", expand=True)

        env_info = f"Python {sys.version.split()[0]} | Hệ điều hành: {sys.platform}"
        ttk.Label(self, text=env_info, font=("Arial", 9, "italic"), foreground="gray").pack(anchor="e", pady=(4, 0))

    def ve_tv(self):
        data = [(tv.ho_ten, tv.diem_hoat_dong) for tv in self.tk_hd.top_thanh_vien_tich_cuc()]
        ve_bieu_do_cot_canvas(self.canvas, "TOP 5 THÀNH VIÊN TÍCH CỰC (ĐIỂM HOẠT ĐỘNG)", data, "#2E86C1")

    def ve_sk(self):
        data = self.tk_hd.top_su_kien_dong_nguoi()
        ve_bieu_do_cot_canvas(self.canvas, "TOP 5 SỰ KIỆN THEO LƯỢT ĐĂNG KÝ", data, "#27AE60")

    def ve_sk_tham_du(self):
        data = self.tk_hd.top_su_kien_tham_du()
        ve_bieu_do_cot_canvas(self.canvas, "TOP 5 SỰ KIỆN THEO LƯỢT ĐIỂM DANH", data, "#168C7A")

    def sinh_mau(self):
        self.tk_hd.sinh_du_lieu_mau(30)
        self.callback_refresh_all()
        self.ve_tv()
        messagebox.showinfo("Thành công", "Đã sinh dữ liệu mẫu và đồng bộ toàn bộ các Tab!")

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
                "top_thanh_vien": [tv.to_dict() for tv in self.tk_hd.top_thanh_vien_tich_cuc()],
            }
            if LuuTruJSON.ghi_file(path, tong_hop):
                messagebox.showinfo("Xuất JSON", "Đã xuất báo cáo tổng hợp JSON thành công!")
    def nhap_du_lieu(self):
        path = filedialog.askopenfilename(
            title="Chọn file danh sách thành viên",
            filetypes=[("CSV hoặc JSON", "*.csv *.json"), ("CSV files", "*.csv"), ("JSON files", "*.json")],
        )
        if not path:
            return
        ok, msg = self.tk_hd.nhap_du_lieu_tu_file(path)
        if ok:
            self.callback_refresh_all()
            self.ve_tv()
            messagebox.showinfo("Nạp dữ liệu", msg)
        else:
            messagebox.showerror("Lỗi nạp dữ liệu", msg)
            


class TabThongKeSinhVien(ttk.Frame):
    """Giao diện chỉ xem biểu đồ xếp hạng dành riêng cho Sinh viên."""
    def __init__(self, master, tk_hd):
        super().__init__(master, padding=10)
        self.tk_hd = tk_hd

        frm_btn = ttk.Frame(self)
        frm_btn.pack(fill="x", pady=(0, 8))
        ttk.Button(frm_btn, text="Xem Top 5 Thành viên tích cực", command=self.ve_tv).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Top 5 theo lượt đăng ký", command=self.ve_sk).pack(side="left", padx=4)
        ttk.Button(frm_btn, text="Top 5 theo điểm danh", command=self.ve_sk_tham_du).pack(side="left", padx=4)

        self.canvas = tk.Canvas(self, bg="white", height=380, bd=1, relief="solid")
        self.canvas.pack(fill="both", expand=True)
        self.ve_tv()

    def ve_tv(self):
        data = [(tv.ho_ten, tv.diem_hoat_dong) for tv in self.tk_hd.top_thanh_vien_tich_cuc()]
        ve_bieu_do_cot_canvas(self.canvas, "BẢNG XẾP HẠNG TOP 5 THÀNH VIÊN TÍCH CỰC", data, "#1E8449")

    def ve_sk(self):
        data = self.tk_hd.top_su_kien_dong_nguoi()
        ve_bieu_do_cot_canvas(self.canvas, "TOP SỰ KIỆN THEO LƯỢT ĐĂNG KÝ", data, "#2874A6")

    def ve_sk_tham_du(self):
        data = self.tk_hd.top_su_kien_tham_du()
        ve_bieu_do_cot_canvas(self.canvas, "TOP SỰ KIỆN THEO LƯỢT ĐIỂM DANH", data, "#168C7A")
