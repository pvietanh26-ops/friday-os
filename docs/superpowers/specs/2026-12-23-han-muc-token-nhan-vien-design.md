# Hạn mức token cho FRIDAY của nhân viên: thiết kế

Ngày 23/12/2026 · Trạng thái: chờ chủ duyệt · Nhánh `han-muc-token`

"Chủ" trong tài liệu này là người cài và quản lý FRIDAY (anh Việt Anh). "Nhân viên" là người được chủ cài cho một
FRIDAY riêng. Đánh dấu **[chủ chốt]** là lời chủ đã nói; **[đề xuất]** là chỗ người viết tự chọn, chủ có thể đổi.

## 1. Mục đích

Chủ cài cho mỗi nhân viên một FRIDAY riêng và muốn kiểm soát lượng token mỗi bạn dùng. Mỗi tuần có một trần; chạm
trần thì FRIDAY của bạn đó ngừng gọi AI. Muốn dùng tiếp, nhân viên trả tiền cho chủ và chủ cộng thêm hạn mức.

## 2. Chủ đã chốt (23/12/2026)

- **[chủ chốt]** Mỗi nhân viên một FRIDAY riêng, không dùng chung FRIDAY của chủ.
- **[chủ chốt]** Trần khoảng **300 triệu token mỗi tuần** cho mỗi bạn.
- **[chủ chốt]** Chạm trần thì **ngắt hết**, kể cả phần trả lời khách.
- **[chủ chốt]** Mở lại chỉ bằng **hạn mức mua thêm**: nhân viên trả tiền cho chủ (ngoài hệ thống), chủ tự cộng.

## 3. Mục tiêu, không làm, điều không được xảy ra

**Mục tiêu**

1. FRIDAY nhân viên đếm token của mọi lượt gọi AI và không gọi AI nữa khi đã hết hạn mức.
2. Chủ xem được ngay trong FRIDAY của mình: mỗi bạn tuần này đã dùng bao nhiêu, còn bao nhiêu, dùng theo từng ngày,
   lần báo cuối lúc nào.
3. Chủ đổi trần tuần và cộng hạn mức mua thêm cho từng bạn từ FRIDAY của mình. Mỗi lần cộng được ghi sổ.
4. Nhân viên luôn thấy mình còn bao nhiêu, được báo trước khi sắp hết, và khi bị ngắt thì thấy rõ lý do và cách mở
   lại (liên hệ chủ).

**Không làm (lần này)**

- Cổng thanh toán, tự mua hạn mức trong app. Tiền đi ngoài hệ thống.
- Nhiều người dùng trong một FRIDAY.
- Tự động dựng máy chủ mới cho nhân viên. Việc cài vẫn như hiện nay, chỉ thêm bước nối với FRIDAY của chủ.
- Chủ đọc nội dung chat của nhân viên. Chủ chỉ thấy con số.
- Khóa chặt tuyệt đối chống nhân viên tự sửa máy của mình (không làm được, xem mục 4).
- Khóa model cho từng nhân viên từ FRIDAY của chủ (để sau).

**Điều không được xảy ra**

- Chặn nhầm khi chưa hết hạn mức, ví dụ vì mất kết nối với FRIDAY của chủ.
- Lọt: còn đường gọi AI nào đi vòng qua chỗ chặn.
- Kết nối báo cáo trở thành đường vào FRIDAY của chủ, hoặc làm lộ dữ liệu của chủ (não, Notion, khách Zalo).
- FRIDAY của chủ bị dính trần.
- Mất số hạn mức đã mua khi khởi động lại hay cập nhật FRIDAY.

## 4. Ràng buộc

- **FRIDAY là bản đổi thương hiệu của Javis OS.** `friday/update.sh` thay nguyên mã lõi bằng bản tác giả, nên tính
  năng mới đặt trong plugin (`friday/plugins/`), còn sửa lõi không tránh được thì ghi vào `PATCHES` của
  `friday/rebrand.py`, bài kiểm thử đi kèm ghi vào `friday/tests.patch`. Không sửa `server/claude_sdk_engine.py`
  (tác giả khóa bằng mã băm, xem `friday/README.md`).
- **Plugin chưa có hook trước lượt gọi model.** `plugins_host.py` chỉ có `pre_tool_call` và `post_tool_call`. Chỗ
  chặn trước lượt gọi model vì thế phải là sửa lõi (vá trong `rebrand.py`), hoặc vá lõi để thêm một hook mới cho
  plugin dùng.
- **Có rất nhiều đường gọi AI:** chat web, việc nền và vòng lặp, Kanban, nhắc hẹn, Telegram, chatbot khách (Zalo,
  Messenger...), nhóm agent, phán xử và rà soát của agent, động cơ phụ (`aux_engine.py`), Claude Code CLI, Codex CLI,
  API (OpenRouter, OpenAI, Anthropic, Gemini, `engine.py`). `usage_store.record` được gọi khoảng 22 chỗ.
- **Trên FRIDAY nhân viên, nhân viên là chủ máy.** FRIDAY chạy bằng tài khoản hệ điều hành `friday`, tài khoản này
  sở hữu toàn bộ code và cài đặt, và FRIDAY chạy được lệnh trên máy. Người cố tình có thể nhờ FRIDAY sửa code để gỡ
  trần. Trần trong FRIDAY vì thế là rào mềm. Khóa cứng nằm ở tài khoản AI (mục 6.8).
- **Cỡ một lượt:** trên FRIDAY của chủ (17–23/12/2026) một lượt trung bình khoảng 480 nghìn token, khoảng 95% là
  đọc lại ngữ cảnh đã lưu tạm.
- **Repo công khai:** không đưa khóa, mã nối, tên khách hay số liệu nội bộ vào code, bài kiểm thử, tài liệu.

## 5. Các cách đã cân nhắc

| Cách | Nội dung | Kết luận |
|---|---|---|
| A | Mỗi nhân viên một FRIDAY riêng; trần đặt trong FRIDAY đó; số liệu báo về FRIDAY của chủ, chủ quản lý từ đó | **Chủ chọn ngày 23/12/2026** |
| B | Nhân viên dùng chung FRIDAY của chủ, mỗi bạn một tài khoản đăng nhập | Loại: cả FRIDAY dựng cho một chủ, phải làm lại phân quyền khắp nơi; sót một chỗ là nhân viên thấy não, Notion, danh sách khách của chủ |
| C | Chỉ dùng trần chi tiêu của Anthropic (mỗi bạn một workspace có trần tiền tháng), không sửa FRIDAY | Loại làm giải pháp chính: trần theo tiền và theo tháng chứ không theo token và theo tuần, chủ không có trang xem trong FRIDAY, không áp được khi dùng gói thuê bao. Giữ làm khóa cứng bổ sung khi dùng khóa API (mục 6.8) |

## 6. Thiết kế

### 6.1 Hai vai

- **FRIDAY nhân viên** bật "chế độ hạn mức": đếm, chặn, báo về FRIDAY của chủ, nhận trần và số dư từ đó.
- **FRIDAY chủ** có trang "Hạn mức nhân viên": danh sách nhân viên, trần từng bạn, sổ cộng thêm, số liệu các bạn gửi
  về. FRIDAY chủ không bật chế độ hạn mức nên không bao giờ bị chặn.
- **[đề xuất]** Một plugin hai vai (`friday-han-muc`), vai chọn lúc cài; cộng với phần vá lõi cho chỗ chặn.

### 6.2 Đếm

- Đếm mọi token của mọi lượt gọi AI, mọi nhà cung cấp, đúng như trang "Mức dùng" đang đếm: token vào, token ra, kể cả
  phần đọc lại ngữ cảnh lưu tạm. Con số 300 triệu của chủ khớp cách đếm này.
- Lượt lỗi chưa tới model (0 token) không tính, giống `usage_store.record` hiện nay.
- **[đề xuất]** Trần áp cho cả máy: một FRIDAY có nhiều brain thì token của mọi brain cộng chung vào một trần.
- **[đề xuất]** Tuần tính từ 0h thứ Hai đến 0h thứ Hai sau, giờ Việt Nam (`Asia/Ho_Chi_Minh`), bất kể máy chủ đặt
  múi giờ nào.

### 6.3 Hạn mức

- **Trần tuần:** mặc định 300 triệu token, chủ đổi riêng cho từng bạn. Đầu tuần làm mới về đúng trần; phần chưa dùng
  không dồn sang tuần sau.
- **Hạn mức mua thêm:** số token chủ cộng cho một bạn. Chỉ bắt đầu bị trừ khi đã dùng hết trần tuần.
  **[đề xuất]** Giữ tới khi dùng hết, không mất vào cuối tuần, vì nhân viên đã trả tiền.
- **Còn lại** = (trần tuần − đã dùng tuần này, không âm) + số dư mua thêm. Hết khi bằng 0.
- **Sổ cộng thêm:** mỗi lần cộng ghi thời điểm, số token, ghi chú của chủ (ví dụ "đã nhận tiền 23/12"). Cộng nhầm thì
  chủ ghi một dòng trừ có lý do, không xóa dòng cũ.
- **Nguồn sự thật:** trần và tổng đã cộng nằm ở FRIDAY chủ. Số đã dùng do FRIDAY nhân viên đếm (chỉ nó thấy token).
  Công thức "còn lại" viết một chỗ, hai bên dùng chung.

### 6.4 Chặn

- **Một chỗ chặn chung trước mọi lượt gọi model**, mọi động cơ, mọi đường gọi. Hết hạn mức thì không gọi model, trả
  về một thông báo cố định không tốn token.
- **[đề xuất]** Lượt đang chạy được chạy nốt; từ lượt sau mới chặn, để không hỏng việc đang làm dở. Vượt trần thêm
  chừng một lượt (trung bình khoảng 480 nghìn token, nhỏ so với 300 triệu). Phần vượt trừ vào số dư mua thêm nếu có,
  không thì ghi nhận là đã vượt. **[đề xuất]** Phần vượt không bị trừ sang tuần sau.
- **Việc nền bị chặn [đề xuất]** (vòng lặp, Kanban, nhắc hẹn cần model, phán xử của agent): đánh dấu "chờ hạn mức" và
  bỏ qua, không thử lại liên tục; khi có hạn mức trở lại thì chạy theo lịch bình thường, không chạy bù dồn một lúc.
- **Chatbot khách:** **[chủ chốt]** ngắt luôn. **[đề xuất]** Khách không nhận tin trả lời tự động nào; tin của khách
  vẫn nằm trong hộp thư như tin chưa trả lời để nhân viên tự trả lời tay.
- **Phần không dùng AI vẫn chạy**, ví dụ gửi tin mẫu theo lịch, nhắc hẹn không cần model.
- **Báo trước [đề xuất]:** khi dùng tới 80% và 95% tổng hạn mức tuần này (trần + số dư): báo nhân viên trên FRIDAY
  của họ (thanh báo, chuông). Khi một bạn bị ngắt: báo chủ qua chuông FRIDAY của chủ.

### 6.5 Nối FRIDAY nhân viên với FRIDAY chủ

- **Chiều kết nối: FRIDAY nhân viên gọi về FRIDAY chủ.** FRIDAY chủ không gọi vào máy nhân viên. Không mở thêm cửa
  nào trên máy nhân viên.
- **Mã nối:** mỗi nhân viên một mã riêng, chủ tạo trên trang "Hạn mức nhân viên" và dán vào FRIDAY nhân viên một lần
  lúc cài. Mã chỉ làm được hai việc: gửi số dùng của chính bạn đó, đọc trần và số dư của chính bạn đó. FRIDAY chủ chỉ
  lưu bản băm của mã. Chủ thu hồi hay cấp lại được.
- **Biết dòng nào là của ai:** chủ thêm nhân viên bằng tên trước, rồi mới tạo mã cho đúng tên đó; mỗi mã chỉ thuộc
  một dòng. Số nào gửi về kèm mã đó là của người đó.
- **[đề xuất] Mã gắn với một máy:** lần đầu dùng, mã ghi nhận máy đã gửi (địa chỉ FRIDAY và một mã máy). Trang của
  chủ hiện địa chỉ FRIDAY ở từng dòng. Mã bị đem sang máy khác thì trang báo "mã đang dùng ở máy khác" và không nhận
  số từ máy lạ cho tới khi chủ bấm xác nhận (ví dụ khi chuyển máy chủ thật).
- **Nhịp:** FRIDAY nhân viên gửi số dùng và lấy hạn mức mới định kỳ (vài phút một lần) và ngay sau khi bị chặn. Trang
  của nhân viên có nút "Kiểm tra lại" để lấy hạn mức mới ngay sau khi chủ cộng.
- **Mất kết nối:** FRIDAY nhân viên vẫn chặn theo trần và số dư nhận được lần cuối. Không chặn nhầm vì mất mạng, cũng
  không được dùng thêm vì mất mạng. Số dùng gửi bù khi có mạng lại, gửi lặp không bị cộng hai lần.
- **Dấu hiệu bất thường:** trang của chủ hiện "mất liên lạc từ …" khi một bạn không báo về quá lâu **[đề xuất: 2
  giờ]**. Đó có thể là máy tắt, hoặc chế độ hạn mức đã bị gỡ.

### 6.6 Khóa trên FRIDAY nhân viên

- Trần và số dư không có ô sửa trên FRIDAY nhân viên; chỉ đổi từ FRIDAY chủ.
- **[đề xuất]** Chế độ hạn mức và mã nối đặt trong một tệp cấu hình của tài khoản `root`, tài khoản `friday` chỉ
  đọc được. Như vậy không tắt được bằng giao diện hay bằng một lệnh đơn giản. Không chống được người sửa code (mục 4).

### 6.7 Giao diện

**FRIDAY nhân viên.** Thanh hạn mức đặt cạnh vòng hạn mức gói ở khung chat và trên trang "Mức dùng":

```
Tuần này  182 / 300 triệu token   ▓▓▓▓▓▓▓▓░░░░░  61%
Mua thêm còn  0        Làm mới: thứ Hai 28/12, 0h
```

Khi bị ngắt, khung chat hiện thay cho câu trả lời:

```
Đã hết hạn mức token tuần này.
FRIDAY tạm ngừng mọi việc dùng AI, kể cả trả lời khách.
Muốn dùng tiếp: liên hệ anh Việt Anh để mua thêm hạn mức.
[Kiểm tra lại]
```

**FRIDAY chủ.** Trang "Hạn mức nhân viên":

```
Nhân viên   FRIDAY ở đâu           Tuần này     Còn      Mua thêm còn   Báo lần cuối   Trạng thái
Lan         lan.example.com        182/300 tr   118 tr   0              2 phút trước   Đang chạy
Minh        minh.example.com       300/300 tr   0        0              1 phút trước   Đã ngắt     [Cộng thêm]
Hoa         hoa.example.com        41/300 tr    259 tr   50 tr          3 giờ trước    Mất liên lạc

[Thêm nhân viên]  [Tạo mã nối]   Bấm một dòng: dùng theo ngày, đổi trần, sổ cộng thêm, thu hồi mã
```

Tên nhân viên trong khung trên là ví dụ. Dòng "liên hệ …" lấy từ cài đặt trên FRIDAY chủ (tên và cách liên hệ do chủ
nhập), gửi xuống cùng hạn mức, không viết cứng trong code.

### 6.8 Tài khoản AI cho FRIDAY nhân viên (vận hành, không phải code)

- **Khuyến nghị:** mỗi bạn một khóa API Anthropic trong một workspace riêng, chủ đặt trần chi tiêu tháng cho workspace
  đó. Đây là khóa cứng nhân viên không gỡ được, và Anthropic tự đếm số dùng thật, độc lập với số FRIDAY báo.
- **Nếu dùng gói thuê bao** thì không có khóa cứng theo tiền; trần trong FRIDAY là rào duy nhất.
- Đặt tên workspace và khóa theo tên nhân viên (ví dụ "FRIDAY - Lan"), để trang quản lý của Anthropic cũng cho thấy
  ai dùng bao nhiêu, khớp với trang trong FRIDAY của chủ.
- Chủ chọn loại tài khoản trước khi cài cho nhân viên đầu tiên. Code ở các mục trên không phụ thuộc lựa chọn này.

## 7. Để lại cho người làm

- Tìm hay tạo chỗ chặn chung, và có bài kiểm thử liệt kê mọi đường gọi AI để chứng minh không đường nào lọt.
- Định dạng giao thức báo về, nhịp gửi, chống gửi lặp, giới hạn tần suất, cách băm và kiểm mã nối.
- Nơi lưu (gợi ý: SQLite trong `server/plugin-data/<plugin>/`), cách đếm tuần khi máy chủ đổi giờ.
- Phần nào vào `rebrand.py` (kèm `tests.patch`), phần nào là plugin; cách bật vai "nhân viên" lúc cài.
- Chữ trên giao diện theo giọng FRIDAY hiện có, tiếng Việt và tiếng Anh như các trang khác.

## 8. Các chỗ người viết tự chọn (chủ kiểm khi đọc)

1. Tuần tính từ 0h thứ Hai, giờ Việt Nam.
2. Hạn mức mua thêm giữ tới khi dùng hết, không mất cuối tuần.
3. Lượt đang chạy được chạy nốt rồi mới chặn.
4. Khách không nhận tin tự động nào khi bị ngắt; tin của khách nằm lại để nhân viên trả lời tay.
5. Báo nhân viên ở 80% và 95%; báo chủ khi một bạn bị ngắt.
6. Báo "mất liên lạc" sau 2 giờ không nhận số.
7. Chủ chỉ thấy con số, không thấy nội dung chat.
8. Một plugin hai vai, cộng phần vá lõi cho chỗ chặn.
9. Trần áp cho cả máy, mọi brain cộng chung.
10. Phần vượt trần không trừ sang tuần sau.
11. Việc nền bị chặn thì bỏ qua và chờ, không chạy bù dồn.
12. Mã nối gắn với máy dùng nó lần đầu; đem sang máy khác thì báo chủ và chờ chủ xác nhận.
