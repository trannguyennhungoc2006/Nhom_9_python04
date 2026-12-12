from ban_va_quyen import CuaSoDangNhap, QuanLyTaiKhoan
from thanh_vien import GiaoDienAdmin, GiaoDienSinhVien


def khoi_dong():
    ql_tk = QuanLyTaiKhoan()

    def mo_giao_dien_theo_quyen(tai_khoan):
        if tai_khoan.vai_tro == "Admin":
            app = GiaoDienAdmin(tai_khoan, ql_tk, on_logout=khoi_dong)
        else:
            app = GiaoDienSinhVien(tai_khoan, ql_tk, on_logout=khoi_dong)
        app.mainloop()

    login = CuaSoDangNhap(ql_tk, on_login_success=mo_giao_dien_theo_quyen)
    login.mainloop()


if __name__ == "__main__":
    khoi_dong()
