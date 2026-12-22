# FRIDAY nhiều khách

Bán tài khoản FRIDAY trên một máy chủ: **mỗi khách một FRIDAY riêng**, đăng nhập qua một cổng chung (anh Việt Anh chọn hướng này
ngày 22/12/2026). Lõi FRIDAY không sửa, nên vẫn lấy được bản mới của tác giả Javis OS.

```
Khách ── Caddy (https) ── cổng ──┬── FRIDAY của khách A   (mạng, ổ đĩa, khóa riêng)
                            │    └── FRIDAY của khách B
                            └── AI trả theo lượng dùng   (khóa thật chỉ nằm ở cổng)
thợ: đọc sổ khách, dựng, dừng, sao lưu container. Cầm Docker, không mở cổng mạng.
```

| File | Làm gì |
|---|---|
| `cong.py` | Đăng nhập, trang quản trị, chuyển tiếp vào đúng bản của khách |
| `ai.py` | Kiểm hạn mức, gọi AI, tính tiền từng lượt |
| `tho.py` | Dựng, khóa, sao lưu, khôi phục bản của khách |
| `kho.py` | Sổ khách (SQLite) |
| `goi/` | Ảnh FRIDAY giao cho khách: nối sẵn vào cổng AI, kèm plugin Nội dung và duyệt |
| `chan_mang.sh` | Tường lửa: container của khách không chạm được máy chủ và mạng nội bộ |

## Cài

Cần một máy chủ Linux riêng có Docker, một tên miền và khóa API của nhà cung cấp AI. Mỗi khách rảnh dùng khoảng 160 đến 200 MB RAM
(đo khi chưa có dữ liệu), lúc làm việc tối đa `FRIDAY_RAM_MB`.

1. Trỏ hai bản ghi DNS loại A về máy chủ: `friday.tencuaban.com` và `*.friday.tencuaban.com`.
2. Trong thư mục này: `cp .env.mau .env && chmod 600 .env`, rồi điền. `FRIDAY_AI_MODEL` là tên model đúng như nhà cung cấp ghi.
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

Thêm khách ở trang quản trị: điền tên, email, địa chỉ riêng, hạn mức. Trang đưa ra một link để gửi khách tự đặt mật khẩu.

## Sao lưu và khôi phục

Mỗi khách được sao lưu mỗi ngày vào `sao-luu/<khách>/`, giữ 7 bản; FRIDAY của khách dừng vài giây lúc chép. Bản sao chứa dữ liệu
riêng của khách và nằm cùng máy chủ, nên hãy chép thêm sang nơi khác. Cũng cần giữ riêng `.env` và ổ `so` (sổ khách).

```bash
docker compose exec tho python tho.py ban-sao shop-an
docker compose exec tho python tho.py khoi-phuc shop-an 20261222-030956
```

Trước khi khôi phục, thợ luôn sao lưu bản đang có.

## Hạn mức AI

- Tính theo tháng, giờ Việt Nam. Trước mỗi lượt cổng giữ trước số tiền tối đa của lượt đó, nên nhiều lượt cùng lúc không vượt hạn mức
  quá phần sai số ước lượng token.
- Giá lấy từ danh mục của nhà cung cấp. Model không có giá thì không bán. Tiền là giá vốn, chưa có phần lời.
- Khách tự đăng nhập gói Claude, ChatGPT hay khóa API của chính họ trong trang Models thì phần đó không đi qua cổng.

## Chưa có

- Khách tự đăng ký, thanh toán, gửi email tự động, nhiều người trong một khách, xóa hẳn dữ liệu khách.
- Đăng nhập 2 lớp ở cổng.
- Container không phải máy ảo: lỗi nhân Linux hay Docker có thể phá vách ngăn. Cập nhật máy chủ đều đặn, và rà soát bảo mật trước khi mở bán.
- Let's Encrypt giới hạn số chứng chỉ mới mỗi tuần cho một tên miền; thêm nhiều khách cùng lúc thì chuyển sang chứng chỉ wildcard.
- Lệnh `javis` ở máy khách và khóa API của FRIDAY chưa đi qua cổng được.

## Kiểm thử

```bash
python -m unittest discover -s friday/nhieu-khach/tests
```
