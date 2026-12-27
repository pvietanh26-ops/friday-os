# Kết nối|Nối Friday với công cụ bạn đang dùng

## ket-noi|Nối ứng dụng và ba mức quyền|Nối rồi thì Friday đọc được số thật, làm được việc thật.|2
### [3.0] Thêm một kết nối mới thế nào?
::: flow
**Mở**|Kết nối → Ứng dụng.
**Chọn dịch vụ**|Chưa thấy thì tìm trong Friday Store, bấm Cài đặt.
**Xác nhận**|Dán khóa API hoặc quét QR.
**Xong**|Tài khoản hiện ở phần Đã kết nối.
:::
### [3.1] Ba mức quyền khác nhau thế nào?
Giống như giao chìa khóa nhà: tin tới đâu, giao tới đó.

| Mức | Xem số liệu | Sửa dữ liệu thường | Tiền, đơn hàng, gửi tin, đăng bài |
|---|---|---|---|
| **Chỉ đọc** | Có | Không | Không |
| **Ghi nháp** | Có | Có | Không |
| **Toàn quyền** | Có | Có | **Có** |

Đổi mức: bấm vào tài khoản, chọn **Đổi quyền**. Friday không tự nâng quyền.
> MẸO: Để **Chỉ đọc** lúc đầu. Tin một việc cụ thể rồi hãy nâng.
### [3.18] Nối nhiều shop, nhiều tài khoản được không?
Được. Bấm **+ Thêm tài khoản** trên thẻ dịch vụ, đặt tên theo tên shop. Mỗi tài khoản một mức quyền riêng. Fanpage thì bấm **Kết nối lại** để chọn thêm Trang.

## kenh-chat|Nhắn Friday qua Telegram, Zalo, Slack, WhatsApp|Giao việc ngay trong ứng dụng bạn vẫn nhắn tin.|2
### Chọn kênh nào?

| Kênh | Dễ nối | Cần tên miền HTTPS | Điểm cần biết |
|---|---|---|---|
| **Telegram** | Dễ nhất | Không | Nhận ảnh, tệp, tin thoại |
| **Zalo Bot** | Dễ | Không | Nhận tệp lúc được lúc không |
| **Slack** | Vừa | Không | Hợp với nhóm đã dùng Slack |
| **WhatsApp** | Khó | Có | Chỉ nhắn tự do trong 24 giờ |
### [3.6] Bật bot Telegram thế nào?
1. Trong Telegram, mở **@BotFather**, gõ `/newbot`, đặt tên. Chép chuỗi token.
2. Trong Friday, vào **Kết nối → Kênh Admin**, thẻ **Telegram**, dán token, bấm **Lưu và bật kênh**.
3. Nhắn cho bot một câu. Quay lại Friday, bấm **Cho phép** ở dòng có tên bạn.
> LƯU Ý: Ai cầm token là điều khiển được bot. Đừng gửi cho người khác.
### [3.3] Nhắn Friday qua Zalo thế nào?
1. Trong Zalo, tìm **Zalo Bot Manager**, chọn **Tạo bot**. Tên phải bắt đầu bằng chữ "Bot". Chép token.
2. Trong Friday, vào **Kết nối → Kênh Admin**, thẻ **Zalo**, dán token, để trống Chat ID, lưu và bật.
3. Nhắn cho bot. Bot trả về mã 4 số.
4. Quay lại Friday, đối chiếu mã, bấm **Cho phép**.

Đây là API chính thức nên tài khoản Zalo của bạn không bị ảnh hưởng.
### [3.17] Slack hoặc WhatsApp thì sao?

| | Slack | WhatsApp |
|---|---|---|
| Cần gì | App tại api.slack.com/apps, lấy hai token xoxb- và xapp- | WhatsApp Business Cloud API của Meta |
| Giới hạn | Không đáng kể | Không dùng được tài khoản cá nhân |
### [0.18] Gửi PDF qua Zalo thì bot đọc được không?
**Tùy lần gửi.** Zalo chuyển kèm tệp thì Friday đọc được PDF, Word, Excel tới 20 MB. Hay gửi tài liệu thì dùng Telegram hoặc tải thẳng lên Friday.

## zalo|Ba kiểu Zalo, đừng nhầm|Cùng tên Zalo nhưng làm ba việc khác nhau.|1
### [3.4] Ba kiểu Zalo khác nhau thế nào?
::: chon
Ai nhắn cho ai?
Bạn nhắn cho Friday|**Kênh Zalo Bot**, xem [cách nối](#/kenh-chat)
Khách nhắn, bot trả lời|**Chatbot Zalo**, xem [cách tạo](#/tao-chatbot)
Friday nhắn thay bạn, bằng nick của bạn|**Zalo cá nhân**, nối theo mục dưới
:::

| | Zalo cá nhân | Kênh Zalo Bot | Chatbot Zalo |
|---|---|---|---|
| Đứng tên | Chính bạn | Bot | Bot |
| Đọc tin cũ, nhắn người khác | Được | Không | Không |
| API chính thức | Không | Có | Có |
| Có thể bị khóa | **Có** | Không | Không |
### [3.2] Nối Zalo cá nhân thế nào?
::: flow
**Mở**|Kết nối → Ứng dụng → Zalo → Kết nối.
**Hiện mã QR**|Đọc cảnh báo trước đã.
**Quét**|Bằng trình quét QR trong Zalo trên điện thoại.
**Xong**|Hiện ở phần Đã kết nối.
:::
> RỦI RO: Zalo không hỗ trợ cách nối này, tài khoản có thể bị hạn chế hoặc khóa. Nên dùng tài khoản phụ, tránh gửi hàng loạt.

## facebook|Facebook: Fanpage và quảng cáo|Biết trước Friday làm được gì, chưa làm được gì.|2
### Friday làm được gì trên Facebook?

| Việc | Được không |
|---|---|
| Đăng bài, trả lời bình luận trên Fanpage | Được, cần Toàn quyền |
| Trả lời Messenger, Instagram | Được, cần tên miền HTTPS |
| Xem số liệu quảng cáo | Được |
| Tạo chiến dịch, tiêu tiền quảng cáo | Không |
| Đăng vào nhóm, trang cá nhân | Bản cài sẵn chưa làm được |
### [3.12] Nối Fanpage để đăng bài, trả lời bình luận
1. Tạo ứng dụng tại [developers.facebook.com](https://developers.facebook.com/apps).
2. Cài **Facebook Trang** từ Friday Store.
3. Dán **App ID** và **App Secret**, bấm **Kết nối**, nhớ chọn các Trang.
4. Muốn đăng bài thì nâng lên **Toàn quyền**.

Thêm Trang mới thì bấm Kết nối lại, chọn thêm Trang và giữ nguyên các Trang cũ.
> LƯU Ý: Bài đã xóa trên Facebook là không lấy lại được.
### [3.13] Friday xem được quảng cáo Meta không?
Được: chi tiêu, hiển thị, lượt bấm, CTR, CPC, chuyển đổi.
1. Tạo app Facebook loại **Business**, để chế độ Development. Bạn phải là quản trị của cả app và tài khoản quảng cáo.
2. Dán App ID và App Secret vào thẻ **Meta Ads (tự tạo app)**, bấm Kết nối.
@noi Tài khoản quảng cáo tuần này tiêu bao nhiêu, hiệu quả thế nào?
### [3.19] Đăng vào nhóm hoặc trang cá nhân được không?
Bản cài sẵn chưa làm được. Nhờ Friday soạn sẵn bài, ảnh và lịch, rồi bạn tự đăng.
### [0.15] Trả lời Messenger và Instagram được không?
Được. Nối thẻ **Facebook Messenger** ở trang Ứng dụng, rồi gắn vào một [chatbot](#/tao-chatbot).

## ban-hang-google|Pancake, Google, Composio, n8n|Số liệu bán hàng và giấy tờ về một chỗ.|2
### Bạn cần nối cái nào?

| Bạn cần | Dùng | Chuẩn bị |
|---|---|---|
| Doanh thu, đơn, tồn kho | **Pancake POS** | Khóa API của cửa hàng |
| Bảng tính | **Google Sheets** | Tệp khóa JSON |
| Gmail, Notion, Slack một lượt | **Composio** | Khóa dạng `ck_...` |
| Tự động hóa có sẵn | **n8n** | n8n đang chạy |
### [3.14] Kết nối Pancake POS
1. Cài **Pancake POS** từ Friday Store, bấm **Kết nối**.
2. Bên Pancake: Cấu hình cửa hàng → Ứng dụng & API → tạo khóa.
3. Dán khóa. Hiện tên cửa hàng là xong.
@noi Hôm nay bán được bao nhiêu, so với hôm qua thế nào?
### [3.15] Kết nối Google Sheets
1. Trang Ứng dụng, thẻ **Google**, chọn **Sheets**.
2. Tạo **service account** theo hướng dẫn trong cửa sổ kết nối.
3. Chia sẻ thư mục Drive cho email của service account đó.
4. Dán tệp khóa JSON và ID thư mục, bấm Kết nối.

Cần cả Gmail, Drive, Docs thì dùng thẻ **Google Workspace**. Thẻ này không chạy trên VPS.
### [3.16] Composio là gì?
Một kết nối mở ra nhiều ứng dụng.
1. Bên Composio: For You → Connect my agent, lấy khóa.
2. Dán khóa vào thẻ Composio trong Friday.
3. Bên Composio: For You → Connect Apps, nối từng ứng dụng.
> LƯU Ý: Toàn quyền ở đây là toàn quyền trên **mọi** ứng dụng đã nối qua Composio.
### [0.16] Kết nối với n8n được không?
Được. Cài n8n từ Friday Store. Nối xong, Friday tự tạo được quy trình bên n8n.
