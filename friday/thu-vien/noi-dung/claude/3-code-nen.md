# Claude Code: nền móng|Móng chắc rồi mới lên tầng

## claude-code-la-gi|Claude Code là gì|Claude ngồi trong thư mục của bạn: đọc tệp, làm việc, để lại kết quả ngay đó.|2
### Bạn không cần biết lập trình
@cau Tên là Code, nhưng ==ai có tệp trên máy đều dùng được==.
::: vaora
vao|Lời giao việc của bạn
vao|Tệp trong thư mục
vao|Công cụ đã nối
giua|Claude Code|Đọc, lên kế hoạch, làm, tự kiểm
ra|Báo cáo, bảng tính
ra|Bài viết, trang trình bày
ra|Trang web
ra|Quy trình dùng lại
:::
### Bên trong nó làm gì?
::: chay
Đọc|Xem thư mục có gì, tệp nào liên quan.
Tính|Chia việc thành từng bước.
Hỏi|Cần sửa tệp hay chạy lệnh thì xin phép bạn.
Làm|Làm từng bước, bạn thấy hết.
Kiểm|Tự xem lại, sai thì làm lại.
:::
### Lần chạy đầu tiên
1. Mở ứng dụng, thẻ **Code**, chọn thư mục `tap-claude`.
2. Dán câu bên dưới, gửi.
3. Claude xin tạo tệp thì đọc rồi bấm đồng ý.
@noi Tạo trong thư mục ket-qua một tệp gioi-thieu.md: nói bạn làm được 5 việc gì cho người [nghề của bạn], mỗi việc một câu và một ví dụ.

## nho-claude-day|Nhờ Claude dạy chính nó|Bạn không cần nhớ lệnh. Bạn cần biết hỏi.|2
### Ba vai nên nhờ
::: cards
**1. Người tư vấn**|Kể công việc của bạn, hỏi việc nào nên giao cho AI trước.
**2. Gia sư**|Chỗ nào chưa hiểu thì nhờ giảng, có ví dụ trong nghề của bạn.
**3. Thợ sửa máy**|Gặp lỗi thì chụp màn hình, dán vào, nhờ chỉ từng bước.
:::
### Câu mẫu cho từng vai
**Người tư vấn**
```
Tôi làm [nghề], mỗi ngày mất thời gian nhất vào [3 việc].
Hỏi tôi từng câu một, tối đa 7 câu.
Sau đó xếp hạng việc nên giao cho bạn: dễ làm trước, đỡ nhiều giờ trước.
Việc nào không nên giao thì nói thẳng.
```
**Gia sư**
@noi Giảng cho tôi [khái niệm] như giảng cho người chưa biết gì về máy tính. Dùng một ví dụ trong nghề [nghề của bạn]. Cuối cùng hỏi lại tôi 3 câu xem tôi hiểu chưa.
**Thợ sửa máy**
@noi Tôi gặp lỗi như ảnh này. Nói cho tôi biết lỗi nghĩa là gì, rồi hướng dẫn sửa từng bước. Làm xong bước nào chờ tôi báo mới sang bước sau.
> MẸO: Trong Claude Code, gõ dấu `/` để thấy danh sách lệnh. Không hiểu lệnh nào thì hỏi luôn lệnh đó.

## tep-thu-muc-quyen|Tệp, thư mục và quyền|Cho Claude vào phòng nào, và được làm gì trong phòng đó.|3
### Thư mục là ranh giới
::: canh quyen
Cả căn nhà|Máy của bạn có nhiều phòng: ảnh, giấy tờ, tệp khách hàng.
Mở một phòng|Bạn chọn thư mục `tap-claude`. Như đưa đúng một chìa khóa.
Claude vào|Claude đọc và sửa tệp trong phòng đó.
Phòng khác vẫn khóa|Muốn sang phòng khác, Claude phải hỏi bạn.
:::
**Chọn đúng thư mục việc cần làm**, đừng chọn cả ổ đĩa.
### Các mức quyền

| Chế độ | Claude được làm gì | Khi nào dùng |
|---|---|---|
| Manual | Hỏi trước khi sửa tệp hay chạy lệnh | Mới dùng, tệp quan trọng |
| Accept edits | Tự sửa tệp, lệnh khác vẫn hỏi | Đã quen, làm việc trong thư mục tập |
| Plan | Chỉ đọc và lên kế hoạch | Việc lớn, muốn duyệt trước |
| Auto | Tự làm, có lớp kiểm an toàn chặn việc rủi ro | Việc dài, bạn đã hiểu rõ |
| Bypass | Không hỏi gì | Chỉ dùng trên máy tách riêng. Người mới bỏ qua |
### Claude xin phép thì đọc gì?
::: chon
Nó đang xin làm gì?
Đọc tệp trong thư mục|Đồng ý
Tạo hoặc sửa tệp|Xem đúng tên tệp rồi đồng ý
Xóa, cài thêm, gửi ra ngoài|Dừng lại, hỏi "việc này để làm gì, có cách nhẹ hơn không?"
:::
### Lỡ hỏng thì quay lại thế nào?
Gõ `/rewind`, chọn thời điểm, chọn khôi phục tệp.
> RỦI RO: `/rewind` chỉ cứu được tệp mà Claude sửa trực tiếp. Tệp bị xóa hay đổi bằng lệnh thì không chắc lấy lại được. Tệp quan trọng luôn giữ một bản sao.

## du-lieu-rieng-tu|Dữ liệu và riêng tư|Chỉnh một nút, nhớ một quy tắc.|2
### Dữ liệu của bạn đi đâu?
::: flow
**Máy của bạn**|Tệp gốc vẫn nằm ở đây
**Gửi đi**|Lời nhắn và phần tệp Claude đọc
**Máy chủ Claude**|Xử lý, trả kết quả
**Về máy bạn**|Kết quả lưu trong thư mục
:::
### Chỉnh cài đặt trước đã
Vào [claude.ai/settings/data-privacy-controls](https://claude.ai/settings/data-privacy-controls), chọn có cho dùng dữ liệu để cải thiện Claude hay không.

| Gói | Có dùng để huấn luyện không? | Giữ bao lâu |
|---|---|---|
| Free, Pro, Max, Ultra, **bật** | Có | 5 năm |
| Free, Pro, Max, Ultra, **tắt** | Không | 30 ngày |
| Team, Enterprise | Mặc định không | Thường là 30 ngày |
### Đèn xanh, đèn vàng, đèn đỏ

| Đèn | Loại dữ liệu | Làm gì |
|---|---|---|
| Xanh | Bài đã đăng, thông tin sản phẩm công khai | Đưa thoải mái |
| Vàng | Danh sách khách, doanh số | Che tên và số điện thoại trước |
| Đỏ | Mật khẩu, mã OTP, căn cước, số thẻ | Không đưa |
> LƯU Ý: Dữ liệu của khách là của khách. Chưa được đồng ý thì đừng đưa lên.

## giao-viec-5-phan|Giao việc đủ 5 phần|Giao thiếu thì Claude đoán. Giao đủ thì Claude làm.|3
### Năm phần
@cau Kết quả dở, ==xem lại lời giao việc trước==.
::: canh giao-viec
Bối cảnh|Bạn là ai, làm cho ai.
Việc|Làm ra thứ gì.
Nguyên liệu|Đọc tệp nào.
Tiêu chuẩn|Thế nào là đạt.
Giới hạn|Điều không được làm. Đủ năm phần, bản nháp gần đúng ý.
:::
### Mẫu để chép
```
Bối cảnh: Tôi là [nghề], đang làm cho [khách nào].
Việc: Làm [thứ cần có], lưu vào ket-qua/[tên tệp].
Nguyên liệu: Đọc [tệp nào] trong dau-vao/.
Tiêu chuẩn: Dài [bao nhiêu], giọng [thế nào], phải có [mục gì].
Giới hạn: Không bịa số. Thiếu gì thì hỏi tôi, đừng đoán.
```
### Trước và sau

| Phần | Giao thiếu | Giao đủ |
|---|---|---|
| Bối cảnh | (không có) | Tôi bán căn hộ, viết cho gia đình trẻ mua nhà lần đầu |
| Việc | Viết bài | Một bài đăng Facebook, 150 chữ |
| Nguyên liệu | (không có) | Thông tin trong `dau-vao/can-ho.md` |
| Tiêu chuẩn | Cho hay vào | Mở bằng một nỗi lo thật, có giá, có câu mời xem nhà |
| Giới hạn | (không có) | Không hứa tăng giá, không dùng chữ "cam kết" |
> MẸO: Không nghĩ ra đủ năm phần thì viết phần đầu, rồi thêm: "Hỏi tôi những gì còn thiếu trước khi làm."

## skills|Skill: gói cách làm để dùng lại|Dạy một lần, lần sau chỉ cần gọi tên.|2
### Skill là gì?
Giống **tờ công thức** dán trên tủ bếp. Hôm nay ai nấu cũng ra đúng vị đó.
::: canh skill
Làm tay|Làm với Claude tới khi ưng. Lần thứ ba vẫn cách đó thì gói lại.
Viết công thức|Nhờ Claude ghi lại cách làm thành skill.
Dán lên tủ bếp|Skill nằm sẵn trong thư mục.
Gọi tên|Gõ tên skill, món ra đúng vị đó.
:::
### Khi nào nên gói?
::: chon
Việc này bạn làm mấy lần rồi?
Lần đầu|Làm tay, chưa gói
Lần thứ ba, vẫn cách làm đó|Gói thành skill
Mỗi lần một kiểu|Đừng gói. Dùng lời giao việc 5 phần
:::
### Tạo skill từ việc vừa làm xong
@noi Việc vừa rồi tôi ưng. Gói lại thành một skill tên [tên-skill]: ghi rõ khi nào dùng, cần đầu vào gì, làm từng bước nào, kiểm gì trước khi trả kết quả. Viết xong đọc lại cho tôi duyệt.

| Skill để ở đâu | Dùng được ở đâu |
|---|---|
| `.claude/skills/` trong thư mục việc | Chỉ thư mục đó |
| `~/.claude/skills/` trên máy | Mọi thư mục của bạn |
> RỦI RO: Skill tải trên mạng có thể kèm lệnh chạy trên máy. Nhờ Claude đọc và giải thích trước khi cài.
