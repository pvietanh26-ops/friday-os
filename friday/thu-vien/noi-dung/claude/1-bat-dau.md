# Bắt đầu|Cài một lần, hiểu đúng một điều, rồi mới học lệnh

## claude-lo-trinh|Học phần này thế nào|Mỗi bài vài phút. Đọc xong làm ngay một việc nhỏ, rồi mới sang bài sau.|2
### Đường đi gồm năm chặng
@cau Học AI giống học nấu ăn: ==đứng bếp mới biết nấu==.
::: chay
Chuẩn bị|Cài ứng dụng, tạo một thư mục để tập. Mất khoảng một buổi tối.
Hiểu|Biết Claude mạnh ở đâu, yếu ở đâu, và đụng được vào những gì trên máy.
Giao việc|Viết lời giao việc đủ ý, xem kết quả, sửa.
Đóng gói|Việc nào làm lại nhiều lần thì gói thành quy trình.
Tự chạy|Đặt lịch. Đến giờ Claude làm, bạn chỉ xem lại.
:::
### Bạn nên bắt đầu từ bài nào?
::: chon
Bạn đang cần gì nhất?
Chưa từng dùng Claude|[Chuẩn bị](#/claude-chuan-bi), rồi học lần lượt
Một trợ lý lo email, lịch, nhắc việc|[Claude Duet](#/duet-la-gi)
Làm việc với tệp trên máy, làm báo cáo, làm web|[Claude Code](#/claude-code-la-gi)
Đã dùng rồi nhưng hay hết lượt|[Token](#/token) và [chọn model](#/chon-model)
:::
### Học một bài thế nào cho vào?

| Bước | Làm gì | Mất bao lâu |
|---|---|---|
| 1. Đọc | Xem sơ đồ và bảng trước, chữ sau | 2 đến 4 phút |
| 2. Làm | Chép câu mẫu, thay bằng việc của bạn | 10 phút |
| 3. Sửa | Chưa ưng thì nói rõ chưa ưng chỗ nào | 5 phút |
| 4. Đánh dấu | Bấm "Đã học" cuối bài | 1 giây |

## claude-chuan-bi|Chuẩn bị|Ba thứ: một gói trả phí, ứng dụng trên máy, một thư mục để tập.|3
### Chọn gói nào?
::: chon
Bạn định dùng Claude làm gì?
Chỉ hỏi đáp cho biết|Gói miễn phí. Gói này không có Claude Code và Claude Duet
Làm việc hằng ngày, một người|**Pro**, 20 USD mỗi tháng. Bắt đầu ở đây
Dùng Pro mà tuần nào cũng hết lượt|**Max**, 100 USD mỗi tháng, gấp 5 lần Pro
Dùng nặng cả ngày|**Ultra**, 200 USD mỗi tháng
Cả nhóm cùng dùng|**Team**, từ 25 USD một người mỗi tháng
:::
Chat, Claude Code và Claude Duet **dùng chung một hạn mức**. Giá xem ngày 27/12/2026, trước khi mua bạn xem lại tại [claude.com/pricing](https://claude.com/pricing).
### Cài ứng dụng
1. Vào [claude.com/download](https://claude.com/download), tải bản cho Mac hoặc Windows.
2. Mở lên, đăng nhập đúng tài khoản đã mua gói.
3. Bấm vào thẻ **Code**. Thấy ô chọn thư mục là xong.
### Tạo thư mục để tập
Coi thư mục này là **mảnh vườn thử**. Trồng hỏng thì nhổ, vườn chính không sao.
```
tap-claude/
  dau-vao/     tài liệu bạn đưa Claude
  ket-qua/     thứ Claude làm ra
  ghi-chu/     điều bạn rút ra
```
> LƯU Ý: Đừng cho Claude tập trên thư mục khách hàng thật. Chép một bản sang đây rồi hãy làm.

## mot-tu-duy-ba-ky-nang|Một tư duy, ba kỹ năng|Lệnh nào rồi cũng đổi. Bốn thứ này dùng được lâu.|3
### Tư duy: bạn là người giao việc
@cau Claude làm. ==Bạn chịu trách nhiệm==.
Thợ xây giỏi đến mấy vẫn cần chủ nhà nói rõ muốn mấy phòng, tiền bao nhiêu. Nhà xong, người ở vẫn là chủ nhà.

| Việc của bạn | Việc của Claude |
|---|---|
| Chọn việc đáng làm | Làm nhanh, làm nhiều lần |
| Đưa đủ thông tin | Đọc, tổng hợp, soạn nháp |
| Nói thế nào là đạt | Sửa tới khi đạt |
| Duyệt rồi mới gửi đi | Chờ bạn duyệt |
### Ba kỹ năng đi kèm
::: cards
**1. Hiểu AI**|Biết nó giỏi gì và hay sai chỗ nào. Con số, tên riêng, điều luật: luôn kiểm lại.
**2. Có gu và có nghề**|Bạn rành nghề mình thì mới nhìn ra bản nháp dở. Phần này AI không học thay được.
**3. Thử và sửa nhanh**|Ra bản nháp sớm, chê cụ thể, làm lại. Ba vòng ngắn hơn một vòng dài.
:::
### Chê thế nào cho Claude sửa đúng?

| Đừng nói | Hãy nói |
|---|---|
| "Chưa hay" | "Đoạn mở dài. Cắt còn hai câu, vào thẳng giá" |
| "Viết lại đi" | "Giữ phần 1 và 3. Viết lại phần 2, thêm một ví dụ" |
| "Sai rồi" | "Doanh thu tháng 5 sai. Lấy ở cột D, bỏ đơn đã hủy" |

## chat-code-duet|Chat, Code hay Duet?|Cùng một Claude, ba chỗ ngồi khác nhau. Chọn đúng chỗ thì việc nhẹ hẳn.|2
### Ba chỗ ngồi
::: cards
**Chat**|Ngồi quán cà phê nói chuyện. Hỏi, bàn, soạn một đoạn chữ.
**Claude Code**|Vào hẳn bếp nhà bạn. Đọc, sửa, tạo tệp ngay trong thư mục bạn cho phép.
**Claude Duet**|Người giúp việc có chìa khóa email và lịch. Tự để ý và báo khi có việc cần bạn.
:::
### So từng điểm

| | Chat | Claude Code | Claude Duet |
|---|---|---|---|
| Ai mở lời trước | Bạn | Bạn | Bạn hoặc Duet |
| Đụng tới tệp trên máy | Bạn tải lên | Có, trong thư mục đã chọn | Khi bạn cho phép |
| Tắt máy vẫn chạy | Không cần | Không, trừ việc chạy trên mây | Có |
| Hợp với | Hỏi đáp, soạn chữ | Báo cáo, tệp, làm web | Email, lịch, nhắc việc |
### Chọn nhanh
::: chon
Việc của bạn dính tới gì?
Một câu hỏi|Chat
Tệp và thư mục trên máy|[Claude Code](#/claude-code-la-gi)
Email, lịch, việc lặp hằng ngày|[Claude Duet](#/duet-la-gi)
:::
