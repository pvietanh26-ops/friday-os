# Hạn mức token cho FRIDAY của nhân viên: hướng dẫn cài

Plugin `friday-han-muc` có hai vai trên cùng một mã:

- **FRIDAY của người quản lý** (FRIDAY chủ): trang "Hạn mức nhân viên" để thêm nhân viên, tạo mã nối, đổi trần tuần,
  cộng thêm hạn mức đã bán, xem ai đang chạy, ai đã bị ngắt, ai mất liên lạc. FRIDAY chủ không bao giờ bị chặn.
- **FRIDAY của nhân viên**: đếm mọi token (cùng số với trang Mức dùng), báo trước ở 80% và 95%, hết hạn mức thì ngừng
  mọi việc dùng AI, kể cả trả lời khách, tới 0h thứ Hai tuần sau (giờ Việt Nam) hoặc tới khi được cộng thêm.

Máy nào có tệp `/etc/friday-han-muc.json` là FRIDAY nhân viên. Không có tệp là FRIDAY chủ.

Thiết kế đầy đủ: `docs/superpowers/specs/2026-12-23-han-muc-token-nhan-vien-design.md`.

## 1. Trên FRIDAY chủ

1. Cài plugin (nếu FRIDAY chưa có): `bash friday/plugins/cai-dat.sh`. Bài kiểm thử chạy trước, hỏng thì không cài.
2. Mở trang **Plugins** của FRIDAY, bật **Hạn mức**.
3. Mở **Hạn mức** trên thanh bên (nhóm Năng lực, ngay dưới Zalo Auto) (mở tab mới, đòi đăng nhập FRIDAY).
4. Ở ô **Dòng liên hệ khi bị ngắt**, ghi cách nhân viên mua thêm, ví dụ "nhắn anh quản lý qua Zalo để mua thêm hạn mức".
   Dòng này hiện sau chữ "Muốn dùng tiếp:" khi một bạn hết hạn mức.
5. Ở ô **Thêm nhân viên**: gõ tên, trần tuần (mặc định 300 triệu token), bấm **Thêm nhân viên**.
6. Bấm vào dòng của bạn đó, bấm **Tạo mã nối**. Mã chỉ hiện **một lần**: chép ngay vào tệp cấu hình ở bước 2 dưới đây.
   FRIDAY chủ chỉ giữ dấu băm của mã, không xem lại được. Không gửi mã qua nhóm chat.

FRIDAY chủ phải mở được từ Internet qua `https://` (ví dụ tên miền FRIDAY đang dùng), để FRIDAY nhân viên gửi số về.

## 2. Trên máy của nhân viên (làm bằng tài khoản `root`)

1. Tạo tệp `/etc/friday-han-muc.json`:

   ```json
   {
     "vai": "nhan_vien",
     "may_chu": "https://<địa chỉ FRIDAY chủ>",
     "ma_noi": "<dán mã nối>",
     "dia_chi": "<địa chỉ FRIDAY của nhân viên, để trang chủ biết FRIDAY nào>"
   }
   ```

   `dia_chi` có thể bỏ trống, khi đó FRIDAY lấy tên máy. `may_chu` phải bắt đầu bằng `https://`.

2. Khóa tệp để FRIDAY đọc được nhưng không sửa được:

   ```bash
   chown root:root /etc/friday-han-muc.json
   chmod 644 /etc/friday-han-muc.json
   ```

3. Cài plugin: `bash friday/plugins/cai-dat.sh`, rồi bật **Hạn mức** ở trang Plugins, rồi khởi động lại FRIDAY
   (`systemctl restart friday` hoặc cách khởi động máy đó đang dùng).

Tệp hỏng (sai cú pháp, thiếu mã, `may_chu` không phải `https://`) thì FRIDAY nhân viên **chặn** mọi việc dùng AI và báo
"Cấu hình hạn mức trên máy này bị lỗi." cho tới khi sửa tệp. Đây là chủ ý: lỗi cấu hình không được thành "không giới hạn".

## 3. Kiểm sau khi cài

- Trên FRIDAY nhân viên: mở **Hạn mức** (thanh bên, nhóm Năng lực). Trang hiện "Tuần này 0 / 300 triệu token" và
  "Đồng bộ với FRIDAY quản lý lần cuối: ...". Cạnh khung chat có viên nhỏ "0/300 tr".
- Trên FRIDAY chủ: trong vài phút, dòng của bạn đó chuyển sang **Đang chạy**, cột "FRIDAY ở đâu" hiện địa chỉ ở trên.
- Chưa đồng bộ được thì trang của nhân viên hiện lý do (sai mã, mã đã thu hồi, mã đang dùng ở máy khác, không kết nối
  được FRIDAY chủ). Nút **Kiểm tra lại** gửi số và lấy hạn mức mới ngay, không chờ nhịp 5 phút.

## 4. Hằng ngày

- **Bán thêm hạn mức:** nhân viên trả tiền cho người quản lý, người quản lý bấm vào dòng của bạn đó, ghi số triệu token
  và ghi chú (ví dụ "chuyển khoản 23/12"), bấm **Cộng thêm**. Sổ chỉ thêm dòng; nhập nhầm thì ghi một dòng âm kèm lý do.
  Hạn mức mua thêm giữ tới khi dùng hết, không mất cuối tuần.
- **Đổi trần tuần:** áp dụng từ tuần đang chạy.
- **Mở lại sau khi bị ngắt:** sau khi cộng thêm, nhân viên bấm **Kiểm tra lại** (hoặc chờ tối đa 5 phút).
- **Nhân viên nghỉ hoặc đổi máy:** **Thu hồi mã** thì FRIDAY đó không lấy được hạn mức mới. Chuyển FRIDAY sang máy khác
  thì trang chủ báo "Mã đang dùng ở máy khác": bấm **Xác nhận máy mới** nếu đúng là anh chuyển, hoặc tạo mã mới.
- **Chuông FRIDAY chủ** báo khi một bạn hết hạn mức tuần (một lần mỗi tuần) và khi mã được dùng từ một máy lạ.

## 5. Tài khoản AI cho FRIDAY nhân viên

- **Nên dùng:** mỗi bạn một khóa API Anthropic trong một workspace riêng, đặt trần chi tiêu tháng cho workspace đó.
  Đây là khóa cứng nhân viên không gỡ được, và Anthropic tự đếm số dùng thật, độc lập với số FRIDAY báo.
- Đặt tên workspace và khóa theo tên nhân viên (ví dụ "FRIDAY - Lan") để trang quản lý của Anthropic khớp với trang
  Hạn mức nhân viên.
- **Nếu dùng gói thuê bao** thì không có khóa cứng theo tiền; trần trong FRIDAY là rào duy nhất.

## 6. Giới hạn đã biết

- **Rào mềm.** Ai có quyền `root` trên máy nhân viên có thể xóa tệp cấu hình, tắt plugin hoặc sửa mã FRIDAY. Khi đó
  FRIDAY chủ không nhận được số nữa và báo **Mất liên lạc** sau 2 giờ. Khóa cứng nằm ở tài khoản AI (mục 5).
- **Terminal trong FRIDAY** vẫn chạy được lệnh `claude` trực tiếp; token dùng kiểu đó không qua FRIDAY nên không được
  đếm. Muốn chặn hẳn thì không cho nhân viên dùng Terminal, hoặc dùng khóa API có trần (mục 5).
- **Lượt đang chạy được chạy nốt** rồi mới chặn, nên số dùng có thể vượt trần một chút ở lượt cuối.
- **Mất mạng:** FRIDAY nhân viên vẫn đếm và vẫn chặn theo hạn mức nhận lần gần nhất (chưa đồng bộ lần nào thì dùng trần
  mặc định 300 triệu). Cộng thêm chỉ tới khi có mạng lại.
- **Khi bị ngắt, khách không nhận tin tự động nào.** Tin của khách nằm lại để nhân viên trả lời tay.
- Người quản lý chỉ thấy con số, không thấy nội dung chat của nhân viên.
