# Thư viện Friday (library.fridayos.vn)

Trang tĩnh, không cần máy chủ riêng hay cơ sở dữ liệu. Nội dung là tệp chữ, một lệnh dựng thành trang.

```bash
python3 friday/thu-vien/build.py          # dựng ra friday/thu-vien/dist/
python3 friday/thu-vien/build.py --kiem   # chỉ kiểm nội dung
python3 -m http.server 8099 -d friday/thu-vien/dist   # xem thử ở http://localhost:8099
```

## Đưa lên library.fridayos.vn

Máy chủ đang chạy Caddy, không có Docker. Mở dòng lệnh của máy chủ (hPanel > VPS > Web console) rồi chạy:

```bash
curl -fsSL https://raw.githubusercontent.com/pvietanh26-ops/friday-os/friday/friday/thu-vien/dua-len.sh | bash
```

Lệnh này tải mã, dựng trang vào thư mục mới trong `/usr/share/friday-library`, rồi mới chuyển sang bản mới. Lần đầu nó thêm một khối `library.fridayos.vn` vào Caddyfile, có sao lưu và kiểm tra trước. Sửa bài xong thì chạy lại lệnh đó. Muốn lấy nhánh khác: thêm tên nhánh, `bash -s -- ten-nhanh`.

Quay lại bản cũ: `ln -sfn <tên bản> /usr/share/friday-library/web`. Máy chủ khác: chép toàn bộ `dist/` vào thư mục web, đường dẫn dùng dấu `#` nên không cần cấu hình chuyển hướng.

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
| `@video link\|tên\|mô tả` | Khung video YouTube (cả Shorts) hoặc Google Drive, bấm mới tải. Mô tả có thể bỏ |
| `::: cards` ... `:::` | Thẻ. Mỗi dòng `Tên\|Chữ` |
| `::: flow` | Các bước nối nhau. Mỗi dòng `Tên\|Chữ` |
| `::: chay` | Các bước sáng dần, có nút xem lại. Mỗi dòng `Tên\|Chữ` |
| `::: canh tên` | Hoạt cảnh vẽ sẵn trong `canh.py`, chạy khi cuộn tới. Mỗi dòng `Tên bước\|Chữ`, số dòng bằng số bước của cảnh |
| `::: vaora` | Vào, xử lý, ra. Dòng `vao\|chữ`, `giua\|tên\|chữ`, `ra\|chữ` |
| `::: chon` | Chọn nhánh. Dòng đầu là câu hỏi, các dòng sau `nếu\|thì` |

Lệnh dựng dừng lại nếu khu Friday OS thiếu câu gốc nào, link nội bộ hỏng, có gạch ngang dài, hoặc có tên đã bỏ khỏi trang (`CAM` trong `build.py`).

## Hỏi đáp và Buổi học

- Trang Hỏi đáp tự gom từ các mục có số câu gốc (`[1.4]`) trong khu Friday OS. Sửa ở bài thì trang này đổi theo, không viết hai lần.
- Buổi học chỉ dành cho thành viên. Danh sách nằm trên máy chủ ở `/etc/friday-library/buoi-hoc.md`, không để trong kho mã công khai này. Trang chỉ có ô mật khẩu, đúng mật khẩu Caddy mới trả danh sách.
- Đặt hoặc đổi mật khẩu: gõ `friday-mat-khau` trên máy chủ. Chưa đặt thì không ai vào được.
- Thêm buổi: sửa tệp trên rồi chạy lại lệnh đưa lên. Buổi mới tự lên đầu. Video YouTube, Google Drive phát ngay trên trang, link khác mở thẻ mới. Mẫu:

```
## 27/12/2026 20:00|K1 · Buổi 1|Tên buổi học|https://youtu.be/...
- Ý chính thứ nhất
- Ý chính thứ hai
```

Mật khẩu chỉ khóa trang này. Ai đã có link Google Drive vẫn mở thẳng video được, muốn chặn thì đổi quyền chia sẻ trên Drive.

## Hiệu ứng cuộn

Vật trên trang bật lên lần lượt khi cuộn tới, chữ đậm được quét màu, hoạt cảnh chạy khi thấy được một nửa và dừng khi cuộn qua. Máy bật "giảm chuyển động" thì trang hiện đủ ngay, không chạy gì. Phần chạy nằm trong `mau/app.js` (`hieuUng`), hình vẽ trong `canh.py`.

## Nguồn

- Friday OS: viết lại từ cẩm nang hỏi đáp Javis OS (đọc ngày 27/12/2026, 79 trong 92 câu, bỏ 13 câu về khóa học, video, cộng đồng) và `docs/` của kho này, đối chiếu với bản FRIDAY.
- Claude: tự viết theo tài liệu chính thức của Anthropic (code.claude.com/docs, claude.com, đọc ngày 27/12/2026). Thứ tự chủ đề và cách trình bày tham khảo nhatanh.ai/claude-zero, không chép chữ, câu mẫu hay hình của khóa đó.
- Giá, tên model và tên nút hay đổi, xem lại trước khi công bố.
- Phông Be Vietnam Pro theo giấy phép OFL (`mau/phong/OFL.txt`).
