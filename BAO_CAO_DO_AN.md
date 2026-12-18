# Báo cáo đồ án – Đề tài 4: Ứng dụng quản lý câu lạc bộ sinh viên

## 1. Phân tích yêu cầu

Ứng dụng quản lý thành viên và ban phụ trách, tổ chức sự kiện, đăng ký tham gia, điểm danh, điểm hoạt động và các khoản thu hội phí. Quản trị viên có quyền quản lý dữ liệu; sinh viên xem/cập nhật hồ sơ cá nhân, xem sự kiện, đăng ký hoặc hủy đăng ký trước ngày diễn ra, tra cứu hội phí và bảng xếp hạng.

Các dữ liệu nghiệp vụ được lưu trong JSON để giữ dữ liệu sau khi đóng ứng dụng. Báo cáo thống kê được xuất CSV/JSON. Giao diện dùng Tkinter/ttk, Treeview cho danh sách, DateEntry cho ngày sự kiện, Canvas cho biểu đồ, Notebook nhiều tab trong khu vực quản trị và thanh điều hướng cho dashboard.

## 2. Thiết kế lớp và module

| Module | Lớp/chức năng chính | Trách nhiệm |
|---|---|---|
| `ban_va_quyen.py` | `Nguoi`, `TaiKhoan`, `BanPhuTrach`, `KhoanThuHoiPhi` | Lớp dữ liệu cơ sở, tài khoản/phân quyền, ban và khoản thu; đọc/ghi JSON; giao diện đăng nhập và các tab ban, hội phí, tài khoản. |
| `thanh_vien.py` | `ThanhVien`, `QuanLyThanhVien`, `MemberCard`, `GiaoDienAdmin`, `GiaoDienSinhVien` | Hồ sơ thành viên; giao diện thành viên và hai dashboard theo vai trò; trang chủ, lịch sử tham gia và biểu đồ Canvas. |
| `su_kien.py` | `SuKien`, `DangKySuKien`, `QuanLySuKien`, `CuaSoQR` | Sự kiện, đăng ký, hủy, điểm danh/cộng điểm, QR giả lập và thông báo trong ứng dụng. |
| `Bao_cao_Thong_ke.py` | `ThongKeHoatDong`, `TabThongKeAdmin`, `TabThongKeSinhVien` | Xếp hạng thành viên, sự kiện đông người, biểu đồ và nhập/xuất CSV/JSON. |
| `main.py` | `khoi_tao_du_lieu`, `khoi_dong` | Khởi tạo các file JSON và mở màn hình đúng vai trò sau đăng nhập. |

Quan hệ chính: `ThanhVien` kế thừa `Nguoi`; `QuanLyThanhVien`, `QuanLySuKien`, `QuanLyHoiPhi` và `QuanLyBan` quản lý danh sách đối tượng tương ứng; `ThongKeHoatDong` đọc dữ liệu từ bộ quản lý thành viên và sự kiện.

## 3. Thiết kế dữ liệu

- `thanh_vien.json`: mã thành viên, họ tên, email, số điện thoại, ban, chức vụ, điểm hoạt động.
- `ban.json`: tên ban và mô tả.
- `su_kien.json`: mã/tên sự kiện, ngày, địa điểm và điểm cộng.
- `dang_ky.json`: mã sự kiện, mã thành viên và trạng thái điểm danh.
- `hoi_phi.json`: mã phiếu, thành viên, kỳ/nội dung thu, số tiền, ngày thu và trạng thái. Ngày thu để trống khi khoản chưa đóng; mỗi thành viên chỉ có một khoản cho cùng kỳ/nội dung.
- `tai_khoan.json`: tên đăng nhập, hash mật khẩu, vai trò và mã hồ sơ liên kết.
- `thong_bao.json`: nội dung, sự kiện liên quan, người gửi và thời gian gửi.
- `tin_tuc_api.json`: dữ liệu tin tức lấy từ nguồn ngoài.

Các file JSON mẫu được đặt trong `data/`; CSV mẫu thành viên là `Danh_sach_sinh_vien.csv`. Dữ liệu quan trọng được sao lưu trước khi ghi.

## 4. Kiểm thử

`tests/test_core.py` có 19 trường hợp kiểm thử cho khôi phục JSON, tạo/sửa/xóa ban, quản lý hội phí, kiểm tra ngày sự kiện, đăng ký/hủy, chặn hủy sau điểm danh, cộng điểm một lần, kiểm tra thành viên, đăng nhập/đổi mật khẩu, thống kê và xóa dữ liệu tham chiếu.

Chạy bộ kiểm thử bằng:

```powershell
python -m unittest discover -s tests -v
```

## 5. Hướng dẫn sử dụng

1. Cài Python 3.10 trở lên và cài thư viện bằng `python -m pip install -r requirements.txt`.
2. Chạy ứng dụng với `python main.py`.
3. Đăng nhập tài khoản Admin để quản lý thành viên, ban, sự kiện, điểm danh, hội phí, tài khoản và báo cáo. Khu vực nghiệp vụ Admin có Notebook nhiều tab; trang chủ có thao tác nhanh.
4. Đăng nhập hoặc tạo tài khoản Sinh viên để xem dashboard, hồ sơ, sự kiện, lịch sử tham gia, hội phí và bảng xếp hạng.
5. Admin có thể tạo thông báo từ tab sự kiện; thông báo đã lưu trong JSON sẽ hiện ở trang chủ Sinh viên.
6. Thoát/đăng xuất rồi mở lại ứng dụng để xác nhận dữ liệu vẫn còn trong `data/`.

Tài khoản dùng thử và hướng dẫn demo chi tiết được ghi trong `README.md`.


