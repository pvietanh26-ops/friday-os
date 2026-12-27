# Cài đặt|Từ máy trống đến câu trả lời đầu tiên

## cai-tren-may|Cài Friday trên máy tính|Dễ nhất là nhờ chính AI cài giúp. Bạn chỉ dán một câu.|2
### [1.0] Cách dễ nhất: nhờ AI cài giúp
::: flow
**Cài công cụ**|Claude Code nếu dùng Claude, Codex nếu dùng ChatGPT. Một trong hai là đủ.
**Đăng nhập**|Bằng tài khoản trả phí của bạn.
**Dán câu dưới**|Rồi ngồi chờ AI cài.
**Mở Friday**|Tại localhost:7777.
:::
```
Cài FRIDAY OS trên máy này giúp tôi từ https://github.com/pvietanh26-ops/friday-os
Làm đúng phần "Cài đặt" trong tệp .github/README.md của kho đó. Không dùng Docker.
Cài xong thì mở http://localhost:7777 và báo tôi bước tiếp theo.
```
> MẸO: Vướng ở đâu, chụp màn hình lỗi dán vào Claude Code hoặc Codex, nhắn "sửa giúp tôi lỗi này".
### Tự cài trên Windows
Mở PowerShell, chạy lần lượt. Chưa có Git thì chạy `winget install Git.Git` trước, rồi mở lại PowerShell.
```
cd $HOME
git clone https://github.com/pvietanh26-ops/friday-os.git friday
cd friday
powershell -ExecutionPolicy Bypass -File install.ps1
```
### Tự cài trên Mac hoặc Linux
```
cd ~
git clone https://github.com/pvietanh26-ops/friday-os.git friday
cd friday
chmod +x install.sh && ./install.sh
```
> LƯU Ý: Trên Mac, đừng đặt thư mục Friday trong Desktop hay Documents. macOS chặn chương trình chạy nền đọc hai chỗ đó.

## mo-lan-dau|Mở lần đầu|Bốn bước, rồi nhắn câu đầu tiên.|1
### [1.2] Mở Friday ở đâu?
Vào [http://localhost:7777](http://localhost:7777). Cài trên VPS thì mở link của VPS.
::: flow
**Cá nhân hóa**|Điền tên, chọn giao diện.
**Tạo tài khoản**|Mật khẩu từ 8 ký tự.
**Kết nối AI**|Bấm Kết nối Claude hoặc đăng nhập ChatGPT. Có mã thì dán vào.
**Nhắn thử**|Thẻ hiện "Đã kết nối" là xong.
:::
Chưa kết nối AI ngay cũng được. Sau này vào **Hệ thống → Models**.
> LƯU Ý: Máy cá nhân có thể bỏ trống mật khẩu. VPS thì bắt buộc đặt, và nên bật [xác thực 2 lớp](#/tai-khoan) ngay.
@noi Đọc tệp báo giá này rồi viết tin trả lời khách.

## cai-vps|Cài Friday lên VPS|Tắt máy đi ngủ, Friday vẫn làm việc.|2
### [1.3] Cài lên VPS Hostinger thế nào?
::: flow
**Thuê VPS**|Chạy Ubuntu. Lấy IP và mật khẩu root trong hPanel.
**Mở Terminal**|Ngay trong hPanel.
**Chạy lệnh cài**|Dùng lệnh của Mac hoặc Linux.
**Tạo tài khoản**|Làm ngay khi cài xong.
**Kết nối AI**|Hệ thống → Models.
:::
Lệnh cài ở mục [Tự cài trên Mac hoặc Linux](#/cai-tren-may/tu-cai-tren-mac-hoac-linux). Không quen dòng lệnh thì nhờ Claude Code trên máy bạn làm hộ.
> RỦI RO: Vừa cài xong, ai mở link trước thì người đó tạo được tài khoản quản trị. Đừng để trống tài khoản, dù chỉ vài phút.

> LƯU Ý: Đừng cài bằng Docker hay Docker Manager. Cách đó hiện chưa cài ra bản Friday.

## ten-mien|Tên miền và HTTPS|Địa chỉ dễ nhớ, và dùng được micro.|1
### [1.5] Có cần mua tên miền không?
::: chon
Bạn đã có tên miền riêng chưa?
Chưa có|Dùng tên miễn phí của Hostinger, dạng `srv1234567.hstgr.cloud`, xem ở hPanel, mục VPS
Đã có|Gắn vào theo ba bước bên dưới
:::
Nên có HTTPS, vì trình duyệt **chỉ cho dùng micro trên địa chỉ https**.
### Gắn tên miền riêng
::: flow
**Tạo bản ghi A**|Ở nơi mua tên miền, trỏ về IP của VPS.
**Đợi trỏ đúng**|Chưa đúng thì đừng xin SSL.
**Bật HTTPS**|Nhờ Claude Code thiết lập trên VPS.
:::
> LƯU Ý: Xin SSL liên tục khi tên miền chưa trỏ đúng sẽ bị tạm chặn vì thử quá nhiều lần.
