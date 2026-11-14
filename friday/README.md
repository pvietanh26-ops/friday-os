# FRIDAY OS

Hệ điều hành AI riêng của anh Việt Anh, tách từ **Javis OS** (tác giả Nguyễn Minh Quý, giấy phép MIT; giữ
nguyên file `LICENSE` ghi tên tác giả gốc như giấy phép yêu cầu).

Mọi khác biệt so với bản gốc nằm trong thư mục này và được **script tự áp lại**, nên lấy bản mới của tác giả
về vẫn giữ được FRIDAY.

## Thư mục này có gì

| File | Làm gì |
|---|---|
| `rebrand.py` | Đổi chữ hiển thị Javis → Friday, đổi màu cam viết cứng sang vàng, chèn bảng màu, vá vài chỗ nhỏ. Chạy lại bao nhiêu lần cũng được. |
| `theme.css` | Bảng màu Trusted Mentor: mực tàu (tối), giấy kem (sáng), vàng `#B49060`; toàn bộ giao diện font Be Vietnam Pro. |
| `make_logo.py` | Vẽ logo từ vòng bút lông Trusted Mentor: chữ FRIDAY (biểu tượng app cỡ lớn) và chữ F (mọi chỗ nhỏ trong app). |
| `brand/` | Logo đã vẽ: `logo-tile.png` (FRIDAY, nền giấy kem), `logo-mark.png` (FRIDAY, nền trong), `logo-f-*.png` (chữ F). |
| `tests.patch` | Các bài kiểm thử đã chỉnh cho khớp FRIDAY (đòi chữ "Friday" thay "Javis", linh vật tắt mặc định). |

## Những gì CỐ Ý không đổi

"Javis" không chỉ là chữ hiển thị. Đổi những chỗ sau sẽ làm hỏng chương trình và dữ liệu (lần đổi tràn lan
đầu tiên ngày 14/11/2026 làm hỏng 88 bài kiểm thử):

- thư mục dữ liệu trong mỗi brain: `Javis/reminders.json`, `Javis/loops/`, `Javis/kanban.json`...
- header và mã giao thức: `X-Javis-...`, `JAVIS_ASK`, "[FILE ĐANG MỞ trong trình sửa của Javis: ...]"
- biến cấu hình `JAVIS_*`, tên file, tên module, sự kiện `javis:...`
- tên đối tác "Javis Core" (lưu trong dữ liệu)
- luật sửa nghe nhầm giọng nói "Jarvis → Javis" (`transcript_fix.py`, `nghe_sua.py`)
- nhãn tác giả gốc gắn trong ảnh tạo ra (`image_gen.py`)

## Lấy bản mới của tác giả về

```bash
git fetch upstream
git merge upstream/main          # có xung đột thì giữ bản của tác giả ở phần mã, rồi chạy bước dưới
python3 friday/rebrand.py        # áp lại tên, màu, bảng màu, vá
git apply --3way friday/tests.patch   # nếu các bài kiểm thử bị ghi đè
./.venv/bin/python tests/run.py --jobs 6
```

`rebrand.py` in dòng `!! KHONG TIM THAY` khi một chỗ vá không còn trong bản mới: sửa danh sách `PATCHES`
trong script cho khớp.

Đổi logo: `python3 friday/make_logo.py` (cần Pillow; xem đầu file).
