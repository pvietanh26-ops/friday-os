# Làm việc lớn hơn|Nhiều người cùng làm, có bản lưu, đưa lên mạng

## plan-va-tro-ly-phu|Chế độ Plan và trợ lý phụ|Việc lớn thì xem bản vẽ trước, rồi chia thợ.|2
### Plan: xem bản vẽ trước khi xây
::: flow
**Bật Plan**|Claude chỉ đọc, chưa sửa gì
**Đọc kế hoạch**|Bước nào thừa, bước nào thiếu
**Sửa trên giấy**|Rẻ hơn sửa khi đã làm
**Duyệt**|Claude bắt tay vào làm
:::
@noi Lên kế hoạch cho việc này, chưa làm gì. Mỗi bước ghi: làm gì, đụng tới tệp nào, có gì rủi ro. Chỗ nào có nhiều cách thì nêu hai cách và chọn một.
### Trợ lý phụ (sub-agent)
Bếp trưởng nhờ ba người đi ba chợ. Mỗi người mang về **đúng thứ cần**, bếp không bị bừa.
::: vaora
vao|Phụ 1: đọc thư
vao|Phụ 2: xem đối thủ
vao|Phụ 3: tra số liệu
giua|Claude chính|Chỉ nhận bản tóm tắt
ra|Bàn làm việc vẫn gọn
ra|Làm được nhiều việc một lúc
:::
### Có cần trợ lý phụ không?
::: chon
Việc chia được thành phần độc lập không?
Có, mỗi phần phải đọc nhiều|Nên dùng
Không, bước sau chờ bước trước|Một mình Claude chính là đủ
Việc nhỏ|Đừng dùng. Mỗi trợ lý phụ đều tốn thêm lượt
:::

## github-len-mang|GitHub và đưa web lên mạng|GitHub giữ mọi phiên bản. Nơi chạy web đưa nó ra cho người khác xem.|3
### Hai chỗ khác nhau
::: flow
**Máy bạn**|Nơi làm
**GitHub**|Két giữ mọi phiên bản
**Nơi chạy web**|Lấy bản mới nhất từ GitHub
**Tên miền**|Địa chỉ khách gõ
:::
### Bốn chữ cần biết

| Chữ | Nghĩa là |
|---|---|
| Repo | Thư mục dự án nằm trên GitHub |
| Commit | Một lần lưu, có ghi chú đã đổi gì |
| Push | Đẩy bản lưu lên GitHub |
| Deploy | Đưa web ra cho người khác xem |
### Nhờ Claude làm
1. Tạo tài khoản tại [github.com](https://github.com). Phần đăng ký và mật khẩu bạn tự làm.
2. Đưa dự án lên:
@noi Đưa thư mục này lên GitHub, để riêng tư. Trước khi đẩy, dò xem có mật khẩu, khóa hay dữ liệu khách không. Có thì dừng lại báo tôi.
3. Đưa web lên mạng:
@noi So sánh cho tôi 2 cách đưa trang này lên mạng, có cách miễn phí: giá, giới hạn, cách gắn tên miền riêng. Khuyên tôi chọn một, chờ tôi đồng ý rồi mới làm.
> RỦI RO: Đưa lên mạng là ai cũng xem được. Tự mở trang, đọc một lượt trên điện thoại rồi mới gật.

## he-dieu-hanh-ai|Ghép lại thành hệ điều hành của bạn|Từng món đã có. Giờ xếp vào một căn bếp.|2
### Bản vẽ tổng
@cau Có tài liệu, có quy tắc, có quy trình, có lịch. ==Vậy là đủ một hệ thống==.
::: vaora
vao|Tài liệu: khách, sản phẩm, giọng của bạn
vao|Quy tắc: CLAUDE.md
vao|Quy trình: các skill
vao|Kết nối: email, lịch, dữ liệu
giua|Claude|Làm theo lịch và theo lời gọi
ra|Mỗi sáng: bản tin
ra|Mỗi tuần: bài đăng, chăm khách
ra|Mỗi tháng: báo cáo
:::
### Một thư mục gọn
```
viec-cua-toi/
  CLAUDE.md        bạn là ai, quy tắc chung
  tai-lieu/        sản phẩm, khách, giá
  .claude/skills/  các quy trình
  ket-qua/         thứ làm ra, xếp theo tháng
```
### Dựng theo tuần

| Tuần | Thêm gì | Xong khi |
|---|---|---|
| 1 | Tài liệu và `CLAUDE.md` | Claude trả lời đúng về sản phẩm của bạn |
| 2 | Một skill hay dùng nhất | Gọi ba lần đều ra kết quả dùng được |
| 3 | Một việc chạy theo lịch | Chạy đủ năm ngày |
| 4 | Bỏ thứ không dùng | Thư mục gọn hơn tuần trước |
### Khi nào cần tới Friday?
::: chon
Bạn cần thêm điều gì?
Một mình, làm trên máy|Claude Code là đủ
Chạy ngày đêm, có chatbot trả lời khách|[Friday](#/friday-la-gi)
Muốn đổi qua lại nhiều hãng AI|[Friday](#/doi-model)
:::

## tu-hoc-tiep|Tự học tiếp|Công cụ đổi hằng tháng. Thói quen học thì giữ được.|2
### Nhìn lại 15 phút mỗi tuần
::: flow
**Xem lại**|Tuần này giao những việc gì
**Chọn một**|Việc nào phải sửa nhiều nhất
**Sửa gốc**|Sửa skill hoặc CLAUDE.md
**Thử một**|Một thứ mới, chỉ một
:::
@noi Đọc lại các việc tuần này trong ket-qua/. Việc nào tôi phải sửa nhiều nhất, vì sao? Đề xuất đúng một thay đổi cho CLAUDE.md hoặc skill. Chờ tôi duyệt.
### Tìm cái mới ở đâu?

| Nơi | Có gì |
|---|---|
| [claude.com/plugins](https://claude.com/plugins) | Bộ skill và kết nối làm sẵn |
| [code.claude.com/docs](https://code.claude.com/docs) | Tài liệu chính thức của Claude Code |
| [support.claude.com](https://support.claude.com) | Hỏi đáp về tài khoản, gói, Duet |
### Thử skill mới cho đúng
1. Chép sang thư mục tập.
2. Nhờ Claude đọc và nói nó làm gì.
3. Chạy với một việc bạn đã biết đáp án.
4. Tốt hơn cách cũ thì giữ. Không thì xóa.
