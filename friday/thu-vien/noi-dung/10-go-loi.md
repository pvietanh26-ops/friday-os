# Gỡ lỗi|Tìm theo đúng triệu chứng bạn đang gặp

## khong-vao-duoc|Không mở được, không đăng nhập được|Trang không lên, bị đẩy ra, hoặc bị khóa tạm.|4
### [4.8] Không mở được trang Friday
Thử lần lượt:
1. **Khởi động lại Friday**, xem [Tắt và bật lại](#/cap-nhat).
2. **Tải lại trang** bằng Ctrl+Shift+R (Mac: Cmd+Shift+R).
3. **Cổng 7777 đang bị giữ:** tắt hẳn tiến trình cũ rồi bật lại. Đã đổi `JAVIS_PORT` thì mở đúng cổng mới.
4. **Báo 403 "host không được phép":** đặt mật khẩu, hoặc khai báo tên miền trong Cài đặt.
5. **Bản Docker trên Hostinger không tải được:** kiểm tra gói phần mềm trên GitHub có đang để công khai không, rồi Deploy lại.
### [4.9] Đăng nhập đúng mà vẫn bị đẩy ra

| Bạn thấy | Làm gì |
|---|---|
| "Quá nhiều lần sai" | Đợi khoảng 5 phút, hoặc khởi động lại Friday |
| Nhập đúng vẫn quay về màn đăng nhập | Thường do bật `JAVIS_SECURE_COOKIE` khi vào bằng http. Xóa dòng đó rồi khởi động lại |
| Máy khác đòi đăng nhập lại sau khi đổi mật khẩu | Bình thường. Dùng mật khẩu mới |
@doc 17-khac-phuc-su-co.md|Khắc phục sự cố

## khong-tra-loi|Friday không trả lời, model báo lỗi|Mất đăng nhập, hết lượt, hoặc khởi động quá lâu.|4
### [4.10] Báo chưa đăng nhập Claude
1. Mở **Hệ thống → Models**, tìm thẻ Claude Code đang báo chưa kết nối.
2. Bấm **Kết nối Claude**, đăng nhập, có mã thì dán vào.
3. Thấy **Đã kết nối** là xong. Vẫn im thì khởi động lại Friday và tải lại trang.
### [4.11] Model báo lỗi hoặc hết hạn mức

| Lỗi | Làm gì |
|---|---|
| Lượt quá dài | Hỏi ngắn hơn, hoặc bật mức Tối ưu ở trang Mức dùng |
| Gọi quá dày | Chờ một lát rồi hỏi lại |
| Hết hạn mức | Chờ tới giờ mở lại, hoặc đổi sang hãng khác ở trang Models |
| Sai khóa, sai tên model | Sửa ở trang Models |

Lỗi tạm thời thì Friday tự thử lại. Hay bị hết lượt thì xem [cách tiết kiệm token](#/muc-dung).
### [4.13] "Claude Code không khởi động xong trong thời gian cho phép"
Phần lớn là do **một kết nối bị hỏng hoặc hết phiên**. Claude phải nối xong mọi nguồn mới bắt đầu, nên một nguồn hỏng làm cả lượt phải chờ.
1. Mở **Kết nối → Ứng dụng**, bấm **Kiểm tra** để tìm nguồn đang đỏ.
2. Kết nối lại nguồn đó, hoặc tắt đi.
3. Gửi lại tin nhắn.

Thông báo có nhắc tới đăng nhập hoặc mạng thì đăng nhập lại ở trang Models.

## loi-ket-noi|Kết nối bị lỗi|Zalo, Pancake, Facebook không đọc hoặc không gửi được.|2
### [4.12] Kết nối bị lỗi thì làm sao?
Vào **Kết nối → Ứng dụng**, bấm **Kiểm tra** trên nguồn đang lỗi.

| Bạn thấy | Làm gì |
|---|---|
| Khóa chưa đúng hoặc chưa đủ quyền | Tạo lại khóa API bên dịch vụ rồi dán lại |
| Hết hạn đăng nhập | Bấm **Kết nối lại** |
| Đọc được nhưng không gửi được | Đang ở mức Chỉ đọc. Nâng quyền nếu bạn muốn |
| Friday nói không có số liệu | Nguồn đó chưa được nối |
@doc 09-mcp-va-so-lieu.md|Kết nối và số liệu

## nhat-ky|Xem nhật ký và báo lỗi|Lấy đúng thông tin để người khác giúp được bạn.|3
### [4.14] Xem nhật ký ở đâu?

| Cần xem | Ở đâu |
|---|---|
| Việc Friday tự chạy | Làm việc → Nhiệm vụ, phần Định kỳ, mục Nhật ký gần đây |
| Friday đã học gì | Bộ não → Tự học, Nhật ký học |
| Phiên bản đang dùng | Cài đặt → Cập nhật |
| Nhật ký kỹ thuật | Windows: `server\javis.log`. Linux: `journalctl -u javis -f` |
| Lỗi khi cập nhật | Tệp `update.log` trong thư mục trạng thái |
### [4.15] Báo lỗi hoặc góp ý cho Friday
1. **Lỗi và góp ý:** mở mục [Issues của kho Friday](https://github.com/pvietanh26-ops/friday-os/issues).
2. **Lỗ hổng bảo mật:** đừng đăng công khai. Báo riêng qua mục Security của kho.

Gửi kèm phiên bản, cách cài, các bước gây lỗi và nguyên văn câu báo lỗi.
> LƯU Ý: Che mật khẩu, khóa API và thông tin khách trong ảnh chụp trước khi gửi.
