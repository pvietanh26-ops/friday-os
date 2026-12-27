# Thư viện Friday (library.fridayos.vn)

Trang tĩnh, không cần máy chủ riêng hay cơ sở dữ liệu. Nội dung là tệp chữ, một lệnh dựng thành trang.

```bash
python3 friday/thu-vien/build.py          # dựng ra friday/thu-vien/dist/
python3 friday/thu-vien/build.py --kiem   # chỉ kiểm nội dung
python3 -m http.server 8099 -d friday/thu-vien/dist   # xem thử ở http://localhost:8099
```

Đưa lên mạng: chép toàn bộ `dist/` vào thư mục web của `library.fridayos.vn`. Đường dẫn dùng dấu `#` nên không cần cấu hình chuyển hướng.

## Sửa nội dung

Mỗi tệp trong `noi-dung/` là một phần, xếp theo số ở đầu tên. Số bài tự đánh lại khi dựng.

| Viết | Ra |
|---|---|
| `# Tên phần\|Mô tả` | Phần |
| `## duong-dan\|Tên bài\|Câu dẫn\|Số phút` | Bài. Đừng đổi `duong-dan` khi đã công bố, link cũ sẽ hỏng |
| `### [1.4] Câu hỏi` | Mục. `[1.4]` là số câu trong cẩm nang gốc (nhóm thứ hai, câu thứ năm), mục viết mới thì bỏ |
| `1. ` và `- ` | Các bước, danh sách |
| `> LƯU Ý: `, `> MẸO: `, `> RỦI RO: ` | Khung ghi nhớ |
| `@noi câu` | Câu mẫu để nhắn Friday, có nút chép |
| `@video mã\|tên`, `@doc tệp.md\|tên` | Video YouTube, tài liệu trong `docs/` |
| `[chữ](#/duong-dan)`, `[chữ](#/duong-dan/muc)` | Link sang bài khác, hoặc tới đúng một mục |
| `::: cards` hoặc `::: flow` ... `:::` | Thẻ ngang, dòng các bước |

Lệnh dựng dừng lại nếu thiếu câu nào trong 92 câu gốc, link nội bộ hỏng, hoặc tài liệu không tồn tại.

## Nguồn

Nội dung viết lại từ cẩm nang hỏi đáp Javis OS (92 câu, đọc ngày 27/12/2026) và `docs/` của kho này, đối chiếu với bản FRIDAY. Phông Be Vietnam Pro theo giấy phép OFL (`mau/phong/OFL.txt`).
