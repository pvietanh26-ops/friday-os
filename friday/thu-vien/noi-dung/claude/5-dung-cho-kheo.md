# Dùng cho khéo|Nhớ lâu hơn, tốn ít hơn, ra kết quả tốt hơn

## bo-nho|Bộ nhớ: để Claude khỏi quên|Điều gì phải nhắc tới lần thứ hai thì ghi xuống.|3
### Mỗi cuộc trò chuyện là một ngày mới
@cau Claude giỏi, nhưng sáng nào cũng ==như ngày đầu đi làm==.
::: canh bo-nho
Hôm nay bạn dặn|"Báo giá làm tròn tới nghìn đồng."
Ngày mai|Cuộc trò chuyện mới, Claude không còn nhớ câu đó.
Ghi vào sổ|Bạn bảo Claude ghi vào `CLAUDE.md`.
Từ đó về sau|Sáng nào Claude cũng đọc sổ trước rồi mới làm.
:::
Muốn nó nhớ, bạn để sẵn sổ bàn giao. Có hai cuốn:

| | `CLAUDE.md` | Bộ nhớ tự động |
|---|---|---|
| Ai viết | Bạn | Claude |
| Ghi gì | Quy tắc, bối cảnh | Điều Claude rút ra khi bạn sửa nó |
| Nằm ở đâu | Trong thư mục việc | Trên máy bạn, mỗi dự án một chỗ |
| Đọc khi nào | Đầu mỗi cuộc | Đầu mỗi cuộc |
### Viết CLAUDE.md ngắn thôi
```
# Tôi là ai
[Nghề, sản phẩm, khách hàng, 3 dòng]

# Luôn làm
- Trả lời tiếng Việt, ngắn, đánh số.
- Kết quả lưu vào ket-qua/, tên tệp có ngày.

# Không làm
- Không sửa tệp trong dau-vao/.
- Không bịa số. Thiếu thì hỏi.
```
Giữ **dưới 200 dòng**. Dài quá thì vừa tốn, vừa dễ bị bỏ sót.
### Bảo nó nhớ
@noi Ghi vào CLAUDE.md: báo giá luôn làm tròn tới nghìn đồng và ghi rõ đã gồm thuế hay chưa.
Gõ `/memory` để xem, sửa, xóa những gì Claude đang nhớ.
### Thấy tệp AGENTS.md thì sao?
Đó là cuốn sổ tương tự, nhiều công cụ AI cùng đọc được. Nếu thư mục chỉ có `AGENTS.md`, Claude Code đọc nó thay cho `CLAUDE.md`.

## cua-so-ngu-canh|Cửa sổ ngữ cảnh: cái bàn làm việc|Bàn chật thì làm chậm và dễ nhầm. Dọn bàn đúng lúc.|3
### Cái bàn chứa những gì?
::: canh ban
Mở cuộc mới|Trên bàn có sẵn `CLAUDE.md` và bộ nhớ.
Đọc tệp|Mỗi tệp Claude đọc là thêm giấy trên bàn.
Nói chuyện dài|Câu của bạn, câu của Claude đều nằm lại. Bàn gần đầy, dễ quên ý đầu.
Dọn bàn|`/compact` thay chồng giấy cũ bằng một bản tóm tắt.
:::
### Bốn lệnh dọn bàn

| Lệnh | Giống như | Dùng khi |
|---|---|---|
| `/context` | Nhìn xem bàn còn trống bao nhiêu | Thấy Claude bắt đầu lẫn |
| `/compact` | Tóm tắt lại, cất giấy tờ cũ | Còn làm tiếp việc này |
| `/clear` | Dọn sạch bàn | Sang việc khác |
| `/resume` | Mở lại cái bàn hôm trước | Quay về việc dở |
### Nên dùng lệnh nào?
::: chon
Bạn sắp làm gì?
Sang việc khác hẳn|`/clear`
Làm tiếp, mà cuộc đã dài|`/compact giữ lại các quyết định và tên tệp`
Quay lại việc hôm qua|`/resume`
:::
> MẸO: Một việc, một cuộc trò chuyện. Trước khi dọn, nhờ Claude ghi việc đang dở vào một tệp.

## token|Token: tiền điện của AI|Hiểu tiền điện chạy vào đâu thì mới biết tắt đèn phòng nào.|3
### Token là gì?
Chữ được cắt thành mẩu nhỏ. Mỗi mẩu là một token. Đọc cũng tính, viết cũng tính.
@cau Mỗi lần bạn nhắn, ==cả cuộc trò chuyện được gửi lại==.
### Vì sao cuộc dài lại tốn?
::: canh token
Câu 1|Gửi 1 câu.
Câu 2|Gửi lại câu 1, thêm câu 2.
Câu 3, câu 4|Cuộc càng dài, phần gửi lại càng nhiều.
Có bộ đệm|Phần cũ không đổi được đọc lại với giá rẻ hơn nhiều.
Bộ đệm mất|Đổi model hoặc nghỉ quá lâu, phần cũ phải tính lại đủ giá.
:::
### Việc gì làm nguội bộ đệm?

| Việc | Bộ đệm |
|---|---|
| Đổi model giữa chừng | Mất, tính lại cả cuộc |
| Nghỉ hơn 1 giờ (dùng gói trả tháng) | Mất |
| `/compact` | Làm lại, nhưng cuộc ngắn đi |
| Đổi chế độ quyền | Còn |
| Gọi skill | Còn |
### Năm thói quen đỡ tốn
1. Chọn model **từ đầu**, đừng đổi giữa chừng.
2. Xong việc thì `/clear`.
3. Chỉ đúng tệp cần đọc, đừng bảo đọc cả thư mục.
4. Gom ý vào một lời nhắn đủ 5 phần, đỡ hỏi qua hỏi lại.
5. Gõ `/usage` để xem đã dùng bao nhiêu.

## chon-model|Chọn model và độ gắng sức|Việc nào người nấy. Đừng thuê kiến trúc sư đi quét sân.|2
### Bốn model, xem ngày 27/12/2026

| Model | Hợp với | Ví dụ |
|---|---|---|
| Haiku 5.5 | Việc đơn giản, nhiều lần | Phân loại thư, đổi định dạng |
| Sonnet 5.6 | Việc rõ ràng, vừa sức | Bài viết theo mẫu, tóm tắt |
| Opus 5.6 | Phần lớn việc cần suy nghĩ. Đang là mặc định | Báo cáo, làm web, lên kế hoạch |
| Fable 5.2 | Việc khó nhất, dài nhất | Dự án lớn, nhiều bước |
### Độ gắng sức (effort)
Cùng một model, cho nghĩ nhiều hay ít. Gõ `/effort` để chỉnh.
::: flow
**low**|Hỏi nhanh, bạn tự xem kỹ
**medium**|Việc hằng ngày. Mặc định
**high**|Cần chắc, có chỗ dễ sai
**xhigh, max**|Việc khó. Tốn hơn nhiều
:::
### Chọn theo ba câu
::: chon
Việc của bạn thế nào?
Không biết chọn gì|Để mặc định: Opus, medium
Kết quả nông, bỏ sót|Tăng effort trước, đổi model sau
Hay hết lượt|Việc nhẹ chuyển sang Sonnet, mở cuộc mới để đổi
:::
