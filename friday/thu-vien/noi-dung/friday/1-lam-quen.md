# Làm quen|Friday là gì, tốn bao nhiêu, nên chạy ở đâu

## friday-la-gi|Friday là gì, làm được gì|Một đội trợ lý AI ngay trên máy của bạn. Bạn giao việc bằng tiếng Việt, đội làm rồi báo lại.|1
### [2.0] Friday là gì, làm được những việc gì?
::: vaora
vao|Bạn gõ hoặc nói việc cần làm
vao|Tài liệu của bạn
vao|Số liệu từ công cụ đã nối
giua|Friday|Đọc bộ não, chọn trợ lý, làm việc
ra|Bài đăng, kịch bản, email
ra|Báo cáo số liệu
ra|Nhắc hẹn, việc lặp lại
ra|Tin trả lời khách
:::
Khung chat thường thì hỏi xong là quên. Friday có **trí nhớ lâu dài**, càng dùng càng hiểu việc của bạn.
@noi Tóm tắt những việc cần làm hôm nay.
### Về bản chất, Friday có ba thứ
::: cards
**1. Bộ não**|Tài liệu về bạn, sản phẩm, khách hàng. Giống như nấu ăn, đủ nguyên liệu trên bàn rồi mới bật bếp.
**2. Đội trợ lý**|Mỗi trợ lý một việc: soạn bài, trả lời khách, tổng hợp số liệu.
**3. Lịch làm việc**|Đặt giờ một lần. Đến giờ Friday tự làm.
:::

## chi-phi|Chi phí|Phần mềm miễn phí. Bạn chỉ trả tiền AI, và tiền máy chủ nếu thuê.|1
### [0.8] Friday có miễn phí không?

| Khoản | Ai cần | Bao nhiêu |
|---|---|---|
| Phần mềm Friday | Mọi người | **Miễn phí** |
| Gói AI hoặc khóa API | Mọi người | Trả thẳng cho hãng AI |
| Máy chủ (VPS) | Ai muốn chạy ngày đêm | Trả nhà cung cấp máy chủ |

Friday theo [giấy phép MIT](https://github.com/pvietanh26-ops/friday-os/blob/friday/LICENSE): được dùng, sửa, chia sẻ, kể cả để kinh doanh, miễn là giữ nguyên tệp giấy phép.
### [0.7] Cần mua gói AI nào?
::: chon
Bạn đang có gói AI trả phí nào chưa?
Chưa có|Mua gói Claude 20 USD mỗi tháng tại [claude.ai](https://claude.ai). Bắt đầu thế là đủ
Có Claude hoặc ChatGPT|Dùng luôn, không cần mua thêm
Có Gemini|Dùng được, nhưng khó hơn. Xem mục dưới
:::
### [0.21] Có gói Gemini trả phí thì dùng được không?
Được, qua **Antigravity CLI** của Google, và phải tự gõ lệnh để đăng nhập. Người mới nên bắt đầu với Claude hoặc ChatGPT.
> RỦI RO: Google không hỗ trợ gọi Antigravity từ ứng dụng khác, và đã có người bị khóa tài khoản. Đừng dùng tài khoản Google chính. Muốn chắc thì dùng khóa API Gemini.

## chuan-bi|Chuẩn bị trước khi cài|Bốn thứ, có đủ rồi hãy bắt đầu.|1
### [0.6] Cần chuẩn bị những gì?

| | Cần có | Ghi chú |
|---|---|---|
| 1 | Máy tính có mạng ổn định | Windows, Mac hoặc Linux |
| 2 | Tài khoản Claude hoặc ChatGPT trả phí | Có cả hai càng tốt, hết lượt bên này còn bên kia |
| 3 | Vài tài liệu của bạn | Bài viết, thông tin sản phẩm. Tệp .md là tốt nhất |
| 4 | Hai buổi tối | Vừa cài vừa thực hành |
### [1.1] Máy cần cấu hình gì?
- Windows 10/11, Mac hoặc Linux.
- Python 3.12 trở lên và Node.js bản LTS. Bộ cài tự lo hai thứ này.

## may-hay-vps|Máy tính hay VPS|Mới bắt đầu thì cài trên máy tính. Cần chạy ngày đêm thì thuê VPS.|1
### [1.9] Nên cài ở đâu?
::: canh ngay-dem
Ban ngày|Cài ở đâu Friday cũng chạy.
Ban đêm|Bạn tắt máy tính, Friday trên máy đó nghỉ theo. VPS vẫn bật.
Khách nhắn lúc 2 giờ|Friday trên VPS trả lời được.
:::
VPS là một máy tính thuê trên mạng, luôn bật.
::: chon
Tắt máy tính rồi, bạn có cần Friday chạy tiếp không?
Không cần|Cài trên máy tính của bạn
Có cần|Thuê VPS
Chưa rõ|Cài trên máy tính trước, quen tay rồi chuyển sau
:::

| | Máy tính của bạn | VPS |
|---|---|---|
| Khi tắt máy tính | Friday nghỉ | Friday vẫn chạy |
| Vào từ điện thoại | Phải thiết lập thêm | Mở link là vào |
| Mở ứng dụng trên máy bạn | Được | Không |
| Chi phí thêm | Không | Tiền thuê hằng tháng |

Dùng cả hai cũng được. Bật [sao lưu GitHub](#/sao-luu) ở hai nơi, dữ liệu tự khớp.
### [1.4] Mua VPS Hostinger thì chọn gói nào?

| Mục | Chọn |
|---|---|
| Gói | Rẻ nhất của dòng VPS, đủ để bắt đầu |
| Hệ điều hành | Ubuntu bản mới nhất |
| Gói backup | Không cần, bạn sao lưu lên GitHub miễn phí |
| Mục khác | Để mặc định |
