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

`docker-compose.yml` dùng cho máy chủ Hostinger có Traefik. Khi khởi động, container tải thư mục này từ nhánh `friday` trên GitHub rồi phát bằng nginx. Sửa trang xong thì gộp vào `friday` và khởi động lại container; tải lỗi thì giữ bản đang có.

1. Ở Tenten, trỏ bản ghi A của `fridayos.vn` và `www` về IP máy chủ.
2. hPanel > VPS > Docker Manager > Compose > URL: `https://raw.githubusercontent.com/pvietanh26-ops/friday-os/friday/friday/trang-chu/docker-compose.yml`
3. Deploy, rồi mở https://fridayos.vn.
