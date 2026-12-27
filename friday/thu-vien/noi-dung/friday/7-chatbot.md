# Chatbot cho khách|Bot trả lời thay bạn, còn bạn vẫn cầm lái

## tao-chatbot|Tạo chatbot trả lời khách|Bot giống nhân viên mới: dặn kỹ thì làm tốt.|2
### Bot trả lời khách thế nào?
::: canh chatbot
Khách hỏi|Trên Zalo hoặc Telegram.
Bot tra bộ não|Chỉ tra bộ não riêng của bot.
Bot trả lời|Có trong tài liệu thì trả lời ngay.
Khách muốn mua nhiều|Việc này cần người quyết.
Bạn vào thay|Mở [hòm thư khách](#/hom-thu) và tự trả lời.
:::
### [3.7] Tạo chatbot trên Zalo hoặc Telegram thế nào?
::: flow
**Bộ não riêng**|Chỉ bỏ vào thứ người ngoài được xem.
**Trợ lý**|Viết vai trò, chỉ dẫn như dặn người mới nhận việc.
**Token riêng**|Telegram: @BotFather. Zalo: Zalo Bot Manager.
**Tạo bot**|Làm việc → Chatbot, thẻ Bot.
**Thử rồi bật**|Nhắn vài câu như khách thật.
:::
> RỦI RO: Bot biết gì thì khách hỏi ra được cái đó. Tệp nào lọt ra ngoài mà bạn thấy phiền thì đừng bỏ vào bộ não của bot.
### [3.10] Cho bot đọc tài liệu, Google Docs, Google Sheets
Chép nội dung thành tệp .md rồi bỏ vào bộ não của bot. Đó là cách chắc nhất.

| Bot trả lời chưa tốt vì | Sửa |
|---|---|
| Khách gọi tên khác tài liệu | Ghi thêm cách gọi đó vào đoạn tương ứng |
| Trả lời thiếu ý | Nâng lên mức **Đọc tài liệu** |
| Không biết trả lời | Xem danh sách câu chưa trả lời được, bổ sung tài liệu |

Mỗi phần nên có tiêu đề rõ như "Giá bán lẻ", "Đổi trả", "Giao hàng".
### Bot có bốn mức quyền

| Mức | Trả lời | Tự tìm tài liệu | Ghi tệp, tra dữ liệu | Như kênh của bạn |
|---|---|---|---|---|
| **Chỉ đọc** (mặc định) | Có | Không | Không | Không |
| **Đọc tài liệu** | Có | Có | Không | Không |
| **Được ghi** | Có | Có | Có | Không |
| **Toàn quyền** | Có | Có | Có | **Có** |

Người lạ nhắn được cho bot thì đừng để Toàn quyền.

## day-bot|Dạy bot nói đúng lúc|Trong nhóm, biết im cũng là một kỹ năng.|1
### [3.8] Bộ phán xử là gì?
Là phần quyết định bot **nên nói hay nên im** trong nhóm.
::: chon
Có tin mới trong nhóm, bot có nên trả lời?
Cần bot|Bot trả lời
Người ta nói chuyện với nhau|Bot im
:::
Bật bằng cách sửa bot, phần khi nào lên tiếng trong nhóm, chọn **Tự đánh giá**.
### [3.9] Dạy bot nói và im đúng lúc thế nào?
Menu ba chấm trên thẻ bot, mục **Bộ phán xử**, rồi chấm từng dòng:

| Bạn bấm | Nghĩa là |
|---|---|
| **Đúng** | Làm thế là phải |
| **Sai** | Đáng lẽ phải làm ngược lại |

Tin kế tiếp là có tác dụng. Bot cũng tự học từ phản ứng trong nhóm, và mỗi nhóm học riêng.
> LƯU Ý: Nút **Quên hết** xóa toàn bộ và không hoàn tác được.

## hom-thu|Hòm thư khách|Tin của khách về một chỗ. Lúc cần, bạn tự trả lời.|1
### [3.11] Hòm thư bot dùng thế nào?
Mở **Làm việc → Chatbot**, thẻ **Hòm thư bot**.

| Bạn muốn | Làm |
|---|---|
| Tự trả lời khách này | Gạt sang **Tôi trả lời**, bot sẽ im |
| Trả lại cho bot | Gạt về **Tự động** |
| Bot soạn nháp giúp | Bấm **Gợi ý câu trả lời** |
| Xem cả Zalo cá nhân | Bật **Ghi hội thoại** |

Trả lời Zalo cá nhân từ đây là gửi dưới tên bạn.
