# Chatbot cho khách|Bot trả lời thay bạn, và cách bạn giữ quyền kiểm soát

## tao-chatbot|Tạo chatbot trả lời khách|Một bộ não riêng, một trợ lý riêng, một token riêng.|5
### [3.7] Tạo chatbot trên Zalo hoặc Telegram thế nào?
1. **Tạo một bộ não riêng** cho bot. Chỉ bỏ vào đó tài liệu người ngoài được xem, vì bot chỉ biết những gì ở đây.
2. **Tạo một trợ lý** trong bộ não đó. Viết vai trò và chỉ dẫn như dặn người mới nhận việc. Phần này quyết định phần lớn chất lượng bot.
3. **Lấy token riêng:** Telegram qua @BotFather, Zalo qua Zalo Bot Manager. Đừng dùng lại token bot chính của bạn.
4. **Tạo bot** ở **Làm việc → Chatbot**, thẻ **Bot**. Bot mới luôn ở trạng thái tắt.
5. **Nhắn thử vài câu như khách thật**, ổn rồi mới bật.
> MẸO: Một câu trong tệp lọt ra ngoài mà bạn thấy phiền, thì tệp đó không nên nằm trong bộ não của bot.
### [3.10] Cho bot đọc tài liệu, Google Docs, Google Sheets
Cách chắc nhất là đưa nội dung vào bộ não của bot dưới dạng tệp .md, có tiêu đề rõ như "Giá bán lẻ", "Đổi trả", "Giao hàng".
- Viết đúng chính tả và đủ dấu.
- Khách hay gọi khác tài liệu, ví dụ "đổi trả" thay cho "hoàn trả", thì ghi thêm cách gọi đó vào đoạn tương ứng.
- Bot hay trả lời thiếu thì nâng lên mức **Đọc tài liệu** để bot tự tìm.
- Xem danh sách câu bot chưa trả lời được. Đó chính là tài liệu bạn cần bổ sung.
### Bot có bốn mức quyền

| Mức | Bot làm được |
|---|---|
| **Chỉ đọc** (mặc định) | Đọc tài liệu rồi trả lời |
| **Đọc tài liệu** | Tự tìm và mở thêm tài liệu trong bộ não của nó |
| **Được ghi** | Ghi tệp trong bộ não của nó, tra dữ liệu đã nối |
| **Toàn quyền** | Như kênh của chính bạn. Chỉ dùng khi không có người lạ nhắn được |
@doc 25-chatbot.md|Chatbot

## day-bot|Dạy bot nói đúng lúc|Trong nhóm chat, bot cần biết khi nào nên im.|4
### [3.8] Bộ phán xử là gì?
Đó là phần đọc ngữ cảnh trong nhóm để quyết định bot **nên nói hay nên im**. Nó không viết câu trả lời.
- **Bật:** sửa bot, tới phần chọn khi nào bot lên tiếng trong nhóm, chọn **Tự đánh giá**.
- **Mỗi nhóm có ngưỡng riêng.** Bot im nhầm thì ngưỡng hạ xuống, chen nhầm thì nâng lên.
- **Xem lý do** từng lần nói hay im: menu ba chấm trên thẻ bot, mục **Bộ phán xử**.
### [3.9] Dạy bot nói và im đúng lúc thế nào?
1. Mở mục Bộ phán xử, bấm **Đúng** hoặc **Sai** ở từng dòng. "Sai" nghĩa là bot đáng lẽ phải làm ngược lại. Có tác dụng ngay ở tin kế tiếp.
2. Bot cũng tự học từ phản ứng của người trong nhóm, và tự soát lại khi đủ dữ liệu. Các thay đổi này có nhật ký và hoàn tác được.
> LƯU Ý: Nút **Quên hết** xóa toàn bộ những gì bot đã học và không hoàn tác được.
@doc 25-chatbot.md|Chatbot

## hom-thu|Hòm thư khách|Mọi tin của khách về một chỗ. Bạn chen vào bất cứ lúc nào.|3
### [3.11] Hòm thư bot dùng thế nào?
Mở **Làm việc → Chatbot**, thẻ **Hòm thư bot**. Tin khách nhắn cho các bot đều nằm ở đây.
- **Tự động / Tôi trả lời:** gạt sang "Tôi trả lời" thì bot im ở cuộc đó. Gạt lại thì bot làm tiếp.
- **Gợi ý câu trả lời:** bot soạn nháp, bạn sửa rồi gửi.
- **Lọc** theo bot, chưa đọc, cần trả lời, nhóm hoặc chat riêng.

Muốn Zalo cá nhân vào hòm thư thì bật **Ghi hội thoại**, mặc định đang tắt. Trả lời từ đây là gửi dưới tên bạn.
@doc 28-hoi-thoai-khach.md|Hội thoại khách
