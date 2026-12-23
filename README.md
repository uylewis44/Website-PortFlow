# PortFlow Demo

Frontend demo và backend REST cho nền tảng Portfolio/Freelancer.

## Chạy demo

Chạy backend để phục vụ cả frontend và API:

```powershell
python backend.py
```

Sau đó mở:

```text
http://127.0.0.1:8080
```

## API chính

- `GET /api/health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/profile` (hồ sơ của tài khoản đang đăng nhập)
- `PUT /api/profile` (cập nhật hồ sơ theo quyền)
- `POST /api/profile/password` (Khách hàng/Freelancer đổi mật khẩu)
- `GET /api/portfolios?category=all|UI/UX|Branding|3D|Video|Illustration`
- `GET /api/freelancers?search=...`
- `GET /api/freelancers/{id}` (hồ sơ công khai và Portfolio public của Freelancer)
- `GET /api/tasks` (Freelancer đã đăng nhập)
- `GET /api/customer/projects` (Khách hàng đã đăng nhập, chỉ dự án của tài khoản)
- `PUT /api/tasks/{id}/status` (Freelancer đã đăng nhập)
- `POST /api/requests`
- `GET /api/notifications`
- `POST /api/payments/simulate`
- `GET /api/admin/{overview|users|portfolios|projects|disputes|payouts}` (quản trị viên)
- `PUT /api/admin/users/{id}/status`
- `PUT /api/admin/portfolios/{id}/visibility`
- `PUT /api/admin/projects/{id}/status`
- `PUT /api/admin/disputes/{id}/status`
- `PUT /api/admin/payouts/{id}/status`

SQLite database được tạo tại `portflow.db` khi khởi động lần đầu.

Schema đầy đủ được mô tả trong `schema.sql`, bao gồm tài khoản, hồ sơ liên hệ và
thanh toán, ví, freelancer,
portfolio/media, yêu cầu, chat, báo giá/hợp đồng, dự án/milestone/task/draft,
feedback, escrow, hóa đơn/giao dịch/payout, đánh giá/tranh chấp, notification,
audit log, báo cáo và cấu hình hệ thống.

Kiểm tra trạng thái cơ sở dữ liệu:

```text
GET http://127.0.0.1:8080/api/db/status
```

Backend demo dùng PBKDF2 để mã hóa mật khẩu và token HMAC. Chưa sử dụng cổng thanh toán thật; endpoint thanh toán chỉ mô phỏng luồng.

## Cấu hình môi trường

Không có mật khẩu mặc định trong mã nguồn. Đặt các biến sau trước lần chạy
đầu tiên nếu cần tạo tài khoản demo:

- `PORTFLOW_ADMIN_SEED_PASSWORD`: mật khẩu dùng để khởi tạo hai tài khoản quản trị.
- `PORTFLOW_DEMO_CUSTOMER_PASSWORD`: mật khẩu để khởi tạo tài khoản khách hàng demo.
- `JWT_SECRET`: khóa ký token ổn định giữa các lần khởi động. Nếu bỏ trống,
  backend tự tạo khóa mới và các phiên đăng nhập cũ sẽ hết hiệu lực khi khởi động lại.

Ví dụ PowerShell (thay các giá trị trong dấu ngoặc bằng giá trị riêng của bạn):

```powershell
$env:PORTFLOW_ADMIN_SEED_PASSWORD = "<your-admin-password>"
$env:PORTFLOW_DEMO_CUSTOMER_PASSWORD = "<your-customer-password>"
$env:JWT_SECRET = "<your-random-signing-key>"
python backend.py
```

Tài khoản công khai chỉ được đăng ký với vai trò `customer` hoặc `freelancer`.
Vai trò `admin` không thể tạo qua form/API đăng ký công khai.

Trang Quản trị cho phép xem tổng quan, quản lý trạng thái tài khoản, ẩn/hiện
Portfolio, cập nhật trạng thái dự án và xử lý tranh chấp/yêu cầu rút tiền.
Khách vãng lai chỉ xem Portfolio công khai; tab Dự án yêu cầu đăng nhập.
Trong tab Dự án, Khách hàng chỉ xem tiến độ dự án đã ký hợp đồng của mình;
Freelancer tiếp tục dùng bảng Kanban để quản lý công việc.
Khách hàng và Freelancer có thể cập nhật hồ sơ, liên hệ, ngân hàng/ví điện tử
và đổi mật khẩu; Freelancer có thêm lĩnh vực chuyên môn và các liên kết mạng xã
hội. Quản trị viên chỉ có thể cập nhật họ tên và email. Thông tin ngân hàng/ví
trong demo chưa kết nối dịch vụ thanh toán thực.
Khách truy cập có thể mở hồ sơ công khai của Freelancer từ danh sách Freelancer;
trang này chỉ hiển thị các Portfolio có trạng thái công khai.
