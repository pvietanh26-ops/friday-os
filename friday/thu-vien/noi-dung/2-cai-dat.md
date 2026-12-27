# Cài đặt|Từ máy trống đến câu trả lời đầu tiên

## cai-tren-may|Cài Friday trên máy tính|Cách dễ nhất là nhờ chính AI cài giúp bạn.|10
### [1.0] Cách dễ nhất: nhờ AI cài giúp
1. Cài **Claude Code** (nếu bạn dùng Claude) hoặc **Codex** (nếu dùng ChatGPT). Chỉ cần một trong hai.
2. Mở lên và đăng nhập bằng tài khoản trả phí của bạn.
3. Dán câu dưới đây vào rồi chờ AI cài.

```
Cài FRIDAY OS trên máy này giúp tôi từ https://github.com/pvietanh26-ops/friday-os
Làm đúng phần "Cài đặt" trong tệp .github/README.md của kho đó. Không dùng Docker.
Cài xong thì mở http://localhost:7777 và báo tôi bước tiếp theo.
```

> MẸO: Vướng bước nào, chụp màn hình lỗi, dán vào Claude Code hoặc Codex và nhắn "sửa giúp tôi lỗi này".
### Tự cài trên Windows
Mở PowerShell và chạy lần lượt. Máy chưa có Git thì chạy `winget install Git.Git` trước, rồi mở lại PowerShell.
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
### Xem video
Các video này quay trên bản Javis OS gốc. Thao tác giống nhau, riêng **địa chỉ kho để cài** thì dùng địa chỉ Friday ở trên.
@video dfFvuOWyTj4|Bài 02: Cài Claude Code và Codex

## mo-lan-dau|Mở lần đầu và đăng nhập|Tạo tài khoản, kết nối bộ não AI, rồi nhắn câu đầu tiên.|5
### [1.2] Mở Friday ở đâu?
1. Mở trình duyệt, vào [http://localhost:7777](http://localhost:7777). Nếu cài trên VPS thì mở đường link của VPS.
2. Friday dẫn bạn qua bốn bước: cá nhân hóa, tạo tài khoản, kết nối AI, hoàn tất. Mật khẩu cần **ít nhất 8 ký tự**.
3. Ở bước kết nối AI, bấm **Kết nối Claude** hoặc đăng nhập ChatGPT, làm theo trang đăng nhập mở ra. Có mã thì dán mã vào.
4. Thẻ hiện **Đã kết nối** là xong. Bạn nhắn thử một câu.

Bỏ qua bước kết nối AI cũng được, sau này vào **Hệ thống → Models** để nối.
> LƯU Ý: Trên máy cá nhân, bạn có thể bỏ trống mật khẩu. Trên VPS thì bắt buộc đặt, và nên bật [xác thực 2 lớp](#/tai-khoan) ngay.
@noi Đọc tệp báo giá này rồi viết tin trả lời khách.
@video bWWCnuUOQao|Bài 03: Tạo tài khoản và mật khẩu
@doc 01-bat-dau-thiet-lap.md|Bắt đầu và thiết lập

## cai-vps|Cài Friday lên VPS|Để Friday chạy ngày đêm, kể cả khi bạn tắt máy tính.|10
### [1.3] Cài lên VPS Hostinger thế nào?
1. Thuê VPS chạy Ubuntu, lấy địa chỉ IP và mật khẩu root trong hPanel.
2. Mở mục **Terminal** của VPS trong hPanel. Không quen dòng lệnh thì nhờ Claude Code trên máy bạn làm hộ các bước sau.
3. Chạy các lệnh của phần [Mac hoặc Linux](#/cai-tren-may/tu-cai-tren-mac-hoac-linux).
4. Mở Friday và **tạo tài khoản quản trị ngay**.
5. Vào **Hệ thống → Models** để kết nối bộ não AI một lần.
> RỦI RO: Vừa cài xong, ai mở đường link trước sẽ tạo được tài khoản quản trị. Đừng để máy chủ trống tài khoản, dù chỉ vài phút.
### Vì sao không dùng nút Docker Manager của Hostinger?
Các tệp Docker có trong kho Friday tải về **bản Javis OS gốc**, không phải Friday. Bạn muốn dùng bản gốc thì cách đó rất nhanh: Docker Manager → Compose → Compose from URL, dán tệp `docker-compose.hostinger.yml` của kho Javis OS rồi bấm Deploy.
@video Lfn6DUi26bo|Bài 08: Cài lên VPS (bản Javis OS gốc)
@doc ../DEPLOY.md|Hướng dẫn triển khai máy chủ

## ten-mien|Tên miền và HTTPS|Có địa chỉ dễ nhớ, và dùng được micro trên trình duyệt.|4
### [1.5] Có cần mua tên miền không?
Trên Hostinger thì **không bắt buộc**. Mỗi VPS có sẵn một tên máy chủ miễn phí dạng `srv1234567.hstgr.cloud`, xem ở hPanel, mục VPS. Tên miền phụ như `friday.srv1234567.hstgr.cloud` cũng dùng được.

Bạn nên có HTTPS vì trình duyệt **chỉ cho dùng micro trên địa chỉ https**.
### Gắn tên miền riêng
1. Ở nơi mua tên miền, tạo bản ghi **A** trỏ về IP của VPS.
2. Đợi tên miền trỏ đúng, rồi mới xin chứng chỉ SSL.
3. Thiết lập HTTPS trên VPS theo tài liệu triển khai, hoặc nhờ Claude Code làm theo tài liệu đó.
> LƯU Ý: Đừng bấm xin SSL liên tục khi tên miền chưa trỏ đúng, bạn sẽ bị tạm chặn vì thử quá nhiều lần.

Nút bật SSL trong **Cài đặt → Chung → Tên miền & SSL** chỉ chạy với bản cài bằng Docker.
@video GS-Q8ci1Srk|Bài 07: Lấy tên miền miễn phí trên Hostinger
@video m-HCzyapN2c|Bài 09: Cài tên miền để truy cập nhanh
@video L3Usp6Q0QpE|Bài 10: Gắn tên miền riêng
@doc 15-thuong-hieu-ten-mien.md|Thương hiệu và tên miền
