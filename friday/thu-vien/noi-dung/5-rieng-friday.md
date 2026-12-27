# Riêng của Friday|Ba công cụ chỉ có trong bản Friday

## zalo-auto|Zalo Auto|Chăm khách qua Zalo cá nhân theo danh sách, dừng khi khách trả lời.|4
### Zalo Auto làm được gì?
- Lấy danh sách từ **tệp Excel/CSV, thành viên nhóm Zalo, khách đã nhắn** hoặc lời mời kết bạn đang chờ.
- Tự làm sạch số điện thoại và bỏ khách đã liên hệ.
- Gửi theo **chuỗi nhiều ngày**. Khách trả lời thì dừng.
- Chia việc cho nhiều tài khoản, có thanh tiến độ và báo cáo từng khách.
- Gửi bằng máy, không tốn lượt AI cho từng tin.
### Bắt đầu thế nào?
1. Cài các plugin của Friday, xem [Cài và bật plugin Friday](#/bat-plugin-friday).
2. Nối Zalo cá nhân, xem [Ba kiểu Zalo](#/zalo).
3. Mở **Làm việc → Zalo Auto**, nhập danh sách và soạn chuỗi tin.
4. Đọc lại bản nháp rồi bấm **Duyệt và chạy**. Chưa duyệt thì chưa có tin nào được gửi.

Bạn cũng có thể gửi tệp danh sách trong khung chat để trợ lý chuẩn bị giúp.
> RỦI RO: Nhắn hàng loạt có thể khiến tài khoản Zalo bị hạn chế hoặc khóa. Zalo Auto có trần số tin và tự nghỉ khi bị chặn, nhưng rủi ro vẫn còn. Chỉ nhắn người đã biết bạn, và nên dùng tài khoản phụ.

## noi-dung-duyet|Nội dung và duyệt|Hộp duyệt bài cho Trang Facebook trước khi đăng.|3
### Hộp duyệt bài hoạt động thế nào?
::: flow
**Soạn**|Trợ lý viết bài và đưa vào hộp duyệt.
**Chấm**|Friday kiểm bài theo trang DNA thương hiệu trong bộ não của bạn và cho điểm.
**Duyệt**|Bạn duyệt, sửa hoặc loại.
**Đăng**|Bài được hẹn giờ bằng chính Facebook. Friday chụp số liệu sau 1, 6, 24 và 72 giờ.
:::
Công cụ này còn ghép chữ tiếng Việt đúng dấu lên ảnh. Có chế độ **tự duyệt theo điểm**, mặc định tắt.
### Cần gì trước khi dùng?
1. Trang Facebook đã nối với Friday, xem [Facebook](#/facebook).
2. Một trang tên "DNA và sản phẩm" trong Wiki của bộ não, ghi giọng viết và thông tin sản phẩm.
3. Plugin "Nội dung và duyệt" đã bật.

## han-muc|Hạn mức cho nhân viên|Mỗi người một Friday riêng, bạn đặt trần dùng AI theo tuần.|4
### Khi nào cần Hạn mức?
Khi bạn cấp Friday cho nhân viên và muốn biết ai dùng bao nhiêu. Trên Friday của bạn có trang **Hạn mức nhân viên**: thêm người, đặt trần tuần, cộng thêm hạn mức, xem ai đang chạy và ai đã dừng.

Friday của nhân viên được báo trước khi dùng tới **80% và 95%**. Hết hạn mức thì mọi việc dùng AI dừng lại, kể cả trả lời khách, tới 0 giờ thứ Hai tuần sau hoặc khi bạn cộng thêm.
### [0.17] Nhiều người dùng chung một Friday được không?
Chưa có phân quyền theo từng người trong một Friday. Tạo nhiều bộ não thì tách được tài liệu, nhưng mọi người vẫn **đăng nhập chung một tài khoản** và thấy được của nhau.

Cách nên làm là **mỗi người một Friday riêng**, kèm Hạn mức để quản lý.

## bat-plugin-friday|Cài và bật plugin Friday|Ba công cụ trên không tự có sẵn. Cài một lần, bật cái mình cần.|2
### Cài plugin Friday thế nào?
1. Mở terminal trong thư mục `friday`, chạy lệnh dưới đây (Mac hoặc Linux).
2. Khởi động lại Friday.
3. Vào **Năng lực → Công cụ**, bật công cụ bạn cần. Mặc định cả ba đều tắt.
```
bash friday/plugins/cai-dat.sh
```
> LƯU Ý: Bước này chưa được kiểm thử trên Windows.
