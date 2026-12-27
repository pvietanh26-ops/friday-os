# Trang chủ fridayos.vn

Trang tĩnh, không cần dựng: chép cả thư mục này (trừ tệp README) lên máy chủ web là chạy. Mở thử: `python3 -m http.server -d friday/trang-chu`.

- `index.html` nội dung, `style.css` kiểu chữ và màu (nền sáng, tối), `app.js` phần động và lệnh cài đặt.
- `img/` ảnh chụp FRIDAY OS 0.795.2 chạy riêng với dữ liệu mẫu (cửa hàng "Trà Mây" không có thật). Khi chụp đã ẩn cảnh báo chưa kết nối AI và đổi nhãn "Javis Core", "Javis Builder" thành "Friday".
- Lệnh cài lấy theo `.github/README.md`. Đổi ở đó thì sửa cả trong `app.js`.
- Thứ tự các phần theo javisos.com, câu chữ viết lại cho FRIDAY. Chân trang ghi nguồn Javis OS (MIT).

## Cảnh cuộn

- Trang dùng bộ máy cuộn trong `scrollcraft/` ([scroll-craft](https://github.com/nateherkai/scroll-craft) của Nate Herk, giấy phép MIT, commit 75d81f7). Giữ nguyên hai tệp này và tệp LICENSE; sửa hiệu ứng ở `app.js` và cuối `style.css`.
- Phần nào ghim màn hình thì có `data-sc-act="pin"` hoặc `"pan"`; `data-sc-span` là độ dài cuộn, tính bằng số màn hình.
- Trang tự chuyển sang bản tĩnh khi người xem tắt chuyển động, tắt JavaScript, hoặc màn hình thấp hơn 540px.
