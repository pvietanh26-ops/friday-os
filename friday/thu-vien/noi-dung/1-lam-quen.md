# Làm quen|Friday là gì, tốn bao nhiêu, nên chạy ở đâu

## friday-la-gi|Friday là gì, làm được gì|Một đội trợ lý AI chạy trên máy của chính bạn, nhớ được việc của bạn.|3
### [2.0] Friday là gì, làm được những việc gì?
Friday là hệ điều hành cho các trợ lý AI. Bạn giao việc bằng tiếng Việt, gõ hoặc nói. Friday đọc tài liệu của bạn trước, làm việc, rồi báo lại.
- **Soạn nội dung:** bài đăng, kịch bản, email, tin trả lời khách.
- **Đọc số liệu thật** từ những công cụ bạn đã nối: cửa hàng, quảng cáo, bảng tính.
- **Nhắc hẹn và làm việc lặp lại** theo giờ bạn đặt.
- **Chạy việc dài ở phía sau** trong lúc bạn làm việc khác.

Khác biệt lớn nhất so với khung chat thông thường là **trí nhớ lâu dài**. Friday có một bộ não riêng, không quên sau mỗi cuộc trò chuyện.
@noi Tóm tắt những việc cần làm hôm nay.
### Ba phần của Friday
::: cards
**Bộ não**|Nơi chứa tài liệu về bạn, sản phẩm, khách hàng và cách bạn viết. Friday đọc chỗ này trước khi làm.
**Đội trợ lý**|Mỗi trợ lý một việc: soạn bài, trả lời khách, tổng hợp số liệu. Tất cả dùng chung bộ não.
**Lịch làm việc**|Việc lặp lại đặt giờ một lần. Đến giờ Friday làm và báo cho bạn.
:::
### Friday và Javis OS liên quan thế nào?
FRIDAY OS là bản do Phạm Việt Anh chỉnh lại từ **Javis OS**, phần mềm mã nguồn mở của tác giả Nguyễn Minh Quý. Phần lõi giống nhau. Bản Friday có giao diện riêng, thêm [Zalo Auto](#/zalo-auto), [Nội dung và duyệt](#/noi-dung-duyet) và [Hạn mức](#/han-muc).
> LƯU Ý: Bạn sẽ gặp chữ "javis" ở tên tệp, tên lệnh và biến cấu hình như JAVIS_PORT. Đó là tên kỹ thuật được giữ nguyên để phần mềm chạy đúng. Khi gõ, bạn gõ y như vậy.
@doc README.md|Mục lục tài liệu gốc

## chi-phi|Chi phí và gói AI cần có|Phần mềm miễn phí. Bạn chỉ trả tiền cho AI, và cho máy chủ nếu thuê.|3
### [0.8] Friday có miễn phí không?
Có. Friday và Javis OS đều dùng giấy phép MIT: được dùng, sửa, chia sẻ, kể cả để kinh doanh, miễn là giữ nguyên tệp LICENSE.

| Khoản | Ai cần | Trả cho ai |
|---|---|---|
| Phần mềm Friday | Mọi người | Miễn phí |
| Gói AI hoặc khóa API | Mọi người | Trả thẳng cho hãng AI bạn chọn |
| Máy chủ (VPS) | Chỉ khi muốn chạy ngày đêm | Nhà cung cấp máy chủ |
### [0.7] Cần mua gói AI nào?
Bắt đầu bằng **gói Claude 20 USD mỗi tháng** là đủ. Bạn có sẵn ChatGPT trả phí thì dùng luôn cũng được, vì Friday không gắn với một hãng nào.

Đăng ký Claude tại [claude.ai](https://claude.ai). Dùng nhiều rồi hãy tính chuyện nâng gói.
### [0.21] Có gói Gemini trả phí thì dùng được không?
Được, qua **Antigravity CLI** của Google. Đây là cách nâng cao, phải tự gõ lệnh để đăng nhập. Người mới nên bắt đầu với Claude hoặc ChatGPT.
> RỦI RO: Google ghi rõ gói cá nhân không hỗ trợ việc gọi Antigravity từ ứng dụng khác, và đã có người dùng Javis bị khóa. Đừng dùng tài khoản Google chính. Muốn chắc chắn thì dùng khóa API Gemini hoặc OpenRouter.
@doc 10-models-va-engine.md|Models và engine

## chuan-bi|Chuẩn bị trước khi cài|Bốn thứ cần có, và cấu hình máy tối thiểu.|2
### [0.6] Cần chuẩn bị những gì?
1. **Máy tính có mạng ổn định.**
2. **Một tài khoản Claude hoặc ChatGPT trả phí.** Có cả hai càng tốt, vì tài khoản này hết lượt còn tài khoản kia.
3. **Vài tài liệu của bạn:** bài viết, ghi chú, thông tin sản phẩm. Tệp .md là tốt nhất.
4. **Khoảng hai buổi tối** để vừa cài vừa thực hành.
### [1.1] Máy cần cấu hình gì?
Friday chạy trên **Windows 10/11, Mac hoặc Linux**. Máy cần Python 3.12 trở lên và Node.js bản LTS. Bộ cài tự lo hai thứ này, bạn không phải cài tay.

Ngoài ra cần một bộ não AI: tài khoản trả phí hoặc khóa API.
@doc 01-bat-dau-thiet-lap.md|Bắt đầu và thiết lập

## may-hay-vps|Máy tính cá nhân hay VPS|Mới bắt đầu thì cài trên máy tính. Cần chạy ngày đêm thì thuê VPS.|3
### [1.9] Nên cài ở đâu?
VPS là một máy tính thuê trên mạng, luôn bật.

| | Máy tính của bạn | VPS |
|---|---|---|
| Hợp với | Người mới, dùng hằng ngày | Cần Friday chạy ngày đêm |
| Khi tắt máy tính | Friday cũng nghỉ | Friday vẫn chạy |
| Vào từ điện thoại, nơi khác | Phải thiết lập thêm | Vào bằng một đường link |
| Mở ứng dụng trên máy bạn | Được | Không |
| Chi phí thêm | Không | Tiền thuê hằng tháng |

**Gợi ý:** cài trên máy tính trước, quen tay rồi mới chuyển lên VPS. Dùng cả hai cũng được: bật [sao lưu GitHub](#/sao-luu) ở hai nơi, dữ liệu tự khớp với nhau.
### [1.4] Mua VPS Hostinger thì chọn gói nào?
- **Gói rẻ nhất** của dòng VPS là đủ để bắt đầu.
- **Hệ điều hành:** Ubuntu bản mới nhất. Các mục khác để mặc định.
- **Không cần mua gói backup.** Bạn sao lưu bộ não lên GitHub miễn phí.
@video 8j_ZfRC_yCk|Bài 06: Mua VPS để cài
