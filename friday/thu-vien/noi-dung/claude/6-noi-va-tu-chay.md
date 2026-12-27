# Kết nối và tự chạy|Cho Claude thêm tay, rồi đặt lịch cho nó

## ket-noi-cong-cu|Connector, API, MCP|Ba chữ nghe khó, việc của chúng là một: nối Claude với công cụ bạn đang dùng.|2
### Hiểu bằng cái ổ điện
::: cards
**API**|Đường điện trong tường. Mỗi phần mềm mở ra một đường để máy khác dùng.
**MCP**|Chuẩn ổ cắm chung. Công cụ nào theo chuẩn này thì cắm vào Claude được.
**Connector**|Phích cắm làm sẵn. Bạn bấm nối, đăng nhập, xong.
:::
### Nối cái nào trước?
::: chon
Công cụ của bạn có trong danh sách connector không?
Có|Bấm nối. Trong Claude Code: nút **+** cạnh ô nhắn
Không, nhưng có MCP|Nhờ Claude đọc hướng dẫn và cài giúp
Không có gì cả|Xuất tệp ra, bỏ vào thư mục
:::
### Nối cho an toàn
- Nối thứ đang cần, việc xong thì gỡ.
- Có chọn quyền thì lấy "chỉ đọc" trước.
- MCP lạ thì xem ai làm ra, rồi mới cài.
> RỦI RO: Thư và trang web lạ có thể cài sẵn câu lệnh để lừa AI làm theo. Việc gửi ra ngoài hay xóa, luôn để Claude hỏi bạn.

## viec-2-ban-tin-sang|Việc 2: bản tin sáng tự chạy|Bạn pha cà phê, bản tin đã nằm sẵn trong thư mục.|3
### Làm tay trước, đặt lịch sau
::: chay
Chạy tay|Viết lời giao việc, chạy thử tới khi ưng.
Đặt lịch|Vào Scheduled, đặt giờ chạy mỗi sáng.
Chạy thử|Bấm Run now, cho phép những quyền nó cần.
Để yên|Sáng mai mở ra xem.
Chỉnh|Sau ba ngày, bỏ mục nào bạn không đọc.
:::
### Lời giao việc
```
Bối cảnh: Tôi là [nghề], sáng nào cũng cần nắm tin trong 3 phút.
Việc: Làm bản tin sáng, lưu ket-qua/ban-tin/[ngày].md.
Nguyên liệu: Lịch hôm nay; thư chưa đọc; tin 24 giờ qua về [chủ đề].
Tiêu chuẩn: Tối đa 10 dòng. Việc cần làm lên đầu. Mỗi tin có link nguồn.
Giới hạn: Chỉ đọc, không gửi gì. Không có tin thì ghi "không có".
Nếu chạy sau 12h trưa, ghi rõ là bản tin chạy trễ.
```
### Đặt lịch trong ứng dụng
1. Thẻ **Code**, bấm **Scheduled** ở cột bên. Có máy vẫn ghi tên cũ là **Routines**.
2. Bấm **New task**, đặt tên, dán lời giao việc.
3. Mở **Advanced settings**, bật **Only on this computer**, chọn thư mục.
4. Chọn chạy hằng ngày, ví dụ 7 giờ sáng. Bấm **Create**.
5. Bấm **Run now** một lần để duyệt quyền.
### Chạy trên máy hay trên mây?
::: canh ban-tin
7 giờ, máy mở|Ứng dụng mở, máy thức. Việc bắt đầu chạy.
Có bản tin|Bản tin nằm trong thư mục.
Hôm máy ngủ|Đến giờ mà máy ngủ thì việc không chạy.
9 giờ mở máy|Việc chạy bù đúng một lần.
:::

| | Trên máy | Trên mây |
|---|---|---|
| Tắt máy vẫn chạy | Không. Máy phải bật, thức và mở ứng dụng | Có |
| Đọc tệp trên máy | Có | Không |
| Lỡ giờ | Mở máy lên, chạy bù **một lần** | Không lỡ vì máy bạn |
| Hợp với | Việc dính tới tệp của bạn | Việc chỉ cần email, lịch, web |

## viec-3-website|Việc 3: để Claude phỏng vấn rồi làm website|Bạn trả lời câu hỏi. Claude lo phần còn lại.|3
### Đừng tả web, hãy trả lời
Bạn đi xây nhà, kiến trúc sư giỏi sẽ hỏi nhà mấy người, nấu ăn nhiều không. Để Claude hỏi như vậy.
::: chay
Phỏng vấn|Claude hỏi từng câu, bạn trả lời thật.
Tóm lại|Một trang: web cho ai, cần họ làm gì.
Ba hướng|Ba bản phác khác hẳn nhau.
Chọn|Lấy một, nói rõ thích gì, bỏ gì.
Làm|Dựng trang, xem trên điện thoại trước.
Sửa|Mỗi vòng sửa tối đa ba điểm.
:::
### Câu mở đầu
```
Tôi muốn làm một trang web giới thiệu [bạn hoặc công ty].
Đừng làm ngay. Phỏng vấn tôi trước, mỗi lần một câu, tối đa 10 câu:
khách là ai, họ lo gì, tôi muốn họ làm gì trên trang, tôi có bằng chứng gì.
Xong thì tóm tắt nửa trang cho tôi duyệt.
Sau khi duyệt, phác 3 hướng khác nhau để tôi chọn.
```
### Soát trước khi cho người khác xem

| Hỏi | Đạt khi |
|---|---|
| Năm giây đầu có hiểu trang nói gì không? | Người lạ đọc và nói lại được |
| Trên điện thoại có dễ đọc không? | Không phải phóng to |
| Nút chính có chạy không? | Bấm tới đúng Zalo hoặc biểu mẫu |
| Có câu nào bịa không? | Số liệu và lời khen đều có thật |
