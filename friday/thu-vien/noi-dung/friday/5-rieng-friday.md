# Zalo, nội dung, hạn mức|Ba công cụ cho người bán hàng và người quản lý

## zalo-auto|Zalo Auto|Chăm khách theo danh sách. Khách trả lời thì máy dừng, bạn vào nói chuyện.|2
### Zalo Auto chạy thế nào?
::: flow
**Nhập danh sách**|Excel, nhóm Zalo, khách đã nhắn, lời mời kết bạn.
**Làm sạch**|Sửa số điện thoại, bỏ khách đã liên hệ.
**Soạn chuỗi tin**|Gửi theo nhiều ngày.
**Bạn duyệt**|Chưa duyệt thì chưa gửi tin nào.
**Gửi**|Khách trả lời là dừng.
:::
Chia được cho nhiều tài khoản, có báo cáo từng khách. Gửi bằng máy nên không tốn lượt AI cho từng tin.
> RỦI RO: Nhắn hàng loạt có thể khiến Zalo bị hạn chế hoặc khóa. Chỉ nhắn người đã biết bạn, và nên dùng tài khoản phụ.
### Bắt đầu thế nào?
1. [Cài plugin Friday](#/bat-plugin-friday).
2. Nối [Zalo cá nhân](#/zalo).
3. Mở **Làm việc → Zalo Auto**, nhập danh sách, soạn chuỗi tin.
4. Đọc lại bản nháp, bấm **Duyệt và chạy**.

## noi-dung-duyet|Nội dung và duyệt|Trợ lý viết, bạn gật đầu thì mới đăng.|1
### Bài đi từ nháp tới Facebook thế nào?
::: flow
**Soạn**|Trợ lý viết, đưa vào hộp duyệt.
**Chấm**|Friday cho điểm theo DNA thương hiệu của bạn.
**Duyệt**|Bạn duyệt, sửa hoặc loại.
**Đăng**|Facebook đăng đúng giờ hẹn.
**Đo**|Số liệu sau 1, 6, 24 và 72 giờ.
:::
Có chế độ **tự duyệt theo điểm**, mặc định tắt. Tôi khuyên bạn tự duyệt một thời gian rồi hãy bật.
### Cần gì trước khi dùng?

| Cần | Ở đâu |
|---|---|
| Fanpage đã nối | [Facebook](#/facebook) |
| Trang "DNA và sản phẩm" trong Wiki | Ghi giọng viết và thông tin sản phẩm |
| Plugin "Nội dung và duyệt" đã bật | [Cài plugin Friday](#/bat-plugin-friday) |

## han-muc|Hạn mức cho nhân viên|Mỗi người một Friday, bạn giữ tay hòm chìa khóa.|1
### Hạn mức hoạt động thế nào?

| Nhân viên dùng tới | Chuyện gì xảy ra |
|---|---|
| 80% và 95% | Friday báo trước |
| 100% | Việc dùng AI dừng lại, **kể cả trả lời khách** |
| 0 giờ thứ Hai | Tính lại từ đầu |

Bạn đặt trần tuần, cộng thêm và xem ai đang dùng bao nhiêu ở trang **Hạn mức nhân viên**.
### [0.17] Nhiều người dùng chung một Friday được không?
Chưa nên. Dùng chung là **chung một tài khoản đăng nhập**, ai cũng thấy tài liệu của nhau. Tốt nhất là mỗi người một Friday riêng, kèm Hạn mức.

## bat-plugin-friday|Cài plugin Friday|Cài một lần, bật cái mình cần.|1
### Cài plugin Friday thế nào?
::: flow
**Chạy lệnh**|Trong thư mục friday, trên Mac hoặc Linux.
**Khởi động lại**|Tắt Friday rồi bật lại.
**Bật**|Năng lực → Công cụ. Mặc định cả ba đều tắt.
:::
```
bash friday/plugins/cai-dat.sh
```
> LƯU Ý: Bước này chưa được thử trên Windows.
