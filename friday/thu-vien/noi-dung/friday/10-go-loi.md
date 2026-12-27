# Gỡ lỗi và hỗ trợ|Tìm theo đúng thứ bạn đang thấy trên màn hình

## khong-vao-duoc|Không vào được Friday|Trang không lên, hoặc đăng nhập rồi vẫn bị đẩy ra.|1
### [4.8] Không mở được trang Friday
Làm lần lượt, được ở bước nào thì dừng ở bước đó.
::: flow
**Khởi động lại**|Tắt Friday rồi bật lại.
**Tải lại trang**|Ctrl+Shift+R, Mac là Cmd+Shift+R.
**Kiểm tra cổng**|Cổng 7777 bị giữ thì khởi động lại máy.
**Báo lỗi 403**|Đặt mật khẩu, hoặc khai báo tên miền trong Cài đặt.
:::
Xem [cách tắt và bật lại](#/cap-nhat).
### [4.9] Đăng nhập đúng mà vẫn bị đẩy ra

| Bạn thấy | Làm gì |
|---|---|
| "Quá nhiều lần sai" | Đợi khoảng 5 phút |
| Nhập đúng vẫn quay về màn đăng nhập | Vào bằng https. Đang vào bằng http thì xóa dòng `SECURE_COOKIE` trong tệp .env, khởi động lại |
| Máy khác bị đăng xuất sau khi đổi mật khẩu | Bình thường. Dùng mật khẩu mới |

## khong-tra-loi|Friday không trả lời|Thường do ba thứ: mất đăng nhập, hết lượt, hoặc một kết nối hỏng.|1
### Tra theo câu báo lỗi
::: chon
Friday báo gì?
Chưa đăng nhập|Vào [Models đăng nhập lại](#/khong-tra-loi/bao-chua-dang-nhap-claude)
Hết hạn mức, gọi quá dày|[Chờ hoặc đổi hãng](#/khong-tra-loi/model-bao-loi-hoac-het-han-muc)
Không khởi động xong|[Tìm kết nối hỏng](#/khong-tra-loi/claude-code-khong-khoi-dong-xong)
:::
### [4.10] Báo chưa đăng nhập Claude
::: flow
**Mở**|Hệ thống → Models.
**Kết nối Claude**|Đăng nhập, có mã thì dán vào.
**Thấy "Đã kết nối"**|Vẫn im thì khởi động lại Friday.
:::
### [4.11] Model báo lỗi hoặc hết hạn mức

| Lỗi | Làm gì |
|---|---|
| Lượt quá dài | Hỏi ngắn hơn, hoặc bật [chế độ tiết kiệm](#/muc-dung) |
| Gọi quá dày | Chờ một lát |
| Hết hạn mức | Chờ giờ mở lại, hoặc đổi hãng ở trang Models |
| Sai khóa, sai tên model | Sửa ở trang Models |
### [4.13] Claude Code không khởi động xong
Phần lớn do **một kết nối bị hỏng**. Một mắt xích kẹt là cả dây phải chờ.
::: flow
**Kiểm tra**|Kết nối → Ứng dụng, bấm Kiểm tra, tìm nguồn đang đỏ.
**Nối lại hoặc tắt**|Đúng nguồn đó.
**Gửi lại tin**|Là chạy tiếp.
:::

## loi-ket-noi|Kết nối bị lỗi|Zalo, Pancake, Facebook không đọc hoặc không gửi được.|1
### [4.12] Kết nối bị lỗi thì làm sao?
Vào **Kết nối → Ứng dụng**, bấm **Kiểm tra** trên nguồn đang lỗi.

| Bạn thấy | Làm gì |
|---|---|
| Khóa chưa đúng, chưa đủ quyền | Tạo lại khóa API rồi dán lại |
| Hết hạn đăng nhập | Bấm **Kết nối lại** |
| Đọc được, không gửi được | Đang ở mức Chỉ đọc. Nâng quyền nếu bạn muốn |
| Friday nói không có số liệu | Nguồn đó chưa được nối |

## nhat-ky|Nhật ký và báo lỗi|Kể đúng bệnh thì mới bốc đúng thuốc.|1
### [4.14] Xem nhật ký ở đâu?

| Cần xem | Ở đâu |
|---|---|
| Việc Friday tự chạy | Làm việc → Nhiệm vụ, phần Định kỳ |
| Friday đã học gì | Bộ não → Tự học, Nhật ký học |
| Phiên bản đang dùng | Cài đặt → Cập nhật |
| Nhật ký kỹ thuật | Nhờ Claude Code: "đọc nhật ký Friday giúp tôi" |
### [4.15] Báo lỗi hoặc góp ý cho Friday

| Loại | Gửi ở đâu |
|---|---|
| Lỗi, góp ý | [Issues của kho Friday](https://github.com/pvietanh26-ops/friday-os/issues) |
| Lỗ hổng bảo mật | Báo riêng ở mục Security của kho, đừng đăng công khai |

Kèm bốn thứ: phiên bản, cách cài, các bước gây lỗi, nguyên văn câu báo lỗi.
> LƯU Ý: Che mật khẩu, khóa API và thông tin khách trong ảnh chụp trước khi gửi.

## cong-dong-friday|Cộng đồng Friday|Đi một mình cũng được. Có người đi cùng thì đỡ nản.|1
### Chọn cách đi của bạn

| | Tự học | F.R.I.D.A.Y Community |
|---|---|---|
| Phí | Miễn phí | Có phí |
| Cách học | Theo thư viện này | Học và thực hành cùng nhóm trong 6 tháng |
| Khi vướng | Báo ở [Issues](https://github.com/pvietanh26-ops/friday-os/issues) | Hỏi trong nhóm |

[Xem F.R.I.D.A.Y Community](https://vietanhmentor.com/friday-community/)
