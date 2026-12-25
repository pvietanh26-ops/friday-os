<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../friday/brand/nguon/FRIDAY-Horizontal-Ivory.svg">
  <img src="../friday/brand/nguon/FRIDAY-Horizontal-Green.svg" width="420" alt="FRIDAY OS">
</picture>

### Đội trợ lý AI chạy trên máy của chính bạn

*Xong việc thứ Sáu. Cuối tuần là của bạn.*

[Cài đặt](#cài-đặt) · [Friday làm được gì](#friday-làm-được-gì) · [Đọc trước khi dùng](#đọc-trước-khi-dùng) · [Hướng dẫn chi tiết](../docs/README.md)

<img src="../friday/brand/anh/khung-chat.jpg" width="100%" alt="Khung trò chuyện của FRIDAY OS: thanh bên trái có Nhiệm vụ, Cộng sự, Chatbot, Zalo Auto; ở giữa là bốn gợi ý để bắt đầu và ô nhập việc">

</div>

Bạn giao việc bằng tiếng Việt, gõ hoặc nói. Friday đọc tài liệu của bạn trước, làm việc, rồi báo lại. Bạn chọn AI nào đứng phía sau (Claude, ChatGPT, Gemini, Grok...) và đổi lúc nào cũng được, còn tài liệu và trí nhớ vẫn nằm trên máy bạn.

FRIDAY OS là phần mềm miễn phí, mã nguồn mở, tách từ [Javis OS](https://github.com/blogminhquy/javis-os) của tác giả Nguyễn Minh Quý. Tôi là Việt Anh, tôi chỉnh lại bản này cho người bán hàng, người tự doanh và chủ doanh nghiệp nhỏ. Chính tôi cũng dùng nó mỗi ngày.

## Friday làm được gì

Về bản chất có ba thứ: **bộ não, đội trợ lý và lịch làm việc.**

**1. Bộ não: chỗ Friday đọc trước khi làm.** Bạn bỏ vào đó thông tin về mình, sản phẩm, khách hàng, cách bạn hay viết. Giống như nấu ăn, đủ nguyên liệu trên bàn rồi mới bật bếp. Bộ não là một thư mục các tệp chữ (Markdown), không có Friday bạn vẫn mở đọc được.

**2. Đội trợ lý: mỗi người một việc.** Một trợ lý soạn bài, một trợ lý trả lời khách, một trợ lý tổng hợp số liệu. Mỗi trợ lý có vai trò và chỉ dẫn riêng, dùng chung bộ não ở trên.

**3. Lịch làm việc: việc lặp lại tự chạy.** Báo cáo cuối ngày, nhắc gọi lại khách, soạn bài theo tuần. Bạn đặt giờ một lần, đến giờ Friday làm và báo cho bạn.

Bạn có thể bắt đầu bằng những câu như:

- "Tóm tắt những việc cần làm hôm nay."
- "Soạn kịch bản video 60 giây về chủ đề này cho tôi."
- "8 giờ sáng mai nhắc tôi gọi lại cho khách."
- "Đọc tệp báo giá này rồi viết tin trả lời khách."

## Bản FRIDAY có gì thêm so với Javis OS

| Phần thêm | Dùng để |
|---|---|
| **Zalo Auto** | Chăm khách qua Zalo cá nhân từ danh sách Excel, thành viên nhóm hoặc khách đã nhắn. Gửi theo chuỗi nhiều ngày, khách trả lời thì dừng. Chiến dịch tạo ra là bản nháp, bạn duyệt mới chạy |
| **Nội dung và duyệt** | Hộp duyệt bài cho Trang Facebook: chấm điểm, sửa, duyệt hoặc loại, hẹn giờ đăng, xem số liệu sau khi đăng |
| **Hạn mức** | Cho người quản lý: đặt mức dùng AI theo tuần cho từng nhân viên, mỗi người một Friday riêng |
| **Giao diện** | Tiếng Việt, màu mực tàu và giấy kem, bốn gợi ý sẵn khi mở khung chat |

Ba plugin đầu cài thêm sau khi cài Friday và **mặc định tắt**. Bạn bật cái mình cần ở trang Plugins.

## Cài đặt

**Cần có trước:**

- Một máy tính Windows 10/11, Mac hoặc máy chủ Linux.
- Một tài khoản AI của bạn: gói Claude, ChatGPT, Grok hay Google đang dùng, hoặc khóa API. Phí AI bạn trả thẳng cho hãng.

### Cách dễ nhất: nhờ AI cài giúp

Mở Claude Code hoặc Codex trên máy bạn rồi dán câu này:

```text
Cài FRIDAY OS trên máy này giúp tôi từ https://github.com/pvietanh26-ops/friday-os
Làm đúng phần "Cài đặt" trong tệp .github/README.md của kho đó. Không dùng Docker.
Cài xong thì mở http://localhost:7777 và báo tôi bước tiếp theo.
```

### Tự cài trên Windows

Mở PowerShell, chạy lần lượt. Máy chưa có Git thì chạy `winget install Git.Git` trước, rồi mở lại PowerShell.

```powershell
cd $HOME
git clone https://github.com/pvietanh26-ops/friday-os.git friday
cd friday
powershell -ExecutionPolicy Bypass -File install.ps1
```

### Tự cài trên Mac hoặc Linux

```bash
cd ~
git clone https://github.com/pvietanh26-ops/friday-os.git friday
cd friday
chmod +x install.sh && ./install.sh
```

Trên Mac, đừng đặt thư mục này trong Desktop hay Documents: macOS chặn chương trình chạy nền đọc hai chỗ đó.

### Mở lần đầu

Vào **http://localhost:7777**. Friday dẫn bạn qua bốn bước: cá nhân hóa, tạo tài khoản, kết nối AI, hoàn tất.

### Cài thêm các plugin của FRIDAY

Chạy trong thư mục `friday`, trên Mac hoặc Linux:

```bash
bash friday/plugins/cai-dat.sh
```

Khởi động lại Friday, rồi vào **Năng lực → Plugins** để bật. Trên Windows tôi chưa kiểm thử bước này.

### Muốn Friday chạy cả khi bạn tắt máy tính

Cài trên máy tính thì tắt máy là Friday nghỉ. Muốn chạy ngày đêm, bạn thuê một máy chủ (VPS) và cài theo phần Linux ở trên. Hướng dẫn thêm nằm ở [DEPLOY.md](../DEPLOY.md), phần cài trực tiếp không dùng Docker.

> [!IMPORTANT]
> Đừng dùng các tệp Docker trong kho này để cài FRIDAY. Chúng tải về bản Javis OS gốc.

## Cập nhật

Trong thư mục `friday`:

```bash
git pull
```

Sau đó chạy lại lệnh cài ở trên để thêm thư viện mới nếu có. Dữ liệu và cài đặt của bạn được giữ nguyên.

Nút **Cập nhật** trong app lấy thẳng bản mới nhất của Javis OS rồi áp lại phần FRIDAY. Bản đó có thể chưa được tôi thử, nên `git pull` là cách chắc hơn.

## Đọc trước khi dùng

- **Friday có toàn quyền trên máy cài nó.** Nó đọc, sửa tệp và chạy lệnh được. Đặt mật khẩu mạnh và bật xác thực hai lớp nếu mở ra Internet.
- **Dữ liệu nằm trên máy bạn, còn câu hỏi thì gửi tới hãng AI bạn chọn,** kèm phần tài liệu cần cho câu hỏi đó. Thông tin mật của khách thì cân nhắc trước khi đưa vào.
- **AI có thể sai.** Giá bán, cam kết, hợp đồng thì bạn đọc lại trước khi gửi.
- **Nhắn Zalo hàng loạt có thể làm tài khoản bị hạn chế hoặc khóa.** Zalo Auto có giới hạn số tin và tự nghỉ khi bị chặn, nhưng rủi ro vẫn còn. Chỉ nhắn người đã biết bạn.
- **Dùng gói thuê bao AI để chạy nền liên tục có thể trái điều khoản của hãng** và bị khóa tài khoản. Chạy nhiều thì nên dùng khóa API.
- **Mỗi ngày phần mềm gửi một mã ngẫu nhiên và số phiên bản về javisos.com** để tác giả gốc đếm số máy, không kèm nội dung của bạn. Tắt ở cuối trang Cài đặt. Chi tiết: [PRIVACY.md](../PRIVACY.md).

## Hướng dẫn từng phần

[Bắt đầu](../docs/01-bat-dau-thiet-lap.md) · [Trò chuyện và giọng nói](../docs/02-tro-chuyen-va-giong-noi.md) · [Trợ lý và quy trình](../docs/07-agents-va-workflows.md) · [Việc định kỳ](../docs/08-viec-dinh-ky.md) · [Chọn model AI](../docs/10-models-va-engine.md) · [Zalo](../docs/12-zalo.md) · [Bộ não và trí nhớ](../docs/13-second-brain-bo-nho-wiki.md) · [Chatbot trả lời khách](../docs/25-chatbot.md) · [Bảo mật](../docs/14-bao-mat-tai-khoan.md) · [Khắc phục sự cố](../docs/17-khac-phuc-su-co.md)

Các bài này do tác giả Javis OS viết. Chỗ nào ghi "Javis", bạn hiểu là Friday.

Phần kỹ thuật của bản FRIDAY (đổi gì so với bản gốc, cách lấy bản mới của tác giả): [friday/README.md](../friday/README.md).

## Muốn có người đi cùng

Cài xong mà chưa biết giao việc gì trước, bạn xem [F.R.I.D.A.Y Community](https://vietanhmentor.com/friday-community/): nhóm học và thực hành trong 6 tháng, có phí, mỗi buổi làm xong một việc trên tài khoản của chính bạn. Bạn tự cài và tự dùng thì vẫn miễn phí.

Gặp lỗi khi cài, bạn báo ở mục [Issues](https://github.com/pvietanh26-ops/friday-os/issues). Nhớ che mật khẩu, khóa API và thông tin khách trong ảnh chụp.

## Giấy phép và lời cảm ơn

Giấy phép [MIT](../LICENSE): bạn được dùng, sửa, chia sẻ, kể cả để kinh doanh, chỉ cần giữ nguyên tệp `LICENSE`.

Cảm ơn anh Nguyễn Minh Quý và những người đóng góp cho [Javis OS](https://github.com/blogminhquy/javis-os). Phần lớn những gì Friday làm được là nhờ nền móng đó. FRIDAY OS là bản tách riêng, không phải sản phẩm chính thức của Javis OS.

Việt Anh · [vietanhmentor.com](https://vietanhmentor.com)
