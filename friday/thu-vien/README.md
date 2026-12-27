# Thư viện Friday (library.fridayos.vn)

Trang tĩnh, không cần máy chủ riêng hay cơ sở dữ liệu. Nội dung là tệp chữ, một lệnh dựng thành trang.

```bash
python3 friday/thu-vien/build.py          # dựng ra friday/thu-vien/dist/
python3 friday/thu-vien/build.py --kiem   # chỉ kiểm nội dung
python3 -m http.server 8099 -d friday/thu-vien/dist   # xem thử ở http://localhost:8099
```

## Đưa lên library.fridayos.vn

`docker-compose.yml` dùng cho máy chủ Hostinger có Traefik. Khi khởi động, máy chủ tải mã từ nhánh `friday` trên GitHub, tự dựng trang rồi phát bằng nginx. Lúc thư viện chưa được gộp vào `friday` thì lấy nhánh đang làm.

1. Ở Tenten, tạo bản ghi A tên `library` trỏ về IP máy chủ.
2. hPanel > VPS > Docker Manager > Compose > URL: `https://raw.githubusercontent.com/pvietanh26-ops/friday-os/friday/friday/thu-vien/docker-compose.yml`
3. Deploy, rồi mở https://library.fridayos.vn.

Sửa bài xong thì gộp vào `friday` và khởi động lại dự án `fridayos-library` trong Docker Manager. Tải hoặc dựng lỗi thì giữ bản đang có. Máy chủ khác: chép toàn bộ `dist/` vào thư mục web, đường dẫn dùng dấu `#` nên không cần cấu hình chuyển hướng.

## Sửa nội dung

Trang có hai khu, mỗi khu một thư mục, một màu và một mục lục riêng (khai báo ở `KHU` trong `build.py`):

- `noi-dung/friday/`: Friday OS, màu xanh.
- `noi-dung/claude/`: Claude (Duet & Code), màu cam.

Mỗi tệp là một phần, xếp theo số ở đầu tên. Số bài tự đánh lại khi dựng. Viết ngắn, xưng "tôi", gọi "bạn", ưu tiên sơ đồ và bảng.

| Viết | Ra |
|---|---|
| `# Tên phần\|Mô tả` | Phần |
| `## duong-dan\|Tên bài\|Câu dẫn\|Số phút` | Bài. Đừng đổi `duong-dan` khi đã công bố, link cũ sẽ hỏng |
| `### [1.4] Câu hỏi` | Mục. `[1.4]` là số câu trong cẩm nang gốc (nhóm thứ hai, câu thứ năm), mục viết mới thì bỏ |
| `1. ` và `- ` | Các bước, danh sách |
| `> LƯU Ý: `, `> MẸO: `, `> RỦI RO: ` | Khung ghi nhớ |
| `@noi câu` | Câu mẫu để nhắn Friday hoặc Claude, có nút chép |
| `@cau câu dài ==chỗ tô==` | Câu lớn, chỗ tô được quét màu khi cuộn tới |
| `[chữ](#/duong-dan)`, `[chữ](#/duong-dan/muc)` | Link sang bài khác, hoặc tới đúng một mục |
| `::: cards` ... `:::` | Thẻ. Mỗi dòng `Tên\|Chữ` |
| `::: flow` | Các bước nối nhau. Mỗi dòng `Tên\|Chữ` |
| `::: chay` | Các bước sáng dần, có nút xem lại. Mỗi dòng `Tên\|Chữ` |
| `::: canh tên` | Hoạt cảnh vẽ sẵn trong `canh.py`, chạy khi cuộn tới. Mỗi dòng `Tên bước\|Chữ`, số dòng bằng số bước của cảnh |
| `::: vaora` | Vào, xử lý, ra. Dòng `vao\|chữ`, `giua\|tên\|chữ`, `ra\|chữ` |
| `::: chon` | Chọn nhánh. Dòng đầu là câu hỏi, các dòng sau `nếu\|thì` |

Lệnh dựng dừng lại nếu khu Friday OS thiếu câu gốc nào, link nội bộ hỏng, có gạch ngang dài, hoặc có tên đã bỏ khỏi trang (`CAM` trong `build.py`).

## Hiệu ứng cuộn

Vật trên trang bật lên lần lượt khi cuộn tới, chữ đậm được quét màu, hoạt cảnh chạy khi thấy được một nửa và dừng khi cuộn qua. Máy bật "giảm chuyển động" thì trang hiện đủ ngay, không chạy gì. Phần chạy nằm trong `mau/app.js` (`hieuUng`), hình vẽ trong `canh.py`.

## Nguồn

- Friday OS: viết lại từ cẩm nang hỏi đáp Javis OS (đọc ngày 27/12/2026, 79 trong 92 câu, bỏ 13 câu về khóa học, video, cộng đồng) và `docs/` của kho này, đối chiếu với bản FRIDAY.
- Claude: tự viết theo tài liệu chính thức của Anthropic (code.claude.com/docs, claude.com, đọc ngày 27/12/2026). Thứ tự chủ đề và cách trình bày tham khảo nhatanh.ai/claude-zero, không chép chữ, câu mẫu hay hình của khóa đó.
- Giá, tên model và tên nút hay đổi, xem lại trước khi công bố.
- Phông Be Vietnam Pro theo giấy phép OFL (`mau/phong/OFL.txt`).
