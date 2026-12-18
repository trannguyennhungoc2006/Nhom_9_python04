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
| Quản trị viên | `admin` | `Admin@123` |
| Sinh viên | `sinhvien` | `Sinhvien@123` |

Đổi mật khẩu mẫu trước khi sử dụng dữ liệu thật. Tài khoản đăng ký mới và mật khẩu mới yêu cầu tối thiểu 6 ký tự; mật khẩu được lưu bằng PBKDF2-HMAC-SHA256 với salt riêng. Tài khoản cũ dùng SHA-256 được nâng cấp khi đăng nhập thành công.

**Lưu ý với dữ liệu mẫu đang có trong thư mục `data/`:** tài khoản hiện tại là `admin` / `123456` và `sinhvien` / `123456`. Mật khẩu `Admin@123` và `Sinhvien@123` chỉ được tạo khi khởi động lần đầu mà chưa có tài khoản trong `tai_khoan.json`; chúng không tự thay đổi mật khẩu trong file dữ liệu đã tồn tại.

## Chức năng chính

- Quản lý thành viên, ban phụ trách, sự kiện, đăng ký/điểm danh và khoản thu hội phí.
- Admin quản lý vai trò và xóa tài khoản; hệ thống luôn giữ lại ít nhất một Admin và không cho tự thay đổi/xóa tài khoản đang đăng nhập.
- Dashboard Admin và Sinh viên dùng thanh điều hướng bên trái; trang chủ hiển thị số liệu tổng quan, hoạt động, sự kiện và hội phí theo quyền của từng vai trò. Khu vực quản lý Admin có Notebook nhiều tab.
- Tìm kiếm/lọc danh sách, phân quyền quản trị viên và sinh viên.
- Tài khoản sinh viên đăng ký kèm hồ sơ thành viên; hồ sơ được liên kết bằng mã thành viên và sinh viên chỉ sửa họ tên, email, số điện thoại của chính mình.
- Sinh viên xem lịch sự kiện, đăng ký sự kiện sắp diễn ra, xem điểm hoạt động/hội phí và hủy đăng ký trước ngày tổ chức. Sinh viên không thể xem danh sách đăng ký của người khác hoặc gọi các thao tác quản trị trong giao diện.
- Admin có thể gửi thông báo từ tab sự kiện; thông báo được lưu trong `thong_bao.json` và hiển thị trên dashboard Sinh viên.
- Admin tạo khoản thu với tên, nội dung, số tiền, ngày bắt đầu, hạn đóng và đối tượng thành viên; xem công nợ theo thành viên, tổng thu/còn phải thu và giao dịch online/offline.
- Khoản thu có thể gắn với sự kiện; mặc định áp dụng cho người đăng ký sự kiện, hoặc Admin chọn một nhóm đăng ký cụ thể. Sinh viên chỉ thấy khoản thu của sự kiện mình đăng ký; tên sự kiện được giữ trong hồ sơ và biên nhận.
- Online được giả lập tự động; offline tạo yêu cầu chờ Admin xác nhận hoặc từ chối. Sinh viên chỉ xem và thanh toán khoản của hồ sơ liên kết; biên nhận chỉ phát hành sau khi xác nhận thanh toán.
- Giao dịch hội phí được lưu trong `giao_dich_hoi_phi.json`, khoản thu trong `khoan_thu_hoi_phi.json`; dữ liệu phiếu cũ trong `hoi_phi.json` được chuyển đổi khi mở tab hội phí, không xóa file cũ.
- Thống kê thành viên tích cực, sự kiện đông người; xuất báo cáo CSV/JSON.
- Nhập danh sách thành viên từ CSV/JSON và sinh dữ liệu mẫu.
- Lấy tin từ website/RSS bên ngoài và lưu vào JSON.
- Sao lưu dữ liệu JSON trước khi ghi; Admin có thể chọn **Cài đặt hệ thống → Khôi phục dữ liệu JSON...** để phục hồi. Dữ liệu hiện tại được lưu thành bản sao lưu trước khi khôi phục.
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

Bộ kiểm thử có các tình huống online/offline, xác nhận/từ chối, gửi lại yêu cầu, chống thanh toán trùng, phân quyền, lưu sau khởi động lại và lỗi ghi JSON.

Hiện tại bộ kiểm thử có ít nhất 19 trường hợp cho khôi phục JSON, quản lý ban, hội phí, sự kiện, đăng ký/điểm danh, tài khoản, thành viên và thống kê.

## Cấu trúc mã nguồn

- `main.py`: khởi tạo dữ liệu và chạy màn hình đăng nhập.
- `ban_va_quyen.py`: lưu JSON, tài khoản, phân quyền, ban và hội phí.
- `thanh_vien.py`: hồ sơ thành viên và giao diện chính.
- `su_kien.py`: sự kiện, đăng ký, điểm danh và lấy tin.
- `Bao_cao_Thong_ke.py`: thống kê, nhập/xuất và biểu đồ.
- `data\`: dữ liệu JSON, backup và nhật ký được tạo khi chạy.

## Luồng demo sinh viên

Chọn quyền **Sinh viên** và chọn **Đăng ký sinh viên** để mở form tạo tài khoản/hồ sơ; tài khoản mới luôn có vai trò `SinhVien`. Sau khi đăng nhập, dùng thanh bên để mở **Thông tin cá nhân**, **Sự kiện**, **Lịch sử tham gia**, **Hội phí** hoặc **Bảng xếp hạng**. Tài khoản demo cũ `sinhvien` được liên kết với hồ sơ thành viên đầu tiên khi đăng nhập lần đầu sau cập nhật.

Phân tích yêu cầu, thiết kế lớp, dữ liệu và bộ kiểm thử được trình bày trong [BAO_CAO_DO_AN.md](BAO_CAO_DO_AN.md).
