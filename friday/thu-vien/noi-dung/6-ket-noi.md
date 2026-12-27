# Kết nối|Nối Friday với công cụ bạn đang dùng

## ket-noi|Nối ứng dụng và ba mức quyền|Nối một lần, mọi bộ não AI dùng chung.|4
### [3.0] Thêm một kết nối mới thế nào?
Kết nối (tên kỹ thuật là MCP) giúp Friday đọc số liệu thật và làm việc thật trên công cụ của bạn.
1. Mở **Kết nối → Ứng dụng**.
2. Dịch vụ có sẵn như Zalo, Google, Composio: bấm **Kết nối**. Dịch vụ khác như Pancake POS, Facebook, Meta Ads, Slack: tìm trong **Friday Store**, bấm **Cài đặt** trước.
3. Dán khóa API hoặc quét mã QR theo hướng dẫn. Đúng thì tài khoản hiện ở phần **Đã kết nối**.

Dịch vụ chưa có trong kho thì dùng mục tự thêm, dành cho người biết kỹ thuật.
### [3.1] Ba mức quyền khác nhau thế nào?
Mỗi tài khoản đã nối có một mức quyền. Friday chặn thật ở phía máy chủ.

| Mức | Được làm | Bị chặn |
|---|---|---|
| **Chỉ đọc** | Xem số liệu | Mọi thay đổi |
| **Ghi nháp** | Sửa dữ liệu thường | Tiền, đơn hàng, gửi tin |
| **Toàn quyền** | Tạo đơn, gửi tin, đăng bài | Không chặn |

Đổi mức: bấm vào tài khoản ở phần Đã kết nối, chọn **Đổi quyền**. Friday không tự nâng quyền. Thấy báo "đang ở mức quyền hạn chế" thì đó là chặn đúng.
> MẸO: Để **Chỉ đọc** lúc đầu. Khi tin tưởng một việc cụ thể thì mới nâng.
### [3.18] Nối nhiều shop, nhiều tài khoản được không?
Được. Bấm **+ Thêm tài khoản** trên thẻ dịch vụ rồi dán khóa hoặc quét QR. Mỗi tài khoản bật tắt và phân quyền riêng.

Đặt tên tài khoản theo tên shop để dễ gọi khi nhắn. Riêng Fanpage thì bấm **Kết nối lại** để chọn thêm Trang.
@doc 09-mcp-va-so-lieu.md|Kết nối và số liệu

## kenh-chat|Nhắn Friday qua Telegram, Zalo và kênh khác|Giao việc cho Friday ngay trong ứng dụng nhắn tin.|6
### [3.6] Bật bot Telegram thế nào?
1. Trong Telegram, mở **@BotFather**, gõ `/newbot`, đặt tên và username kết thúc bằng "bot". Chép chuỗi token.
2. Trong Friday, vào **Kết nối → Kênh Admin**, thẻ **Telegram**, dán token.
3. Ô Chat ID: mở **@userinfobot** để lấy số của bạn rồi dán vào. Hoặc để trống, nhắn cho bot một câu, rồi bấm **Cho phép** ở dòng có tên bạn.
4. Bấm **Lưu và bật kênh**. Hiện "Bot đang nhận tin" là dùng được.

Bạn gửi được ảnh, tệp, tin thoại, và gõ lệnh nhanh như `/status`, `/stop`, `/reset`.
> LƯU Ý: Ai cầm token là điều khiển được bot. Đừng gửi token cho người khác.
@video HRb2AW01-6s|Bài 05: Kết nối kênh chat
### [3.3] Nhắn Friday qua Zalo thế nào?
Dùng **Kênh Zalo Bot**, là API chính thức nên không có rủi ro khóa tài khoản.
1. Trong Zalo, tìm Official Account **Zalo Bot Manager**, chọn **Tạo bot**. Tên bot phải bắt đầu bằng chữ "Bot".
2. Chép token Zalo gửi về.
3. Trong Friday, vào **Kết nối → Kênh Admin**, thẻ **Zalo**, dán token, để trống ô Chat ID, lưu và bật.
4. Nhắn cho bot một câu. Bot trả về mã 4 số.
5. Quay lại Friday, đối chiếu mã rồi bấm **Cho phép**.
### [3.17] Slack hoặc WhatsApp thì sao?
Cả hai đều dùng được, nhận ảnh, tài liệu và tin thoại.

| | Slack | WhatsApp |
|---|---|---|
| Cần gì | Tạo app tại api.slack.com/apps, lấy hai token xoxb- và xapp- | WhatsApp Business Cloud API của Meta |
| Tên miền HTTPS | Không cần | Bắt buộc |
| Giới hạn | Không có giới hạn đặc biệt | Chỉ nhắn tự do trong 24 giờ kể từ tin cuối của khách. Không dùng được tài khoản cá nhân |
### [0.18] Gửi PDF qua Zalo thì bot đọc được không?
**Tùy lần gửi.** Khi Zalo chuyển kèm đường dẫn tệp thì Friday đọc được PDF, Word, Excel tới 20 MB. Khi Zalo không chuyển, bot sẽ báo lại. Cần gửi tài liệu thường xuyên thì dùng Telegram hoặc tải thẳng lên Friday trên web.
@doc 11-telegram.md|Telegram
@doc 26-kenh-zalo-bot.md|Kênh Zalo Bot
@doc 29-slack-whatsapp.md|Slack và WhatsApp

## zalo|Ba kiểu Zalo, đừng nhầm|Zalo cá nhân, kênh Zalo Bot và chatbot Zalo làm ba việc khác nhau.|4
### [3.4] Ba kiểu Zalo khác nhau thế nào?

| | Zalo cá nhân | Kênh Zalo Bot | Chatbot Zalo |
|---|---|---|---|
| Là ai | Chính bạn | Một bot riêng | Một bot riêng, đứng tên trợ lý |
| Để làm gì | Friday thao tác thay bạn | **Bạn** nhắn cho Friday | **Khách** nhắn cho Friday |
| Đọc tin cũ, nhắn người khác | Được | Không | Không |
| API | Không chính thức | Chính thức | Chính thức |
| Rủi ro khóa tài khoản | **Có** | Không | Không |

Dùng cả ba cùng lúc cũng được.
### [3.2] Nối Zalo cá nhân thế nào?
1. Vào **Kết nối → Ứng dụng**, tìm **Zalo**, bấm **Kết nối**.
2. Đọc cảnh báo rủi ro, bấm **Hiện mã QR**.
3. Trên điện thoại, dùng trình quét QR trong ứng dụng Zalo để quét.
4. Tài khoản hiện ở phần **Đã kết nối** là xong.
> RỦI RO: Cách nối này dùng API không chính thức, Zalo không hỗ trợ. Tài khoản có thể bị hạn chế hoặc khóa. Nên dùng tài khoản phụ và tránh gửi hàng loạt.
@doc 12-zalo.md|Zalo cá nhân

## facebook|Facebook: Fanpage và quảng cáo|Đăng bài, trả lời bình luận, đọc số liệu quảng cáo.|5
### [3.12] Nối Fanpage để đăng bài, trả lời bình luận
1. Tạo một ứng dụng tại [developers.facebook.com](https://developers.facebook.com/apps). Đã có app cho Meta Ads thì dùng lại được.
2. Cài kết nối **Facebook Trang** từ Friday Store.
3. Dán **App ID** và **App Secret**, bấm **Kết nối**. Khi Facebook hỏi quyền, nhớ chọn các Trang.
4. Mặc định là Chỉ đọc. Muốn đăng, sửa bài hay trả lời bình luận thì nâng **Toàn quyền**.

Thêm Trang mới thì bấm Kết nối lại, chọn thêm Trang và giữ nguyên các Trang cũ.
> LƯU Ý: Xóa bài trên Facebook là không lấy lại được.
### [3.13] Friday xem được quảng cáo Meta không?
Được, và **chỉ xem**: chiến dịch, chi tiêu, hiển thị, lượt bấm, CTR, CPC, chuyển đổi. Friday không tạo chiến dịch và không tiêu tiền của bạn.
1. Tạo app Facebook loại **Business**, để ở chế độ Development. Bạn phải là quản trị của cả app và tài khoản quảng cáo.
2. Dán App ID và App Secret vào thẻ **Meta Ads (tự tạo app)**, bấm Kết nối.

Thẻ Meta Ads dùng MCP chính chủ hiện chưa được Meta mở cho mọi người, báo lỗi là bình thường.
@noi Tài khoản quảng cáo tuần này tiêu bao nhiêu, hiệu quả thế nào?
### [3.19] Đăng vào nhóm hoặc trang cá nhân được không?
Bản cài sẵn **chưa làm được**, chỉ đăng lên Fanpage đã nối. Với nhóm và trang cá nhân, nhờ Friday soạn sẵn bài, ảnh và lịch, rồi bạn tự đăng.
### [0.15] Trả lời Messenger và Instagram được không?
Được. Nối thẻ **Facebook Messenger** ở trang Ứng dụng, cần Friday chạy trên tên miền HTTPS. Sau đó gắn kênh vừa nối vào một [chatbot](#/tao-chatbot).
@doc 31-messenger-tung-buoc.md|Nối Messenger từng bước
@doc 31-messenger.md|Messenger và Instagram

## ban-hang-google|Pancake, Google Sheets, Composio, n8n|Các công cụ bán hàng và văn phòng hay dùng.|5
### [3.14] Kết nối Pancake POS
1. Trong **Friday Store**, tìm Pancake POS, bấm **Cài đặt**, rồi bấm **Kết nối**.
2. Trong Pancake POS: Cấu hình cửa hàng → Ứng dụng & API → tạo khóa API.
3. Dán khóa vào Friday. Hiện tên cửa hàng là xong.

Mặc định Chỉ đọc: xem doanh thu, đơn, khách, tồn kho.
@noi Hôm nay bán được bao nhiêu, so với hôm qua thế nào?
### [3.15] Kết nối Google Sheets
1. Ở trang Ứng dụng, thẻ **Google**, chọn dịch vụ **Sheets**.
2. Tạo **service account** trong Google Cloud theo hướng dẫn trong cửa sổ kết nối.
3. Chia sẻ thư mục Drive cho email của service account đó.
4. Dán nội dung tệp khóa JSON và ID thư mục, bấm Kết nối.

Cần cả Gmail, Drive, Docs và Sheets thì dùng thẻ **Google Workspace**. Thẻ này cần máy có màn hình, không chạy trên VPS.
### [3.16] Composio là gì?
Composio là **một kết nối mở ra nhiều ứng dụng**: Gmail, Notion, Sheets, GitHub, Slack.
1. Trong Composio, vào For You → Connect my agent, lấy khóa dạng `ck_...`.
2. Dán khóa vào thẻ Composio trong Friday.
3. Nối từng ứng dụng ở For You → Connect Apps bên Composio.
> LƯU Ý: Toàn quyền ở đây nghĩa là Friday làm được mọi thứ trên mọi ứng dụng đã nối qua Composio. Cân nhắc kỹ trước khi nâng.
### [0.16] Kết nối với n8n được không?
Được. Cài n8n từ Friday Store. Nối xong, Friday có thể tự tạo quy trình bên n8n cho bạn.
@doc 09-mcp-va-so-lieu.md|Kết nối và số liệu
