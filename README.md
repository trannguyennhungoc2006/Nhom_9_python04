# Ứng dụng quản lý câu lạc bộ sinh viên

Đồ án Python - Đề tài 4, Nhóm 9. Ứng dụng Tkinter hỗ trợ quản lý thành viên, ban phụ trách, sự kiện, đăng ký tham gia, điểm danh, hội phí và thống kê hoạt động.

## Yêu cầu

- Windows 10/11 và Python 3.10 trở lên.
- Python cần có Tkinter (bản cài đặt Python trên Windows thường đã bao gồm).
- Kết nối Internet chỉ cần khi dùng chức năng lấy tin bên ngoài.

## Cài đặt và chạy từ mã nguồn

Mở PowerShell tại thư mục dự án, sau đó chạy:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Ứng dụng tạo thư mục `data` và các file JSON cần thiết nếu chưa có. Dữ liệu được lưu cạnh mã nguồn, không phụ thuộc thư mục hiện hành của PowerShell.

## Tài khoản dùng thử

Khi chạy lần đầu, ứng dụng tạo sẵn:

| Vai trò | Tên đăng nhập | Mật khẩu |
|---|---|---|
| Quản trị viên | `admin` | `123456` |
| Sinh viên | `sinhvien` | `123456` |

Đổi mật khẩu mẫu trước khi sử dụng dữ liệu thật. Mật khẩu được lưu dưới dạng giá trị băm; không nhập thông tin nhạy cảm vào dữ liệu mẫu.

## Chức năng chính

- Quản lý thành viên, ban phụ trách, sự kiện, đăng ký/điểm danh và khoản thu hội phí.
- Tìm kiếm/lọc danh sách, phân quyền quản trị viên và sinh viên.
- Thống kê thành viên tích cực, sự kiện đông người; xuất báo cáo CSV/JSON.
- Nhập danh sách thành viên từ CSV/JSON và sinh dữ liệu mẫu.
- Lấy tin từ website/RSS bên ngoài và lưu vào JSON.
- Sao lưu dữ liệu JSON trước khi ghi; quản trị viên có thể chọn **Hệ thống → Khôi phục dữ liệu JSON...** để phục hồi. Dữ liệu hiện tại được lưu thành bản sao lưu trước khi khôi phục.
- Ghi nhật ký đăng nhập, đổi mật khẩu và một số thao tác quản lý vào `data/nhat_ky_hoat_dong.log`.
- Dữ liệu JSON được ghi qua file tạm và thay thế an toàn; file cũ được sao lưu trước khi ghi hoặc khôi phục.
- Khi xóa thành viên, ứng dụng đồng thời xóa đăng ký sự kiện và phiếu hội phí liên quan để tránh dữ liệu mồ côi.
- Không cho phép xóa ban khi vẫn còn thành viên đang thuộc ban đó.

## Nguồn dữ liệu bên ngoài

- Trang tin HUIT: `https://huit.edu.vn/tin-tuc`
- RSS Giáo dục VnExpress: `https://vnexpress.net/rss/giao-duc.rss`

Chức năng crawl tuân thủ thời gian chờ kết nối, xử lý lỗi mạng và lưu kết quả đã làm sạch vào `data/tin_tuc_api.json`.

## Tạo ứng dụng Windows

Chạy `build_exe.bat` bằng cách nhấp đúp hoặc từ PowerShell:

```powershell
.\build_exe.bat
```

Script cài dependencies trong `requirements.txt`, tạo bản chạy dạng thư mục bằng PyInstaller và chép các file JSON hiện có vào thư mục dữ liệu của bản đóng gói. Sau khi hoàn tất, chạy:

```text
dist\QuanLyCLB\QuanLyCLB.exe
```

Chép toàn bộ thư mục `dist\QuanLyCLB` sang máy khác (không chỉ chép riêng file `.exe`). Đặt thư mục ở nơi tài khoản Windows có quyền ghi để ứng dụng có thể cập nhật JSON và nhật ký.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

Hiện tại bộ kiểm thử có ít nhất 19 trường hợp cho khôi phục JSON, quản lý ban, hội phí, sự kiện, đăng ký/điểm danh, tài khoản, thành viên và thống kê.

## Cấu trúc mã nguồn

- `main.py`: khởi tạo dữ liệu và chạy màn hình đăng nhập.
- `ban_va_quyen.py`: lưu JSON, tài khoản, phân quyền, ban và hội phí.
- `thanh_vien.py`: hồ sơ thành viên và giao diện chính.
- `su_kien.py`: sự kiện, đăng ký, điểm danh và lấy tin.
- `Bao_cao_Thong_ke.py`: thống kê, nhập/xuất và biểu đồ.
- `data\`: dữ liệu JSON, backup và nhật ký được tạo khi chạy.
