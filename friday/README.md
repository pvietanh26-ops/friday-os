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
| `make_logo.py` | Xuất logo và biểu tượng app từ bộ nhận diện FRIDAY (bông hoa 6 cánh, anh Việt Anh thay ngày 19/12/2026; trước đó là vòng bút lông Trusted Mentor): hoa xanh nền trong cho logo trong app, App-Icon nền xanh bo góc cho biểu tượng app và thẻ trình duyệt. |
| `brand/` | `nguon/`: tệp gốc của bộ nhận diện FRIDAY (biểu tượng, logo ngang, App-Icon; SVG và PNG 1024 px). `app-icon-mac.png`: biểu tượng app Mac cho `make_app.sh`. `brand/dashboard/` là các file chép đè vào `dashboard/` (logo, `friday-welcome.js`: màn chào và 4 gợi ý khi khung chat trống). |
| `make_app.sh` | Dựng app `FRIDAY OS.app` (biểu tượng logo FRIDAY) và cài vào Applications: bấm là bật FRIDAY và mở cửa sổ riêng. Chuyển thư mục FRIDAY OS đi chỗ khác thì chạy lại. |
| `update.sh` | Cập nhật lên bản mới của tác giả mà không xung đột (xem dưới). |
| `trang-github.md` | Trang giới thiệu hiện trên GitHub. Sửa ở đây rồi chạy `python3 friday/rebrand.py`: script chép sang `.github/README.md` (GitHub ưu tiên hiện tệp này) và thêm khung chỉ đường vào đầu `README.md` của tác giả. Ảnh ở `brand/anh/`. |
| `tests.patch` | Các bài kiểm thử đã chỉnh cho khớp FRIDAY (đòi chữ "Friday" thay "Javis", linh vật tắt mặc định). |
| `plugins/` | Plugin riêng của FRIDAY (tính năng thêm mà không sửa lõi). `plugins/cai-dat.sh` chạy test rồi chép từng plugin sang `server/plugins/` (thư mục plugin toàn cục, git bỏ qua), giữ trạng thái bật/tắt anh đã chọn; `update.sh` tự gọi script này sau mỗi lần cập nhật. |
| `plugins/friday-cham-khach-zalo/` | Plugin "Zalo Auto" (tên cũ "Chăm khách Zalo", rồi "Friday Zalo Auto"; logo chữ Z nền tím ở `trang/logo.svg`, mục thanh bên vẽ cùng logo trong `friday/rebrand.py`) bản 1.0 (18/12/2026, anh duyệt phương án A + B; mở từ thanh bên FRIDAY, nhóm Năng lực). Gửi Zalo cá nhân chạy MÁY, không dùng AI cho từng tin: nhập tệp Excel/CSV (tự làm sạch số, đoán xưng hô, bỏ khách đã liên hệ và khách đang ở hàng đợi `chien-dich-*/hang-doi.json` cũ), hoặc nguồn không cần tra số (thành viên nhóm Zalo, khách đã nhắn riêng, lời mời kết bạn). Chuỗi nhiều bước kèm ảnh, dừng khi khách trả lời (đọc Hộp thư FRIDAY), nhớ số đã tra 90 ngày, chia việc cho nhiều tài khoản, trần tin và trần tra mỗi tài khoản. Zalo chặn tra hay gửi: nghỉ tới sáng mai; hạn chế, khoá: dừng hẳn; quá giờ chờ: không gửi lại. Báo anh vào chuông FRIDAY. Trang `/ext/friday-cham-khach-zalo/` (đòi đăng nhập). Chiến dịch tạo ra là nháp, chỉ chạy khi anh bấm Duyệt và chạy. Từ 18/12/2026 tối: anh gửi tệp trong khung chat FRIDAY, trợ lý làm hết bằng 5 công cụ `zalo_auto_*` (`tro_ly.py`): xem trước, tạo, chạy, tạm dừng, báo tiến độ. Chỉ lượt của anh (`la_chu`) gọi được; trợ lý chỉ cho chạy chiến dịch có lời tin trùng một "mẫu tin đã duyệt" (bảng `mau_duyet`). Thanh tiến độ % theo số tin (`tien_do.py`). Khách đang chờ ở chiến dịch chưa huỷ bị bỏ khi nhập lại, để không ai bị nhắn hai lần. Test: `python3 friday/plugins/friday-cham-khach-zalo/tests/chay.py`. |
| `plugins/friday-han-muc/` | Plugin "Hạn mức" bản 1.0 (23/12/2026, anh duyệt thiết kế `docs/superpowers/specs/2026-12-23-han-muc-token-nhan-vien-design.md`). Hạn mức token theo tuần cho FRIDAY của nhân viên, mỗi bạn một FRIDAY riêng. Máy có tệp `/etc/friday-han-muc.json` (của root) là FRIDAY nhân viên: đếm mọi token (`dem.py`, bọc `quota_scheduler.observe`), chặn mọi lượt gọi AI khi hết hạn mức kể cả trả lời khách (`cong.py`: lớp động cơ, đường chat giữ ấm `claude_warm.query`, gốc `claude_agent_sdk.ClaudeSDKClient` cho mọi phiên Claude Code kể cả giọng nói Claude, `httpx` tới máy chủ AI, gọi thoại trực tiếp), báo ở 80% và 95%, gửi số về FRIDAY chủ 5 phút một lần (`dong_bo.py`). Không có tệp là FRIDAY chủ: trang `/ext/friday-han-muc/` "Hạn mức nhân viên" (thêm nhân viên, mã nối băm sha256 và gắn một máy, đổi trần, sổ cộng thêm chỉ thêm dòng, trạng thái Đang chạy / Đã ngắt / Mất liên lạc) và đường công khai `api/nv/dong-bo` nhận số. Tuần từ 0h thứ Hai giờ Việt Nam; hạn mức mua thêm không mất cuối tuần. Mục "Hạn mức" trên thanh bên (nhóm Năng lực, ngay dưới Zalo Auto) và viên số token cạnh khung chat (`friday/brand/dashboard/friday-han-muc.js`) vá bằng `friday/rebrand.py`. Cài cho nhân viên: `HUONG-DAN-CAI.md` trong thư mục plugin. Test: `bash friday/plugins/cai-dat.sh --kiem`, `node friday/tests/test_han_muc_dashboard.js`, `.venv/bin/python friday/tests/test_han_muc_dashboard.py`. |
| `plugins/friday-noi-dung/` | Plugin "Nội dung và duyệt": hộp duyệt bài Fanpage `/ext/friday-noi-dung/`, kiểm bài bằng mã theo trang `wiki/DNA và sản phẩm.md` của não, tự duyệt theo điểm (mặc định tắt), hẹn giờ đăng bằng chính Facebook, bình luận link, số liệu sau đăng, ghép chữ đúng dấu lên ảnh. Test: `bash friday/plugins/cai-dat.sh --kiem`. |
| `plugins/friday-quan-tri-token/` | Plugin "Quản trị token" (31/12/2026), chỉ bật trên FRIDAY quản lý các bản khác cùng máy chủ. Trang `/ext/friday-quan-tri-token/` (mục trên thanh bên khai bằng `menu` trong `plugin.yaml`) hiện số token do dịch vụ `friday-token-admin` gom, lưu ngưỡng mỗi tuần cho từng thành viên và ngưỡng mặc định cho thành viên mới. Tới 80% và khi chạm ngưỡng thì báo ở chuông, và lên một nhóm Zalo nếu có `zalo.json` trong thư mục dữ liệu plugin. Chỉ báo, không ngắt dịch vụ. Test: `bash friday/plugins/cai-dat.sh --kiem`. |

Tính năng mới đặt trong plugin vì `update.sh` thay NGUYÊN mã lõi bằng bản của tác giả: sửa thẳng vào `server/` hay `dashboard/` sẽ mất ở lần cập nhật sau.

Tên hiển thị (28/12/2026, anh Việt Anh giao): gói `javis.gate` hiện tên **Friday Gate** ở Store, trang Plugin, thông báo
bản mới và trang riêng của gói (`packs.friday_ten`). Chỉ đổi chữ lúc hiện: mã gói, đường `/ext/javis-gate/` và lời gọi MCP
giữ nguyên để kết nối của Claude, ChatGPT không hỏng. Test: `.venv/bin/python friday/tests/test_ten_friday_gate.py`.

Vài sửa nhỏ trong lõi không tách được thành plugin thì ghi vào `PATCHES` của `rebrand.py` (áp lại sau mỗi lần cập
nhật), bài kiểm thử đi kèm ghi vào `tests.patch`. Hai sửa đã chạy trên máy chủ từ trước, đưa vào repo ngày 22/12/2026:

- `server/chatbot_runtime.py` (28/11/2026): chatbot có `cau_chao_nhom` trong cấu hình thì gửi nguyên văn câu chào đó
  khi có người vào nhóm, không qua model (trước đó model hay chép lại câu chào cũ trong luồng nhóm).
- `system/plugins/meta-pages-graph/` (10/12/2026): đăng video lên Fanpage kèm ảnh bìa (`thumb`) và tool mới
  `fb_page_video_thumb` đổi ảnh bìa video đã đăng.

## Những gì CỐ Ý không đổi

"Javis" không chỉ là chữ hiển thị. Đổi những chỗ sau sẽ làm hỏng chương trình và dữ liệu (lần đổi tràn lan
đầu tiên ngày 14/11/2026 làm hỏng 88 bài kiểm thử):

- thư mục dữ liệu trong mỗi brain: `Javis/reminders.json`, `Javis/loops/`, `Javis/kanban.json`...
- header và mã giao thức: `X-Javis-...`, `JAVIS_ASK`, "[FILE ĐANG MỞ trong trình sửa của Javis: ...]"
- biến cấu hình `JAVIS_*`, tên file, tên module, sự kiện `javis:...`
- tên đối tác "Javis Core" (lưu trong dữ liệu)
- luật sửa nghe nhầm giọng nói "Jarvis → Javis" (`transcript_fix.py`, `nghe_sua.py`)
- nhãn tác giả gốc gắn trong ảnh tạo ra (`image_gen.py`)
- `server/claude_sdk_engine.py`: tác giả khoá file này bằng mã băm (bằng chứng kiểm định native). Đổi dù một chữ là
  3 bài kiểm thử đỏ và chế độ Claude native trên Windows tự chối chạy, nên `rebrand.py` để nguyên file này.

## Kiểm tra tự động trên GitHub (CI)

CI chép từ bản gốc nên vốn gọi nhánh chính là `main` và đòi mỗi PR thêm file `changelog.d/`. FRIDAY dùng nhánh
`friday` và ghi thay đổi ngay trong file này, nên `rebrand.py` vá `.github/workflows/ci.yml`: chạy CI khi gộp vào
`friday`, bỏ bước kiểm `changelog.d/` trên nhánh `friday`. Các bài kiểm thử đòi chữ "Javis" được chỉnh trong
`tests.patch`. Từ 26/11 đến 10/12/2026 mọi PR đều báo đỏ vì những chỗ này (sửa 11/12/2026).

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
