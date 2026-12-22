# FRIDAY nhiều khách

Bán tài khoản FRIDAY trên một máy chủ: **mỗi khách một FRIDAY riêng**, đăng nhập qua một cổng chung (anh Việt Anh chọn hướng này
ngày 22/12/2026). Lõi FRIDAY không sửa, nên vẫn lấy được bản mới của tác giả Javis OS.

```
Khách ── Caddy (https) ── cổng ──┬── FRIDAY của khách A   (mạng, ổ đĩa, khóa riêng)
                            │    └── FRIDAY của khách B
Mỗi FRIDAY gọi AI bằng khóa API của chính khách đó.
thợ: đọc sổ khách, dựng, dừng, sao lưu container. Cầm Docker, không mở cổng mạng.
```

| File | Làm gì |
|---|---|
| `cong.py` | Đăng nhập, trang quản trị, chuyển tiếp vào đúng bản của khách |
| `tho.py` | Dựng, khóa, sao lưu, khôi phục bản của khách |
| `kho.py` | Sổ khách (SQLite) |
| `goi/` | Ảnh FRIDAY giao cho khách: chat chạy bằng khóa API của khách, kèm plugin Nội dung và duyệt |
| `chan_mang.sh` | Tường lửa: container của khách không chạm được máy chủ và mạng nội bộ |

## Cài

Cần một máy chủ Linux riêng có Docker và một tên miền. Mỗi khách rảnh dùng khoảng 160 đến 200 MB RAM
(đo khi chưa có dữ liệu), lúc làm việc tối đa `FRIDAY_RAM_MB`.

1. Trỏ hai bản ghi DNS loại A về máy chủ: `friday.tencuaban.com` và `*.friday.tencuaban.com`.
2. Trong thư mục này: `cp .env.mau .env && chmod 600 .env`, rồi điền.
3. `./dung_anh.sh` để dựng ảnh FRIDAY.
4. `docker compose up -d --build`
5. `sudo ./chan_mang.sh`, và cho chạy lại sau mỗi lần khởi động máy:

   ```ini
   # /etc/systemd/system/friday-chan-mang.service
   [Unit]
   After=docker.service
   Requires=docker.service
   PartOf=docker.service
   [Service]
   Type=oneshot
   ExecStart=/duong/dan/friday-os/friday/nhieu-khach/chan_mang.sh
   [Install]
   WantedBy=multi-user.target docker.service
   ```
6. `docker compose exec cong python kho.py tao-quan-tri email-cua-anh@...` rồi mở link hiện ra để đặt mật khẩu quản trị.

Thêm khách ở trang quản trị: điền tên, email, địa chỉ riêng. Trang đưa ra một link để gửi khách tự đặt mật khẩu.

## Sao lưu và khôi phục

Mỗi khách được sao lưu mỗi ngày vào `sao-luu/<khách>/`, giữ 7 bản; FRIDAY của khách dừng vài giây lúc chép. Bản sao chứa dữ liệu
riêng của khách và nằm cùng máy chủ, nên hãy chép thêm sang nơi khác. Cũng cần giữ riêng `.env` và ổ `so` (sổ khách).

```bash
docker compose exec tho python tho.py ban-sao shop-an
docker compose exec tho python tho.py khoi-phuc shop-an 20261222-030956
```

Trước khi khôi phục, thợ luôn sao lưu bản đang có.

## AI: tài khoản của khách

Anh Việt Anh chọn ngày 22/12/2026: khách dùng tài khoản AI của khách, không có API chung.

- Khách tạo khóa API ở Claude Console của họ rồi dán vào trang Models trong FRIDAY. Tiền AI khách trả thẳng cho Anthropic. Khóa được
  FRIDAY mã hóa, nằm trong ổ đĩa riêng của khách (và trong bản sao lưu của khách đó). Khách dùng khóa của hãng khác cũng được.
- Chat không chạy bằng gói Claude Pro hay Max. [Anthropic](https://code.claude.com/docs/en/legal-and-compliance) không cho sản phẩm khác
  tự đưa đăng nhập Claude.ai vào hay trung chuyển mã đăng nhập, và nói sản phẩm dùng Agent SDK nên dùng khóa API. Vì vậy cổng chặn các
  nút đăng nhập gói thuê bao trong FRIDAY. Gói ChatGPT, Grok, Google cũng chặn, vì chưa rà điều khoản của ba hãng đó.
- Khách có gói Claude vẫn dùng được trong tab Terminal: gõ `claude` rồi đăng nhập thẳng với Anthropic. Đăng nhập này nằm ở chỗ riêng,
  chat FRIDAY không dùng tới, và không vào bản sao lưu.
- Ảnh cài sẵn Claude Code, nên người vận hành phải đồng ý
  [Commercial Terms](https://www.anthropic.com/legal/commercial-terms) của Anthropic, giữ Claude Code nguyên bản và không trả hộ hay bán
  lại lượng dùng Claude.

## Chưa có

- Khách tự đăng ký, thanh toán phí FRIDAY, gửi email tự động, nhiều người trong một khách, xóa hẳn dữ liệu khách.
- Đăng nhập 2 lớp ở cổng.
- Container không phải máy ảo: lỗi nhân Linux hay Docker có thể phá vách ngăn. Cập nhật máy chủ đều đặn, và rà soát bảo mật trước khi mở bán.
- Let's Encrypt giới hạn số chứng chỉ mới mỗi tuần cho một tên miền; thêm nhiều khách cùng lúc thì chuyển sang chứng chỉ wildcard.
- Lệnh `javis` ở máy khách và khóa API của FRIDAY chưa đi qua cổng được.

## Kiểm thử

```bash
python -m unittest discover -s friday/nhieu-khach/tests
```
