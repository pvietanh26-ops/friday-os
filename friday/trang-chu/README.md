# Trang chủ fridayos.vn

Trang tĩnh, không cần dựng: chép cả thư mục này (trừ tệp README) lên máy chủ web là chạy. Mở thử: `python3 -m http.server -d friday/trang-chu`.

- `index.html` nội dung, `style.css` kiểu chữ và màu (nền sáng, tối), `app.js` phần động và lệnh cài đặt.
- `img/` ảnh chụp FRIDAY OS 0.795.2 chạy riêng với dữ liệu mẫu (cửa hàng "Trà Mây" không có thật). Khi chụp đã ẩn cảnh báo chưa kết nối AI và đổi nhãn "Javis Core", "Javis Builder" thành "Friday".
- Lệnh cài lấy theo `.github/README.md`. Đổi ở đó thì sửa cả trong `app.js`.
- Thứ tự các phần theo javisos.com, câu chữ viết lại cho FRIDAY. Trang không nhắc tên dự án gốc; chân trang dẫn tới tệp LICENSE có tên tác giả gốc, đừng bỏ dòng đó.

## Cảnh cuộn

- Trang dùng bộ máy cuộn trong `scrollcraft/` ([scroll-craft](https://github.com/nateherkai/scroll-craft) của Nate Herk, giấy phép MIT, commit 75d81f7). Giữ nguyên hai tệp này và tệp LICENSE; sửa hiệu ứng ở `app.js` và cuối `style.css`.
- Phần nào ghim màn hình thì có `data-sc-act="pin"` hoặc `"pan"`; `data-sc-span` là độ dài cuộn, tính bằng số màn hình.
- Trang tự chuyển sang bản tĩnh khi người xem tắt chuyển động, tắt JavaScript, hoặc màn hình thấp hơn 540px.

## Đưa lên fridayos.vn

Máy chủ dùng Caddy cài thẳng, đang chạy cả trang của khách. Chỉ thêm khối trong tệp `Caddyfile` ở đây, không sửa các khối khác.

1. Bản ghi A của `fridayos.vn` và `www` ở Tenten đã trỏ về máy chủ (27/12/2026).
2. Trên máy chủ (hPanel > VPS > Web console), chạy bằng quyền root:
   `curl -fsSL https://raw.githubusercontent.com/pvietanh26-ops/friday-os/friday/friday/trang-chu/dua-len.sh | bash`
3. Tập lệnh chép trang vào `/usr/share/friday-web`, sao lưu Caddyfile, thêm khối, kiểm tra rồi mới reload. Cấu hình lỗi thì tự trả lại như cũ. Sửa trang xong, gộp vào `friday` rồi chạy lại lệnh này để cập nhật.
4. Mở https://fridayos.vn và một trang của khách để chắc cả hai còn chạy.
