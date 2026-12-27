# An toàn và vận hành|Giữ tài khoản, dữ liệu và phần mềm luôn ổn

## tai-khoan|Mật khẩu và xác thực 2 lớp|Đổi, lấy lại mật khẩu, và thêm một lớp khóa.|4
### [4.2] Bật xác thực 2 lớp thế nào?
1. Vào **Hệ thống → Tài khoản**, thẻ **Bảo mật**.
2. Quét mã QR bằng ứng dụng tạo mã trên điện thoại.
3. Nhập một mã vừa hiện ra để bật.

Nên bật ngay sau lần đăng nhập đầu, nhất là khi chạy trên VPS. Lộ mật khẩu thì người lạ vẫn thiếu mã trên điện thoại bạn. Cất kỹ mã khôi phục.
@video WzC6uNOp8-g|Bài 11: Bảo mật 2 lớp
### [4.0] Đổi mật khẩu
Vào **Hệ thống → Tài khoản**, nhập mật khẩu hiện tại và mật khẩu mới (ít nhất 8 ký tự), bấm **Đổi mật khẩu**. Các máy khác sẽ bị đăng xuất. Xác thực 2 lớp giữ nguyên.
### [4.1] Quên mật khẩu
Không lấy lại được từ trình duyệt, phải làm trên máy cài Friday:
- **Windows:** bấm đúp `reset-auth.bat` trong thư mục Friday. **Mac:** `reset-auth.command`. Khởi động lại Friday rồi đặt mật khẩu mới. Cách này xóa cả xác thực 2 lớp.
- **VPS:** sửa dòng `JAVIS_ADMIN_PASSWORD` trong tệp `.env` thành mật khẩu mới, rồi khởi động lại Friday.
- **Cách thủ công:** dừng Friday, xóa khối `auth` trong `settings.json` ở thư mục trạng thái, đặt `JAVIS_ADMIN_PASSWORD` rồi bật lại.
@doc 14-bao-mat-tai-khoan.md|Bảo mật tài khoản

## bao-mat|Dữ liệu của bạn có an toàn không|Dữ liệu nằm ở đâu, ai thấy được, và bạn cần làm gì.|5
### [4.3] Friday có an toàn, có lộ dữ liệu không?
**Dữ liệu nằm trên máy bạn.** Nhưng câu hỏi, kèm phần tài liệu cần cho câu đó, được gửi tới hãng AI bạn chọn. Thông tin mật của khách thì cân nhắc trước khi đưa vào.

Friday có toàn quyền trên máy cài nó, nên có nhiều lớp khóa:
- Mở ra Internet thì bắt buộc đăng nhập, có thêm xác thực 2 lớp.
- Sai mật khẩu nhiều lần thì bị khóa tạm.
- Chặn trang web lạ ra lệnh cho Friday.
- Khóa API và token được mã hóa khi lưu.
- Mỗi kết nối có [ba mức quyền](#/ket-noi).
> MẸO: Khi sao lưu, giữ cả hai tệp `settings.json` và `.secret_key`. Thiếu `.secret_key` thì phải nhập lại mọi khóa.
### [4.4] Chạy trên VPS cần làm gì cho an toàn?
1. Đặt sẵn `JAVIS_ADMIN_USER` và `JAVIS_ADMIN_PASSWORD` khi cài, để máy chủ không có lúc nào trống tài khoản.
2. Không đặt sẵn thì mở Friday tạo tài khoản ngay khi cài xong.
3. Bật xác thực 2 lớp.
4. Truy cập qua HTTPS. Đừng mở cổng 7777 ra ngoài.

Chạy ở nhà rồi mở ra ngoài bằng đường hầm thì đặt `JAVIS_REQUIRE_LOGIN=1` để bắt buộc đăng nhập.
### [4.7] Dùng gói thuê bao Claude, ChatGPT có bị khóa tài khoản không?
**Có rủi ro, và đã có người bị khóa.** Gói cá nhân dành cho nhu cầu dùng thông thường của một người. Chạy nền suốt ngày đêm, chạy trên VPS hay nhiều người dùng chung một tài khoản là những trường hợp dễ gặp vấn đề hơn.
- Đăng nhập AI ngay trong trang **Models** của Friday, không tự gõ lệnh đăng nhập trong terminal.
- Không chia một tài khoản cho nhiều người.
- Việc chạy nền nhiều, hoặc bot trả lời khách, thì nên dùng **khóa API**.
- Lỡ bị khóa thì gửi khiếu nại cho hãng và đổi model chính sang hãng khác.
@doc ../SECURITY.md|Chính sách bảo mật
@doc ../PRIVACY.md|Quyền riêng tư

## cap-nhat|Cập nhật, tắt và bật lại|Lên bản mới mà không mất dữ liệu.|3
### [1.6] Cập nhật bản mới thế nào?
Cách chắc nhất với Friday là chạy trong thư mục `friday`:
```
git pull
```
Sau đó chạy lại [lệnh cài](#/cai-tren-may) để thêm thư viện mới nếu có. Dữ liệu và cài đặt được giữ nguyên.

Bạn cũng có thể vào **Cài đặt → Cập nhật** và bấm **Cập nhật ngay**. Nút này lấy bản mới nhất của Javis OS rồi áp lại phần Friday, nên có thể là bản chưa được thử với Friday. Bản mới lỗi thì phần mềm tự quay về bản cũ.
### [1.10] Tắt Friday và bật lại thế nào?

| Máy | Tắt | Bật |
|---|---|---|
| Windows | `stop-javis.bat` | `start-javis.vbs` |
| Mac | Stop JAVIS OS.command | Start JAVIS OS.command |
| VPS cài trực tiếp | `sudo systemctl stop javis` | `sudo systemctl start javis` |

Giao diện hiện sai hoặc thiếu nút thì tải lại trang bằng Ctrl+Shift+R (Mac: Cmd+Shift+R) trước đã.
@doc 17-khac-phuc-su-co.md|Khắc phục sự cố

## sao-luu|Sao lưu và chuyển máy|Hỏng máy vẫn còn bộ não. Hai máy dùng chung một dữ liệu.|5
### [1.7] Sao lưu lên GitHub
**Được lưu:** kỹ năng, trợ lý, quy trình, Wiki, ghi chú, ký ức và một phần lịch sử trò chuyện. Chỉ tệp chữ. Ảnh, video, PDF không lên GitHub.
1. Tạo một kho GitHub ở chế độ **Private**. Bắt buộc, vì đây là dữ liệu riêng của bạn.
2. Tạo token loại **fine-grained**, chỉ chọn kho đó, quyền **Contents: Read and write**.
3. Trong Friday, vào **Bộ não → Tự học**, mục **Đồng bộ brain với GitHub**, dán link kho và token.
4. Bấm **Kiểm tra kết nối**, rồi **Đồng bộ ngay**. Bật **Tự động** để Friday tự sao lưu.
### [0.19] Sao lưu lên Google Drive được không?
Được, khi Friday chạy trên máy tính của bạn. Chép thư mục `brains` trong thư mục Friday lên Drive. Tệp nặng như ảnh, video cũng nên cất ở đây.
### [2.19] Đồng bộ bộ não giữa hai máy
Bật sao lưu GitHub ở **cả hai máy, trỏ về cùng một kho**. Hai bên tự khớp dữ liệu theo cả hai chiều. Hiện đồng bộ toàn bộ thư mục `brains`, chưa chọn riêng từng bộ não.
### [1.8] Chuyển sang máy mới hoặc VPS mới
- **Từ GitHub:** cài Friday ở máy mới, dán đúng kho và token cũ, bấm Đồng bộ ngay.
- **Chép tay:** chép thư mục `brains` từ máy cũ, thay vào máy mới.

Ở máy mới, bạn cần đăng nhập lại AI ở trang Models.
@doc 18-sao-luu-github.md|Sao lưu GitHub

## tuy-chinh|Đổi tên, logo và tệp cấu hình|Đặt thương hiệu của bạn, và khi nào cần sửa tệp .env.|3
### [4.5] Đổi tên và logo thế nào?
- **Tên hiển thị:** Tài khoản → Workspace, sửa rồi bấm Lưu.
- **Logo:** Cài đặt → Chung → Ảnh đại diện. Dùng ảnh vuông, dưới 5 MB.
- **Tên miền riêng:** xem [Tên miền và HTTPS](#/ten-mien).
### [4.6] Tệp .env là gì, sửa ở đâu?
Đó là tệp cấu hình ở thư mục gốc, quy định cổng chạy, ai được vào, dữ liệu nằm đâu. **Trên máy cá nhân gần như không cần đụng tới.**
1. Chép `env.example`, đổi tên bản chép thành `.env`.
2. Mở bằng Notepad, bỏ dấu `#` ở dòng muốn bật, điền giá trị rồi lưu.
3. Khởi động lại Friday.

Model, khóa API, tên miền và logo thì chỉnh trong ứng dụng, không để trong `.env`.
@doc 16-cau-hinh-env.md|Cấu hình .env
@doc 15-thuong-hieu-ten-mien.md|Thương hiệu và tên miền
