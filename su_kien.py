import html
import re
import ssl
import json
import random
from datetime import datetime
import tkinter as tk
import urllib.error
import urllib.request
from tkinter import messagebox, simpledialog, ttk

from ban_va_quyen import (
    FILE_DANG_KY,
    FILE_SU_KIEN,
    FILE_TIN_TUC,
    FILE_THONG_BAO,
    LuuTruJSON,
    ghi_nhat_ky,
)

try:
    from tkcalendar import DateEntry
    CO_CALENDAR = True
except ImportError:
    CO_CALENDAR = False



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
            "diem_cong": self.diem_cong,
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
        self.ds_sk = [SuKien.from_dict(x) for x in LuuTruJSON.doc_file(FILE_SU_KIEN, [])]
        self.ds_dk = [DangKySuKien.from_dict(x) for x in LuuTruJSON.doc_file(FILE_DANG_KY, [])]

    def luu_du_lieu(self):
        du_lieu_sk = LuuTruJSON.doc_file(FILE_SU_KIEN, [])
        du_lieu_dk = LuuTruJSON.doc_file(FILE_DANG_KY, [])
        if not LuuTruJSON.ghi_file(FILE_SU_KIEN, [sk.to_dict() for sk in self.ds_sk]):
            return False
        if not LuuTruJSON.ghi_file(FILE_DANG_KY, [dk.to_dict() for dk in self.ds_dk]):
            LuuTruJSON.ghi_file(FILE_SU_KIEN, du_lieu_sk)
            LuuTruJSON.ghi_file(FILE_DANG_KY, du_lieu_dk)
            return False
        return True

    def tim_sk(self, ma_sk):
        for sk in self.ds_sk:
            if sk.ma_sk == ma_sk:
                return sk
        return None

    @staticmethod
    def ngay_hop_le(ngay):
        try:
            datetime.strptime(ngay, "%d/%m/%Y")
        except (TypeError, ValueError):
            return False
        return True

    @staticmethod
    def kiem_tra_su_kien_hop_le(ma, ten, ngay, dia_diem, diem):
        if not re.match(r"^SK\d{2,}$", ma or ""):
            return False, "Mã sự kiện phải bắt đầu bằng SK và có ít nhất 2 chữ số (VD: SK01)!"
        if not ten or not ten.strip():
            return False, "Tên sự kiện không được để trống!"
        if not QuanLySuKien.ngay_hop_le(ngay):
            return False, "Ngày tổ chức không hợp lệ; vui lòng nhập theo dạng dd/mm/yyyy!"
        if not dia_diem or not dia_diem.strip():
            return False, "Địa điểm không được để trống!"
        try:
            diem = int(diem)
        except (TypeError, ValueError):
            return False, "Điểm cộng phải là số nguyên không âm!"
        if diem < 0:
            return False, "Điểm cộng phải là số nguyên không âm!"
        return True, ""

    def them_su_kien(self, sk):
        ok, err = self.kiem_tra_su_kien_hop_le(
            sk.ma_sk,
            sk.ten_sk,
            sk.ngay_to_chuc,
            sk.dia_diem,
            sk.diem_cong,
        )
        if not ok:
            return False, err
        if self.tim_sk(sk.ma_sk):
            return False, "Trùng mã sự kiện!"
        self.ds_sk.append(sk)
        if not self.luu_du_lieu():
            self.ds_sk.pop()
            return False, "Không thể lưu sự kiện; thay đổi đã được hoàn tác."
        ghi_nhat_ky("event_created", chi_tiet=sk.ma_sk)
        return True, "Tạo sự kiện thành công!"

    def cap_nhat_su_kien(self, ma_sk, ten_sk, ngay_to_chuc, dia_diem, diem_cong):
        sk = self.tim_sk(ma_sk)
        if not sk:
            return False, "Không tìm thấy sự kiện!"
        ok, err = self.kiem_tra_su_kien_hop_le(
            ma_sk,
            ten_sk,
            ngay_to_chuc,
            dia_diem,
            diem_cong,
        )
        if not ok:
            return False, err
        old = (sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, sk.diem_cong)
        sk.ten_sk = ten_sk
        sk.ngay_to_chuc = ngay_to_chuc
        sk.dia_diem = dia_diem
        sk.diem_cong = int(diem_cong)
        if not self.luu_du_lieu():
            sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, sk.diem_cong = old
            return False, "Không thể lưu cập nhật sự kiện; thay đổi đã được hoàn tác."
        ghi_nhat_ky("event_updated", chi_tiet=ma_sk)
        return True, "Cập nhật sự kiện thành công!"

    def xoa_su_kien(self, ma_sk):
        if not self.tim_sk(ma_sk):
            return False, "Không tìm thấy sự kiện!"
        old_sk, old_dk = self.ds_sk, self.ds_dk
        self.ds_sk = [sk for sk in old_sk if sk.ma_sk != ma_sk]
        self.ds_dk = [dk for dk in old_dk if dk.ma_sk != ma_sk]
        if not self.luu_du_lieu():
            self.ds_sk, self.ds_dk = old_sk, old_dk
            return False, "Không thể xóa sự kiện; dữ liệu đã được hoàn tác."
        ghi_nhat_ky("event_deleted", chi_tiet=ma_sk)
        return True, "Xóa sự kiện và đăng ký liên quan thành công!"

    def dang_ky(self, ma_sk, ma_tv, ql_tv):
        if not self.tim_sk(ma_sk):
            return False, "Sự kiện không tồn tại!"
        if not ql_tv.tim_theo_ma(ma_tv):
            return False, f"Không tìm thấy thành viên {ma_tv}!"
        if any(dk.ma_sk == ma_sk and dk.ma_tv == ma_tv for dk in self.ds_dk):
            return False, "Thành viên này đã đăng ký sự kiện!"
        dk = DangKySuKien(ma_sk, ma_tv, False)
        self.ds_dk.append(dk)
        if not self.luu_du_lieu():
            self.ds_dk.remove(dk)
            return False, "Không thể lưu đăng ký; thao tác đã được hoàn tác."
        return True, "Đăng ký tham gia thành công!"

    def diem_danh(self, ma_sk, ma_tv, ql_tv):
        sk = self.tim_sk(ma_sk)
        tv = ql_tv.tim_theo_ma(ma_tv)
        if not sk or not tv:
            return False, "Không tìm thấy sự kiện hoặc thành viên!"
        for dk in self.ds_dk:
            if dk.ma_sk == ma_sk and dk.ma_tv == ma_tv:
                if dk.da_diem_danh:
                    return False, "Thành viên này đã được điểm danh trước đó!"
                old_points = tv.diem_hoat_dong
                dk.da_diem_danh = True
                tv.diem_hoat_dong += sk.diem_cong
                if not ql_tv.luu_du_lieu():
                    dk.da_diem_danh = False
                    tv.diem_hoat_dong = old_points
                    return False, "Không thể lưu điểm thành viên; điểm danh đã được hoàn tác."
                if not self.luu_du_lieu():
                    dk.da_diem_danh = False
                    tv.diem_hoat_dong = old_points
                    ql_tv.luu_du_lieu()
                    return False, "Không thể lưu điểm danh; điểm đã được hoàn tác."
                ghi_nhat_ky("event_attendance", chi_tiet=f"{ma_sk}:{ma_tv}")
                return True, f"Đã điểm danh {tv.ho_ten} (+{sk.diem_cong} điểm HĐ)!"
        return False, "Thành viên chưa đăng ký sự kiện này!"

    def huy_dang_ky(self, ma_sk, ma_tv):
        for dk in self.ds_dk:
            if dk.ma_sk == ma_sk and dk.ma_tv == ma_tv:
                if dk.da_diem_danh:
                    return False, "Không thể hủy vì thành viên đã được điểm danh!"
                self.ds_dk.remove(dk)
                if not self.luu_du_lieu():
                    self.ds_dk.append(dk)
                    return False, "Không thể lưu việc hủy đăng ký; thao tác đã được hoàn tác."
                return True, "Hủy đăng ký sự kiện thành công!"
        return False, "Không tìm thấy đăng ký cần hủy!"

    @staticmethod
    def crawl_tin_tuc_api():
        ctx = ssl.create_default_context()
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        # Bước 1: Thử crawl trực tiếp từ trang HUIT (bắt cả text lẫn thuộc tính title)
        ds_tin = []
        da_co = set()
        for url in ("https://huit.edu.vn/tin-tuc", "https://huit.edu.vn/"):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                    noi_dung_html = resp.read().decode("utf-8", errors="ignore")

                # Tìm tất cả thẻ <a>
                for tag in re.findall(r"<a\b[^>]*>.*?</a>", noi_dung_html, re.S | re.I):
                    href_m = re.search(r'href=["\']([^"\']+)["\']', tag, re.I)
                    if not href_m:
                        continue
                    href = href_m.group(1).strip()

                    title_m = re.search(r'title=["\']([^"\']+)["\']', tag, re.I)
                    inner = re.sub(r"<[^>]+>", "", tag)
                    tieu_de = title_m.group(1) if title_m else inner
                    tieu_de = html.unescape(" ".join(tieu_de.split())).strip()

                    if len(tieu_de) < 25 or tieu_de in da_co:
                        continue
                    if href.startswith("/"):
                        href = "https://huit.edu.vn" + href
                    if not href.startswith("http"):
                        continue

                    da_co.add(tieu_de)
                    ds_tin.append({"id": len(ds_tin) + 1, "tieu_de": tieu_de, "noi_dung": href})
                    if len(ds_tin) >= 10:
                        break
                if ds_tin:
                    LuuTruJSON.ghi_file(FILE_TIN_TUC, ds_tin)
                    return True, f"Đã crawl và lưu {len(ds_tin)} bài báo từ HUIT vào {FILE_TIN_TUC}!"
            except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                continue

        # Bước 2: Dự phòng - Crawl RSS Giáo dục VnExpress (bài báo tiếng Việt thật, luôn ổn định)
        try:
            rss_url = "https://vnexpress.net/rss/giao-duc.rss"
            req = urllib.request.Request(rss_url, headers=headers)
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                xml_text = resp.read().decode("utf-8", errors="ignore")

            items = re.findall(r"<item>(.*?)</item>", xml_text, re.S | re.I)
            for item in items[:10]:
                t_m = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", item, re.S | re.I)
                l_m = re.search(r"<link>(.*?)</link>", item, re.S | re.I)
                if t_m and l_m:
                    tieu_de = html.unescape(t_m.group(1).strip())
                    link = l_m.group(1).strip()
                    ds_tin.append({"id": len(ds_tin) + 1, "tieu_de": tieu_de, "noi_dung": link})

            if ds_tin:
                LuuTruJSON.ghi_file(FILE_TIN_TUC, ds_tin)
                return True, f"Trang HUIT tải động JS. Đã tự động crawl {len(ds_tin)} tin Giáo dục (VnExpress) vào {FILE_TIN_TUC}!"
            return False, "Không lấy được bài viết nào từ cả 2 nguồn!"
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
            return False, f"Lỗi kết nối mạng khi crawl: {e}"




class CuaSoQR(tk.Toplevel):
    """Vẽ mã QR giả lập duy nhất theo seed mã thành viên trên Canvas."""
    def __init__(self, master, ma_tv, ho_ten):
        super().__init__(master)
        self.title(f"Thẻ QR Thành viên - {ma_tv}")
        self.geometry("280x320")
        self.resizable(False, False)

        tk.Label(self, text=f"{ho_ten} ({ma_tv})", font=("Arial", 11, "bold"), pady=8).pack()
        canvas = tk.Canvas(self, width=200, height=200, bg="white", bd=1, relief="solid")
        canvas.pack(pady=6)

        rng = random.Random(ma_tv)
        cell = 10
        for r in range(20):
            for c in range(20):
                in_corner = (r < 5 and c < 5) or (r < 5 and c > 14) or (r > 14 and c < 5)
                if in_corner or rng.choice([True, False]):
                    canvas.create_rectangle(c * cell, r * cell, (c + 1) * cell, (r + 1) * cell, fill="black", outline="")
        tk.Label(self, text="Mã QR điểm danh CLB (Giả lập)", font=("Arial", 9, "italic")).pack(pady=6)


class TabSuKienAdmin(ttk.Frame):
    def __init__(self, master, ql_sk, ql_tv, callback_refresh_tv):
        super().__init__(master, padding=10)
        self.ql_sk = ql_sk
        self.ql_tv = ql_tv
        self.callback_refresh_tv = callback_refresh_tv
        self.tao_giao_dien()
        self.tai_su_kien()

    def tao_giao_dien(self):
        frm = ttk.LabelFrame(self, text="Tạo Sự kiện mới (Admin)", padding=8)
        frm.pack(fill="x", pady=(0, 8))

        ttk.Label(frm, text="Mã SK:").grid(row=0, column=0, sticky="w", padx=4)
        self.ent_ma = ttk.Entry(frm, width=10)
        self.ent_ma.grid(row=0, column=1, padx=4)

        ttk.Label(frm, text="Tên sự kiện:").grid(row=0, column=2, sticky="w", padx=4)
        self.ent_ten = ttk.Entry(frm, width=22)
        self.ent_ten.grid(row=0, column=3, padx=4)

        ttk.Label(frm, text="Ngày:").grid(row=0, column=4, sticky="w", padx=4)
        self.ent_ngay = DateEntry(frm, date_pattern="dd/mm/yyyy", width=12) if CO_CALENDAR else ttk.Entry(frm, width=12)
        if not CO_CALENDAR:
            self.ent_ngay.insert(0, "20/12/2026")
        self.ent_ngay.grid(row=0, column=5, padx=4)

        ttk.Label(frm, text="Địa điểm:").grid(row=0, column=6, sticky="w", padx=4)
        self.ent_dd = ttk.Entry(frm, width=14)
        self.ent_dd.grid(row=0, column=7, padx=4)

        ttk.Label(frm, text="Điểm:").grid(row=0, column=8, sticky="w", padx=4)
        self.ent_diem = ttk.Entry(frm, width=6)
        self.ent_diem.insert(0, "10")
        self.ent_diem.grid(row=0, column=9, padx=4)

        ttk.Button(frm, text="Tạo sự kiện", command=self.tao_su_kien).grid(row=0, column=10, padx=6)
        ttk.Button(frm, text="Cập nhật", command=self.sua_su_kien).grid(row=1, column=10, padx=6)

        frm_act = ttk.Frame(self)
        frm_act.pack(fill="x", pady=4)
        ttk.Label(frm_act, text="Mã TV:").pack(side="left")
        self.ent_matv = ttk.Entry(frm_act, width=12)
        self.ent_matv.pack(side="left", padx=4)
        ttk.Button(frm_act, text="Đăng ký SK", command=self.dang_ky_sk).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Điểm danh (+Điểm)", command=self.diem_danh_sk).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Hủy đăng ký", command=self.huy_dang_ky_sk).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Xóa sự kiện", command=self.xoa_su_kien).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Tạo mã QR", command=self.mo_qr).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Gửi thông báo", command=self.gui_thong_bao).pack(side="left", padx=4)
        ttk.Button(frm_act, text="Crawl Tin tức (API)", command=self.crawl_api).pack(side="right", padx=4)

        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True, pady=6)

        self.tree_sk = ttk.Treeview(paned, columns=("ma", "ten", "ngay", "dd", "diem"), show="headings", height=13)
        for c, h, w in zip(("ma", "ten", "ngay", "dd", "diem"), ["Mã SK", "Tên sự kiện", "Ngày", "Địa điểm", "Điểm"], [70, 170, 90, 110, 55]):
            self.tree_sk.heading(c, text=h)
            self.tree_sk.column(c, width=w, anchor="center")
        self.tree_sk.bind("<<TreeviewSelect>>", self.chon_su_kien)
        paned.add(self.tree_sk, weight=3)

        self.tree_dk = ttk.Treeview(paned, columns=("ma_tv", "ten_tv", "tt"), show="headings", height=13)
        for c, h, w in zip(("ma_tv", "ten_tv", "tt"), ["Mã TV", "Họ tên", "Trạng thái"], [80, 150, 110]):
            self.tree_dk.heading(c, text=h)
            self.tree_dk.column(c, width=w, anchor="center")
        paned.add(self.tree_dk, weight=2)

    def tai_su_kien(self):
        for i in self.tree_sk.get_children():
            self.tree_sk.delete(i)
        for sk in self.ql_sk.ds_sk:
            self.tree_sk.insert("", "end", values=(sk.ma_sk, sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, sk.diem_cong))

    def chon_su_kien(self, event):
        sel = self.tree_sk.selection()
        if not sel:
            return
        ma, ten, ngay, dia_diem, diem = self.tree_sk.item(sel[0])["values"]
        self.ent_ma.delete(0, tk.END)
        self.ent_ma.insert(0, ma)
        self.ent_ten.delete(0, tk.END)
        self.ent_ten.insert(0, ten)
        self.ent_ngay.delete(0, tk.END)
        self.ent_ngay.insert(0, ngay)
        self.ent_dd.delete(0, tk.END)
        self.ent_dd.insert(0, dia_diem)
        self.ent_diem.delete(0, tk.END)
        self.ent_diem.insert(0, diem)
        self.tai_dang_ky()

    def tai_dang_ky(self):
        for i in self.tree_dk.get_children():
            self.tree_dk.delete(i)
        sel = self.tree_sk.selection()
        if not sel:
            return
        ma_sk = self.tree_sk.item(sel[0])["values"][0]
        for dk in self.ql_sk.ds_dk:
            if dk.ma_sk == ma_sk:
                tv = self.ql_tv.tim_theo_ma(dk.ma_tv)
                ten = tv.ho_ten if tv else "---"
                self.tree_dk.insert("", "end", values=(dk.ma_tv, ten, "Đã điểm danh" if dk.da_diem_danh else "Chưa điểm danh"))

    def tao_su_kien(self):
        ma, ten, dd = self.ent_ma.get().strip().upper(), self.ent_ten.get().strip(), self.ent_dd.get().strip()
        if not ma or not ten or not dd:
            messagebox.showwarning("Thiếu thông tin", "Nhập đầy đủ Mã SK, Tên SK và Địa điểm!")
            return
        try:
            diem = int(self.ent_diem.get())
            if diem < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Điểm cộng phải là số nguyên >= 0!")
            return
        ok, msg = self.ql_sk.them_su_kien(SuKien(ma, ten, self.ent_ngay.get(), dd, diem))
        if ok:
            self.tai_su_kien()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def sua_su_kien(self):
        sel = self.tree_sk.selection()
        if not sel:
            messagebox.showwarning("Chú ý", "Chọn sự kiện cần cập nhật!")
            return
        ma = self.tree_sk.item(sel[0])["values"][0]
        ten = self.ent_ten.get().strip()
        dd = self.ent_dd.get().strip()
        if not ten or not dd:
            messagebox.showwarning("Thiếu thông tin", "Tên sự kiện và địa điểm không được để trống!")
            return
        try:
            diem = int(self.ent_diem.get())
            if diem < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Lỗi", "Điểm cộng phải là số nguyên >= 0!")
            return
        ok, msg = self.ql_sk.cap_nhat_su_kien(ma, ten, self.ent_ngay.get(), dd, diem)
        if ok:
            self.tai_su_kien()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def xoa_su_kien(self):
        sel = self.tree_sk.selection()
        if not sel:
            return
        ma = self.tree_sk.item(sel[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Xóa sự kiện {ma} và toàn bộ đăng ký liên quan?"):
            ok, msg = self.ql_sk.xoa_su_kien(ma)
            if ok:
                self.tai_su_kien()
                self.tai_dang_ky()
                messagebox.showinfo("Thành công", msg)
            else:
                messagebox.showerror("Lỗi", msg)

    def dang_ky_sk(self):
        sel = self.tree_sk.selection()
        if not sel:
            messagebox.showwarning("Chú ý", "Chọn 1 sự kiện trước!")
            return
        ma_sk = self.tree_sk.item(sel[0])["values"][0]
        ma_tv = self.ent_matv.get().strip().upper()
        ok, msg = self.ql_sk.dang_ky(ma_sk, ma_tv, self.ql_tv)
        if ok:
            self.tai_dang_ky()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showerror("Lỗi", msg)

    def diem_danh_sk(self):
        sel_sk, sel_dk = self.tree_sk.selection(), self.tree_dk.selection()
        if not sel_sk or not sel_dk:
            messagebox.showwarning("Chú ý", "Chọn Sự kiện và Thành viên đã đăng ký!")
            return
        ma_sk = self.tree_sk.item(sel_sk[0])["values"][0]
        ma_tv = self.tree_dk.item(sel_dk[0])["values"][0]
        ok, msg = self.ql_sk.diem_danh(ma_sk, ma_tv, self.ql_tv)
        if ok:
            self.tai_dang_ky()
            self.callback_refresh_tv()
            messagebox.showinfo("Thành công", msg)
        else:
            messagebox.showwarning("Thông báo", msg)

    def huy_dang_ky_sk(self):
        sel_sk, sel_dk = self.tree_sk.selection(), self.tree_dk.selection()
        if not sel_sk or not sel_dk:
            messagebox.showwarning("Chú ý", "Chọn Sự kiện và Thành viên đã đăng ký!")
            return
        ma_sk = self.tree_sk.item(sel_sk[0])["values"][0]
        ma_tv = self.tree_dk.item(sel_dk[0])["values"][0]
        if messagebox.askyesno("Xác nhận", f"Hủy đăng ký của {ma_tv} khỏi {ma_sk}?"):
            ok, msg = self.ql_sk.huy_dang_ky(ma_sk, ma_tv)
            if ok:
                self.tai_dang_ky()
                messagebox.showinfo("Thành công", msg)
            else:
                messagebox.showwarning("Thông báo", msg)

    def mo_qr(self):
        ma_tv = self.ent_matv.get().strip().upper()
        tv = self.ql_tv.tim_theo_ma(ma_tv)
        if not tv:
            messagebox.showwarning("Chú ý", "Nhập Mã TV hợp lệ để tạo mã QR!")
            return
        CuaSoQR(self, tv.ma_dinh_danh, tv.ho_ten)

    def gui_thong_bao(self):
        sel = self.tree_sk.selection()
        values = self.tree_sk.item(sel[0])["values"] if sel else None
        ma_sk = values[0] if values else ""
        ten_sk = values[1] if values else "Toàn CLB"
        nd = simpledialog.askstring("Gửi thông báo", f"Nhập nội dung thông báo ({ten_sk}):", parent=self)
        if not nd or not nd.strip():
            return
        ds_tb = LuuTruJSON.doc_file(FILE_THONG_BAO, [])
        ds_tb.append({
            "id": f"TB{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
            "ma_sk": ma_sk,
            "ten_sk": ten_sk,
            "noi_dung": nd.strip(),
            "nguoi_gui": "Admin",
            "thoi_gian": datetime.now().isoformat(timespec="minutes"),
        })
        if LuuTruJSON.ghi_file(FILE_THONG_BAO, ds_tb):
            messagebox.showinfo("Thông báo CLB", f"Đã gửi thông báo trong ứng dụng: {ten_sk}", parent=self)
        else:
            messagebox.showerror("Thông báo CLB", "Không thể lưu thông báo. Vui lòng thử lại.", parent=self)

    def crawl_api(self):
        ok, msg = QuanLySuKien.crawl_tin_tuc_api()
        messagebox.showinfo("Crawl API", msg) if ok else messagebox.showerror("Lỗi API", msg)


class TabSuKienSinhVien(ttk.Frame):
    """Sinh viên xem sự kiện và chỉ quản lý đăng ký gắn với hồ sơ của mình."""
    def __init__(self, master, ql_sk, ql_tv, ma_tv=None):
        super().__init__(master, padding=10)
        self.ql_sk = ql_sk
        self.ql_tv = ql_tv
        self.ma_tv = ma_tv

        frm_top = ttk.Frame(self)
        frm_top.pack(fill="x", pady=(0, 8))
        ttk.Label(frm_top, text="Sự kiện CLB và đăng ký cá nhân", font=("Arial", 10, "bold")).pack(side="left")
        self.btn_huy = ttk.Button(frm_top, text="Hủy đăng ký", command=self.huy_dang_ky)
        self.btn_huy.pack(side="right", padx=4)
        self.btn_dang_ky = ttk.Button(frm_top, text="Đăng ký sự kiện", command=self.dang_ky)
        self.btn_dang_ky.pack(side="right", padx=4)
        ttk.Button(frm_top, text="Xem mã QR theo Mã TV", command=self.xem_qr).pack(side="right", padx=4)
        ttk.Button(frm_top, text="Xem Tin tức API đã lưu", command=self.xem_tin_tuc).pack(side="right", padx=4)

        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        self.tree_sk = ttk.Treeview(paned, columns=("ma", "ten", "ngay", "dd", "diem"), show="headings", height=15)
        for c, h, w in zip(("ma", "ten", "ngay", "dd", "diem"), ["Mã SK", "Tên sự kiện", "Ngày", "Địa điểm", "Điểm"], [70, 180, 90, 120, 55]):
            self.tree_sk.heading(c, text=h)
            self.tree_sk.column(c, width=w, anchor="center")
        self.tree_sk.bind("<<TreeviewSelect>>", lambda e: self.tai_dang_ky())
        paned.add(self.tree_sk, weight=3)

        self.tree_dk = ttk.Treeview(paned, columns=("ma_tv", "ten_tv", "tt"), show="headings", height=15)
        for c, h, w in zip(("ma_tv", "ten_tv", "tt"), ["Mã TV", "Họ tên", "Trạng thái"], [80, 150, 110]):
            self.tree_dk.heading(c, text=h)
            self.tree_dk.column(c, width=w, anchor="center")
        paned.add(self.tree_dk, weight=2)

        for sk in self.ql_sk.ds_sk:
            self.tree_sk.insert("", "end", values=(sk.ma_sk, sk.ten_sk, sk.ngay_to_chuc, sk.dia_diem, sk.diem_cong))

    def tai_dang_ky(self):
        for i in self.tree_dk.get_children():
            self.tree_dk.delete(i)
        sel = self.tree_sk.selection()
        if not sel or not self.ma_tv:
            return
        ma_sk = self.tree_sk.item(sel[0])["values"][0]
        for dk in self.ql_sk.ds_dk:
            if self.ma_tv and dk.ma_tv != self.ma_tv:
                continue
            if dk.ma_sk == ma_sk:
                tv = self.ql_tv.tim_theo_ma(dk.ma_tv)
                ten = tv.ho_ten if tv else "---"
                self.tree_dk.insert("", "end", values=(dk.ma_tv, ten, "Đã điểm danh" if dk.da_diem_danh else "Chưa điểm danh"))

    def dang_ky(self):
        if not self.ma_tv:
            messagebox.showwarning("Hồ sơ chưa liên kết", "Tài khoản chưa được liên kết với hồ sơ thành viên. Vui lòng liên hệ Admin.", parent=self)
            return
        sel = self.tree_sk.selection()
        if not sel:
            messagebox.showwarning("Chọn sự kiện", "Hãy chọn sự kiện muốn đăng ký.", parent=self)
            return
        ma_sk = self.tree_sk.item(sel[0])["values"][0]
        sk = self.ql_sk.tim_sk(ma_sk)
        try:
            ngay_sk = datetime.strptime(sk.ngay_to_chuc, "%d/%m/%Y").date()
        except (AttributeError, ValueError):
            messagebox.showerror("Ngày không hợp lệ", "Không thể đăng ký vì ngày sự kiện không hợp lệ.", parent=self)
            return
        if ngay_sk < datetime.now().date():
            messagebox.showwarning("Sự kiện đã qua", "Không thể đăng ký sự kiện đã diễn ra.", parent=self)
            return
        ok, msg = self.ql_sk.dang_ky(ma_sk, self.ma_tv, self.ql_tv)
        (messagebox.showinfo if ok else messagebox.showwarning)("Đăng ký sự kiện", msg, parent=self)
        self.tai_dang_ky()

    def huy_dang_ky(self):
        if not self.ma_tv:
            return
        sel = self.tree_sk.selection()
        if not sel:
            messagebox.showwarning("Chọn sự kiện", "Hãy chọn sự kiện cần hủy đăng ký.", parent=self)
            return
        ma_sk = self.tree_sk.item(sel[0])["values"][0]
        sk = self.ql_sk.tim_sk(ma_sk)
        try:
            khoa_dang_ky = datetime.strptime(sk.ngay_to_chuc, "%d/%m/%Y").date()
        except (AttributeError, ValueError):
            messagebox.showerror("Ngày không hợp lệ", "Không thể xác định thời hạn hủy.", parent=self)
            return
        if datetime.now().date() >= khoa_dang_ky:
            messagebox.showwarning("Đã khóa đăng ký", "Chỉ được hủy trước ngày diễn ra sự kiện.", parent=self)
            return
        if not messagebox.askyesno("Xác nhận", "Hủy đăng ký sự kiện này?", parent=self):
            return
        ok, msg = self.ql_sk.huy_dang_ky(ma_sk, self.ma_tv)
        (messagebox.showinfo if ok else messagebox.showwarning)("Hủy đăng ký", msg, parent=self)
        self.tai_dang_ky()

    def xem_qr(self):
        if not self.ma_tv:
            messagebox.showwarning("Hồ sơ chưa liên kết", "Tài khoản chưa có hồ sơ thành viên. Vui lòng liên hệ Admin.", parent=self)
            return
        tv = self.ql_tv.tim_theo_ma(self.ma_tv)
        if tv:
            CuaSoQR(self, tv.ma_dinh_danh, tv.ho_ten)
        else:
            messagebox.showwarning("Không tìm thấy", "Không tìm thấy hồ sơ QR của bạn.", parent=self)

    def xem_tin_tuc(self):
        ds = LuuTruJSON.doc_file(FILE_TIN_TUC, [])
        if not ds:
            messagebox.showinfo("Tin tức", "Chưa có tin tức API nào được Admin tải về.")
            return
        nd = "\n\n".join(f"[{b['id']}] {b['tieu_de']}" for b in ds)
        messagebox.showinfo("Tin tức CLB (API)", nd)
