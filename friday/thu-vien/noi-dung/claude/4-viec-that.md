# Làm việc thật|Hai việc đầu tiên, làm xong là có thứ dùng được

## viec-1-bao-cao|Việc 1: từ bảng Excel ra báo cáo|Một bảng bán hàng lộn xộn thành một trang đọc trong hai phút.|4
### Đường đi của việc này
::: chay
Có bảng|Một tệp bán hàng. Chưa có thì nhờ Claude tạo bảng mẫu.
Dọn|Tìm dòng trùng, ô trống, ngày ghi sai kiểu.
Tính|Tổng, so với tháng trước, mặt hàng nào lên, mặt hàng nào xuống.
Viết|Một trang: kết luận trước, số sau.
Kiểm|Bạn dò lại ba con số bất kỳ với bảng gốc.
Gói|Ưng rồi thì gói thành skill cho tháng sau.
:::
### Làm từng bước
1. Chưa có dữ liệu thì tạo bảng tập:
@noi Tạo dau-vao/ban-hang.xlsx: 200 dòng bán hàng giả của một cửa hàng [ngành của bạn] trong 2 tháng. Cột: ngày, mặt hàng, số lượng, đơn giá, kênh bán, trạng thái. Cố ý để vài dòng trùng, vài ô trống và đơn hủy.
2. Nhờ dọn, và bắt báo lại:
@noi Đọc dau-vao/ban-hang.xlsx. Liệt kê chỗ sai hoặc thiếu, đề xuất cách xử lý từng loại. Chưa sửa gì, chờ tôi duyệt. Không sửa tệp gốc.
3. Nhờ viết báo cáo:
```
Bối cảnh: Tôi là chủ cửa hàng, đọc báo cáo này trong 2 phút.
Việc: Làm báo cáo tháng gần nhất, lưu ket-qua/bao-cao.html.
Nguyên liệu: Bảng đã dọn ở bước trước, bỏ đơn hủy.
Tiêu chuẩn: Một trang. Đầu trang là 3 kết luận. Có bảng so với tháng trước
và một biểu đồ. Cuối trang là 3 việc nên làm.
Giới hạn: Mỗi con số ghi rõ tính từ cột nào. Không đoán nguyên nhân.
```
### Kiểm trước khi tin
- Chọn ba con số, tự tính lại trong Excel.
- Tổng các dòng có bằng tổng lớn không?
- Đơn hủy đã bỏ chưa?
### Gói thành skill
@noi Gói cách làm vừa rồi thành skill bao-cao-ban-hang. Đầu vào là một tệp bán hàng mới. Bước dọn phải dừng lại hỏi tôi. Cuối cùng tự dò lại 3 con số và ghi kết quả dò.
Tháng sau, bạn bỏ tệp mới vào và gọi `/bao-cao-ban-hang`.

## artifacts|Artifact: biến kết quả thành trang xem được|Có link, mở được trên điện thoại, chia sẻ khi bạn muốn.|2
### Dùng khi nào?
::: chon
Người nhận cần gì?
Đọc một lần|Trả lời thường là đủ
Sửa tiếp trong Word, Excel|Nhờ xuất tệp
Xem trên điện thoại, bấm được, có biểu đồ|Artifact
:::
### Tạo thế nào?
@noi Biến báo cáo này thành một artifact: đầu trang 3 con số lớn, giữa là biểu đồ, cuối là việc cần làm. Đọc tốt trên điện thoại.
### Ai xem được?

| Trạng thái | Ai xem |
|---|---|
| Mới tạo | Chỉ mình bạn |
| Chia sẻ trong nhóm (gói Team) | Người bạn chọn |
| Chia sẻ công khai | Bất kỳ ai có link |
> LƯU Ý: Trước khi chia sẻ công khai, dò lại trang có tên khách, số điện thoại hay giá vốn không.
