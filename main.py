import os

from ban_va_quyen import (
    CuaSoDangNhap,
    FILE_BAN,
    FILE_DANG_KY,
    FILE_HOI_PHI,
    FILE_KHOAN_THU_HOI_PHI,
    FILE_GIAO_DICH_HOI_PHI,
    FILE_SU_KIEN,
    FILE_TAI_KHOAN,
    FILE_THANH_VIEN,
    FILE_TIN_TUC,
    FILE_THONG_BAO,
    LuuTruJSON,
    QuanLyTaiKhoan,
)
from thanh_vien import GiaoDienAdmin, GiaoDienSinhVien


def khoi_tao_du_lieu():
    for duong_dan in (
        FILE_TAI_KHOAN,
        FILE_THANH_VIEN,
        FILE_SU_KIEN,
        FILE_DANG_KY,
        FILE_HOI_PHI,
        FILE_KHOAN_THU_HOI_PHI,
        FILE_GIAO_DICH_HOI_PHI,
        FILE_TIN_TUC,
        FILE_THONG_BAO,
        FILE_BAN,
    ):
        du_lieu = LuuTruJSON.doc_file(duong_dan, [])
        if (
            not os.path.exists(duong_dan)
            or os.path.getsize(duong_dan) == 0
            or not isinstance(du_lieu, list)
        ):
            LuuTruJSON.ghi_file(duong_dan, [])


def khoi_dong():
    khoi_tao_du_lieu()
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
 