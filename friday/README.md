# FRIDAY OS

Hệ điều hành AI riêng của anh Việt Anh, tách từ **Javis OS** (tác giả Nguyễn Minh Quý, giấy phép MIT; giữ
nguyên file `LICENSE` ghi tên tác giả gốc như giấy phép yêu cầu).

**Giấy phép:** cả FRIDAY OS dùng giấy phép MIT, ai cũng được dùng, sửa, chia sẻ, kể cả dùng để kinh doanh, chỉ cần
giữ nguyên file `LICENSE`. File đó có hai dòng bản quyền: dòng của tác giả gốc Javis OS và dòng
`Phạm Việt Anh (FRIDAY OS)` cho phần làm thêm. Dòng thứ hai được `rebrand.py` tự thêm lại sau mỗi lần cập nhật bản tác giả.

Mọi khác biệt so với bản gốc nằm trong thư mục này và được **script tự áp lại**, nên lấy bản mới của tác giả
về vẫn giữ được FRIDAY.

## Thư mục này có gì

| File | Làm gì |
|---|---|
| `rebrand.py` | Đổi chữ hiển thị Javis → Friday, đổi màu cam viết cứng sang vàng, chèn bảng màu, vá vài chỗ nhỏ. Chạy lại bao nhiêu lần cũng được. |
| `theme.css` | Bảng màu Trusted Mentor: mực tàu (tối), giấy kem (sáng), vàng `#B49060`; toàn bộ giao diện font Be Vietnam Pro. |
| `make_logo.py` | Vẽ logo từ vòng bút lông Trusted Mentor: chữ FRIDAY (biểu tượng app cỡ lớn) và chữ F (mọi chỗ nhỏ trong app). |
| `brand/` | Logo đã vẽ: `logo-tile.png` (FRIDAY, nền giấy kem), `logo-mark.png` (FRIDAY, nền trong), `logo-f-*.png` (chữ F). `brand/dashboard/` là các file chép đè vào `dashboard/` (logo, `friday-welcome.js`: màn chào và 4 gợi ý khi khung chat trống). |
| `make_app.sh` | Dựng app `FRIDAY OS.app` (biểu tượng logo FRIDAY) và cài vào Applications: bấm là bật FRIDAY và mở cửa sổ riêng. Chuyển thư mục FRIDAY OS đi chỗ khác thì chạy lại. |
| `update.sh` | Cập nhật lên bản mới của tác giả mà không xung đột (xem dưới). |
| `tests.patch` | Các bài kiểm thử đã chỉnh cho khớp FRIDAY (đòi chữ "Friday" thay "Javis", linh vật tắt mặc định). |
| `plugins/` | Plugin riêng của FRIDAY (tính năng thêm mà không sửa lõi). `plugins/cai-dat.sh` chạy test rồi chép từng plugin sang `server/plugins/` (thư mục plugin toàn cục, git bỏ qua), giữ trạng thái bật/tắt anh đã chọn; `update.sh` tự gọi script này sau mỗi lần cập nhật. |
| `plugins/friday-cham-khach-zalo/` | Plugin "Chăm khách Zalo" bản 1.0 (18/12/2026, anh duyệt phương án A + B). Gửi Zalo cá nhân chạy MÁY, không dùng AI cho từng tin: nhập tệp Excel/CSV (tự làm sạch số, đoán xưng hô, bỏ khách đã liên hệ và khách đang ở hàng đợi `chien-dich-*/hang-doi.json` cũ), hoặc nguồn không cần tra số (thành viên nhóm Zalo, khách đã nhắn riêng, lời mời kết bạn). Chuỗi nhiều bước kèm ảnh, dừng khi khách trả lời (đọc Hộp thư FRIDAY), nhớ số đã tra 90 ngày, chia việc cho nhiều tài khoản, trần tin và trần tra mỗi tài khoản. Zalo chặn tra hay gửi: nghỉ tới sáng mai; hạn chế, khoá: dừng hẳn; quá giờ chờ: không gửi lại. Báo anh vào chuông FRIDAY. Trang `/ext/friday-cham-khach-zalo/` (đòi đăng nhập). Chiến dịch tạo ra là nháp, chỉ chạy khi anh bấm Duyệt và chạy. Test: `python3 friday/plugins/friday-cham-khach-zalo/tests/chay.py`. |
| `plugins/friday-noi-dung/` | Plugin "Nội dung và duyệt": hộp duyệt bài Fanpage `/ext/friday-noi-dung/`, kiểm bài bằng mã theo trang `wiki/DNA và sản phẩm.md` của não, tự duyệt theo điểm (mặc định tắt), hẹn giờ đăng bằng chính Facebook, bình luận link, số liệu sau đăng, ghép chữ đúng dấu lên ảnh. Test: `bash friday/plugins/cai-dat.sh --kiem`. |
| `plugins/friday-datcarplay/` | Plugin "CRM DatCarPlay" bản 2.1 (10/12/2026). Đọc nhóm Zalo "DatCarplay - Nhận mã" qua nick "Đạt Carplay": CHỈ ĐỌC tin Hộp thư FRIDAY đã lưu (`cong_nhom.py`), không nhắn gì vào nhóm. Sales gửi tên khách, SĐT, VIN, đời xe (một hay nhiều tin); ZaloBot của anh (chương trình riêng, không chạy trong FRIDAY) trả mã trong nhóm; CRM ghi khách và ghép mã theo VIN, theo tin bot trích dẫn, hoặc khách duy nhất đang chờ; không chắc thì không ghép. Bot nhận theo tên mở đầu bằng "Bot" hoặc id chọn ở trang quản trị. Bản 2.2 theo cách nhóm làm thật: sales tag bot rồi gửi "tên - SĐT - địa chỉ - dòng xe - VIN" (VIN ngắn 6-16 ký tự cũng nhận); bot nhắc "Đang tạo gói cho VIN: X ... yêu cầu bởi Y" rồi gửi FILE gói `dist_hub_X_<bản>.zip`, tên file đó là mã của khách. Trang quản trị có nút "Đọc lại nhóm từ đầu". Đường bản 2 (FRIDAY tự chạy ZaloBot bằng token, tính mã bằng `tinh_ma.py`) vẫn còn, chỉ chạy khi có token. Trang `/ext/friday-datcarplay/#<khoá>` KHÔNG đăng nhập: link sửa (anh Đạt) và link chỉ xem (đội). Quản trị: `/ext/friday-datcarplay/quan-tri` (đòi đăng nhập FRIDAY): chọn nhóm và bot trả mã, tin nhóm CRM đã đọc, đổi link, token ZaloBot. Dữ liệu bản 1 vẫn nằm trong kho, không đọc, không xoá. Test: `bash friday/plugins/cai-dat.sh --kiem`. |

Tính năng mới đặt trong plugin vì `update.sh` thay NGUYÊN mã lõi bằng bản của tác giả: sửa thẳng vào `server/` hay `dashboard/` sẽ mất ở lần cập nhật sau.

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

Bấm nút **Cập nhật** trong app (FRIDAY đã nối nút này với `friday/update.sh`), hoặc chạy tay:

```bash
bash friday/update.sh
```

Script lấy **nguyên** bản mới của tác giả, giữ thư mục `friday/`, chạy lại `rebrand.py`, áp `tests.patch`, rồi
lưu thành một commit gộp. Không dùng `git merge` thường vì `rebrand.py` đổi hàng nghìn dòng mà tác giả sửa gần như
mỗi ngày, gộp thường sẽ xung đột liên tục (đã thử 14/11/2026). Hỏng ở bất kỳ bước nào trước khi lưu thì script tự
trả về đúng bản cũ (đã thử bằng một lỗi giả lập).

`rebrand.py` in dòng `!! KHONG TIM THAY` khi một chỗ vá không còn trong bản mới: sửa danh sách `PATCHES` trong
script cho khớp.

Đổi logo: `python3 friday/make_logo.py` (cần Pillow; xem đầu file). Script lưu bản ảnh vào `brand/dashboard/` để
mỗi lần cập nhật tự chép lại, không cần Pillow.
