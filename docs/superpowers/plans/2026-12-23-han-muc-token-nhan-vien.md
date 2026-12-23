# Hạn mức token cho FRIDAY của nhân viên: kế hoạch làm

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Plugin `friday-han-muc` hai vai: trên FRIDAY nhân viên thì đếm token, chặn mọi lượt gọi AI khi hết hạn mức tuần, báo số về FRIDAY chủ; trên FRIDAY chủ thì có trang quản lý nhân viên, trần, sổ cộng thêm, mã nối.

**Architecture:** Toàn bộ nằm trong một plugin (`friday/plugins/friday-han-muc/`), không sửa lõi `server/`. Đếm bằng cách bọc `quota_scheduler.observe` (điểm duy nhất `usage_store.record` báo số token, `server/usage_store.py:380`). Chặn bằng cách bọc các cửa gọi AI (lớp động cơ CLI, cửa HTTP của `engine.py`, vài hàm phụ) khi plugin nạp ở vai nhân viên. Vai do một tệp cấu hình của `root` quyết định. Hai FRIDAY nói chuyện qua một đường công khai trên FRIDAY chủ, xác thực bằng mã nối. Giao diện: trang plugin + mục thanh bên và một viên hạn mức cạnh khung chat (vá qua `friday/rebrand.py`).

**Tech Stack:** Python 3 (thư viện chuẩn: sqlite3, zoneinfo, hashlib, secrets, threading), httpx (đã có trong .venv FRIDAY), Starlette (route plugin), HTML/JS thuần cho trang.

**Spec:** `docs/superpowers/specs/2026-12-23-han-muc-token-nhan-vien-design.md`

## Global Constraints

- Không sửa tệp trong `server/` hay `dashboard/` bằng tay; dashboard chỉ đổi qua `PATCHES` của `friday/rebrand.py` và tệp trong `friday/brand/dashboard/`, rồi chạy `python3 friday/rebrand.py`. Không đụng `server/claude_sdk_engine.py` (khóa bằng mã băm).
- Trần mặc định `TRAN_MAC_DINH = 300_000_000` token/tuần; chủ đổi riêng từng bạn.
- Tuần: từ 0h thứ Hai đến 0h thứ Hai sau, múi giờ `Asia/Ho_Chi_Minh`, bất kể múi giờ máy chủ. Mã tuần = ngày thứ Hai dạng `YYYY-MM-DD`.
- Đếm: số token `usage_store.record` cộng vào tổng (vào + ra, gồm đọc lại ngữ cảnh lưu tạm), cộng mọi brain trên máy.
- Hạn mức mua thêm giữ tới khi dùng hết; phần vượt khi không còn số dư không trừ sang tuần sau, cũng không trừ vào lần cộng sau.
- Báo trước ở `MUC_BAO = (80, 95)` phần trăm của (trần + số dư mua thêm), mỗi mức một lần mỗi tuần.
- Nhịp đồng bộ `NHIP_DONG_BO_GIAY = 300`; gửi số `NGAY_GUI = 14` ngày gần nhất; "mất liên lạc" sau `MAT_LIEN_LAC_GIAY = 7200`.
- Tệp cấu hình vai: biến môi trường `FRIDAY_HAN_MUC_CAU_HINH`, mặc định `/etc/friday-han-muc.json`, của `root`, quyền `644`. Không có tệp → vai `chu`. FRIDAY chủ không bao giờ cài cửa chặn.
- Lời chặn (đúng chữ): `"Đã hết hạn mức token tuần này.\nFRIDAY tạm ngừng mọi việc dùng AI, kể cả trả lời khách.\nMuốn dùng tiếp: {lien_he}."`; `lien_he` lấy từ cài đặt FRIDAY chủ, mặc định `"liên hệ người quản lý để mua thêm hạn mức"`.
- Mọi bọc phải không bao giờ làm hỏng lượt khi plugin lỗi ở phần đếm; riêng cửa chặn khi vai nhân viên mà cấu hình hỏng thì chặn (fail closed) với lời `"Cấu hình hạn mức trên máy này bị lỗi. Muốn dùng tiếp: {lien_he}."`.
- Repo công khai: không đưa mã nối, khóa, tên khách, số liệu nội bộ vào code, test, tài liệu.
- Chữ giao diện tiếng Việt có dấu, giọng FRIDAY; màu FRIDAY: xanh `#032D23`, champagne `#B2987F`, ngà `#F8F5EE`.
- Kiểm thử plugin chạy bằng `cd friday/plugins/friday-han-muc && "$HOME/FRIDAY OS/.venv/bin/python" -I -W ignore -m unittest discover -s tests -t . -q` (giống `friday/plugins/cai-dat.sh`). Test đặt `JAVIS_STATE_DIR` về thư mục tạm trước khi import module của `server/`, và thêm `server/` của repo vào `sys.path`.

## Review Focus

1. **Chatbot khách khi bị chặn:** khách không nhận câu nào (không lời chặn, không lời xin lỗi). Lời chặn chỉ được đi ra dưới dạng sự kiện `{"type": "error"}`, để nhánh "lượt hỏng" của `chatbot_runtime.py` nuốt nó. Test ở Task 4; kiểm tay bằng nút "Thử" của chatbot ở Task 10.
2. **Lời chặn không bị hiểu là hết gói:** `limit_learner` không được coi lời chặn là thông báo hết hạn mức nhà cung cấp, nếu không tài khoản bị cho "nghỉ" tới giờ reset và vẫn hỏng sau khi chủ cộng thêm. Test ở Task 4.
3. **Plugin nạp nhiều lần** (mỗi brain một bản, thêm bản cho trang web): bọc không chồng nhau, mỗi lần `observe` chỉ đếm một lần, cửa chặn luôn dùng trạng thái của bản nạp mới nhất. Test ở Task 3 và Task 4.
4. **Mất kết nối với FRIDAY chủ, kể cả qua ranh giới tuần:** FRIDAY nhân viên vẫn chặn theo số nhận lần cuối, sang tuần mới thì tự mang số dư sang theo công thức, không văng lỗi, trang báo lỗi đồng bộ. Test ở Task 1 và Task 6.
5. **Máy chủ chạy giờ UTC:** 17:00 Chủ nhật UTC là 0h thứ Hai giờ Việt Nam, tuần phải đổi đúng lúc đó. Test ở Task 1.

---

### Task 1: Phép tính hạn mức (`so_hoc.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/so_hoc.py`
- Test: `friday/plugins/friday-han-muc/tests/test_so_hoc.py`

**Interfaces:**
- Produces:
  - Hằng: `TRAN_MAC_DINH = 300_000_000`, `MUC_BAO = (80, 95)`, `MUI_GIO = "Asia/Ho_Chi_Minh"`.
  - `ngay_cua(luc: float) -> str` (ngày giờ Việt Nam, `YYYY-MM-DD`)
  - `tuan_cua(luc: float) -> str` (thứ Hai của tuần chứa `luc`)
  - `het_tuan_luc(tuan: str) -> float` (epoch 0h thứ Hai kế tiếp)
  - `cac_ngay_cua_tuan(tuan: str) -> list[str]` (7 ngày)
  - `con_lai(tran: int, dung: int, so_du_mua: int) -> int` = `max(0, tran - dung) + max(0, so_du_mua - max(0, dung - tran))`
  - `het(tran: int, dung: int, so_du_mua: int) -> bool` = `dung >= tran + so_du_mua`
  - `muc_bao(tran: int, dung: int, so_du_mua: int) -> int | None` (95, 80 hoặc None)
  - `so_du_sang_tuan(so_du_mua: int, tran: int, dung_tuan_cu: int) -> int` = `max(0, so_du_mua - max(0, dung_tuan_cu - tran))`
  - `so_du_dau_tuan(tuan_nay: str, tuan_cu: list[tuple[str, int, int]], cong_them: list[tuple[float, int]]) -> int`: số dư mua thêm dùng được trong tuần này. `tuan_cu` là `(tuan, tran, dung)` các tuần trước, `cong_them` là `(luc, so_token)` (âm = trừ). Đi theo thời gian: mỗi tuần cũ, cộng các lần cộng có `luc < het_tuan_luc(tuan)` chưa cộng, rồi trừ `min(so_du, max(0, dung - tran))`; cuối cùng cộng mọi lần cộng còn lại. Số dư không bao giờ âm (sau mỗi bước, `max(0, ...)`).

- [ ] **Step 1: Viết test hỏng**

```python
class TestSoHoc(unittest.TestCase):
    def test_tuan_doi_luc_0h_thu_hai_gio_viet_nam(self):
        cn_16h59_utc = datetime(2026, 12, 27, 16, 59, tzinfo=timezone.utc).timestamp()
        cn_17h00_utc = datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc).timestamp()
        self.assertEqual(so_hoc.tuan_cua(cn_16h59_utc), "2026-12-21")
        self.assertEqual(so_hoc.tuan_cua(cn_17h00_utc), "2026-12-28")
        self.assertEqual(so_hoc.ngay_cua(cn_17h00_utc), "2026-12-28")
    def test_het_tuan_luc(self):
        self.assertEqual(so_hoc.het_tuan_luc("2026-12-21"),
                         datetime(2026, 12, 27, 17, 0, tzinfo=timezone.utc).timestamp())
    def test_con_lai_va_het(self):
        T = 300_000_000
        self.assertEqual(so_hoc.con_lai(T, 182_000_000, 0), 118_000_000)
        self.assertEqual(so_hoc.con_lai(T, 320_000_000, 50_000_000), 30_000_000)
        self.assertFalse(so_hoc.het(T, 299_999_999, 0))
        self.assertTrue(so_hoc.het(T, 300_000_000, 0))
        self.assertTrue(so_hoc.het(T, 350_000_000, 50_000_000))
    def test_muc_bao(self):
        T = 300_000_000
        self.assertIsNone(so_hoc.muc_bao(T, 239_999_999, 0))
        self.assertEqual(so_hoc.muc_bao(T, 240_000_000, 0), 80)
        self.assertEqual(so_hoc.muc_bao(T, 285_000_000, 0), 95)
    def test_so_du_sang_tuan(self):
        self.assertEqual(so_hoc.so_du_sang_tuan(50_000_000, 300_000_000, 320_000_000), 30_000_000)
        self.assertEqual(so_hoc.so_du_sang_tuan(0, 300_000_000, 300_400_000), 0)
    def test_so_du_dau_tuan_vuot_khi_khong_co_so_du_khong_tru_lan_cong_sau(self):
        # tuần 14/12 vượt 0,4 triệu khi chưa mua; 22/12 chủ cộng 50 triệu
        cong = [(datetime(2026, 12, 22, 3, tzinfo=timezone.utc).timestamp(), 50_000_000)]
        cu = [("2026-12-14", 300_000_000, 300_400_000)]
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", cu, cong), 50_000_000)
    def test_so_du_dau_tuan_tru_dan_qua_cac_tuan(self):
        cong = [(datetime(2026, 12, 15, 3, tzinfo=timezone.utc).timestamp(), 50_000_000)]
        cu = [("2026-12-14", 300_000_000, 320_000_000)]
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", cu, cong), 30_000_000)
    def test_dong_tru_khong_lam_am(self):
        luc = datetime(2026, 12, 22, 3, tzinfo=timezone.utc).timestamp()
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", [], [(luc, 10), (luc + 1, -50)]), 0)
```

- [ ] **Step 2:** Chạy `... -m unittest tests.test_so_hoc -q` → hỏng vì chưa có `so_hoc`.
- [ ] **Step 3:** Viết `so_hoc.py` theo Interfaces (dùng `zoneinfo.ZoneInfo(MUI_GIO)`).
- [ ] **Step 4:** Chạy lại → đạt.
- [ ] **Step 5:** Commit `"Hạn mức: phép tính tuần, còn lại, số dư mua thêm"`.

### Task 2: Cấu hình vai và kho số trên máy nhân viên (`cau_hinh.py`, `kho_nv.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/cau_hinh.py`, `friday/plugins/friday-han-muc/kho_nv.py`
- Test: `friday/plugins/friday-han-muc/tests/test_cau_hinh.py`, `tests/test_kho_nv.py`

**Interfaces:**
- Consumes: `so_hoc.ngay_cua`, `so_hoc.cac_ngay_cua_tuan`.
- Produces:
  - `cau_hinh.duong_cau_hinh() -> str` (env `FRIDAY_HAN_MUC_CAU_HINH` hoặc `/etc/friday-han-muc.json`)
  - `cau_hinh.doc_cau_hinh(duong: str | None = None) -> dict`: không có tệp → `{"vai": "chu"}`; tệp đúng → `{"vai": "nhan_vien", "may_chu": str (bỏ "/" cuối), "ma_noi": str, "dia_chi": str}` (`dia_chi` mặc định `socket.gethostname()`); tệp có nhưng hỏng (JSON lỗi, thiếu `may_chu`/`ma_noi`, `may_chu` không bắt đầu `https://` hoặc `http://127.0.0.1`) → `{"vai": "nhan_vien_loi", "loi": str}`.
  - `cau_hinh.ma_may(thu_muc_du_lieu: Path) -> str`: nội dung `/etc/machine-id` nếu đọc được, không thì UUID lưu ở `thu_muc_du_lieu/ma-may.txt`.
  - `kho_nv.KhoNV(duong: Path)` (SQLite, một kết nối có khóa luồng):
    - `cong(token: int, luc: float) -> None` (cộng vào ngày `ngay_cua(luc)`; bỏ qua `token <= 0`)
    - `dung_tuan(tuan: str) -> int`
    - `dung_theo_ngay(so_ngay: int, luc: float) -> dict[str, int]` (`so_ngay` ngày gần nhất, kể cả hôm nay, ngày trống = 0)
    - `luu_han_muc(d: dict) -> None` (khóa: `tran_tuan`, `so_du_mua`, `tuan`, `lien_he`, `ten`; thêm `nhan_luc`)
    - `han_muc() -> dict | None`
    - `da_bao(tuan: str, muc: str) -> bool`, `danh_dau_bao(tuan: str, muc: str) -> None` (`muc` là `"80"`, `"95"`, `"het"`)
    - `ghi_dong_bo(ok: bool, loi: str, luc: float) -> None`, `trang_thai_dong_bo() -> dict` (`{"luc_ok": float|None, "loi": str, "luc_thu": float|None}`)
    - `dong() -> None`

- [ ] **Step 1: Viết test hỏng**: `test_khong_co_tep_la_chu`, `test_tep_dung_la_nhan_vien` (assert `may_chu` bỏ "/" cuối, `dia_chi` mặc định là hostname), `test_tep_hong_la_nhan_vien_loi` (JSON lỗi; thiếu `ma_noi`; `may_chu = "ftp://x"`), `test_ma_may_on_dinh` (gọi hai lần cùng thư mục → cùng giá trị); `test_cong_theo_ngay_viet_nam` (cộng 100 lúc 16:59 UTC Chủ nhật 27/12 và 200 lúc 17:00 UTC → `dung_tuan("2026-12-21") == 100`, `dung_tuan("2026-12-28") == 200`), `test_bo_qua_so_khong_duong`, `test_dung_theo_ngay_co_ngay_trong` (14 khóa, ngày không dùng = 0), `test_han_muc_luu_va_doc`, `test_bao_moi_muc_mot_lan`, `test_mo_lai_kho_van_con_so` (đóng, mở lại cùng tệp → số còn nguyên).
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Viết hai module theo Interfaces.
- [ ] **Step 4:** Chạy → đạt.
- [ ] **Step 5:** Commit `"Hạn mức: cấu hình vai, kho số máy nhân viên"`.

### Task 3: Bộ đếm (`dem.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/dem.py`
- Test: `friday/plugins/friday-han-muc/tests/test_dem.py`

**Interfaces:**
- Consumes: `kho_nv.KhoNV.cong`.
- Produces: `dem.cai_dem(ghi: Callable[[int, float], None]) -> bool`. Bọc `quota_scheduler.observe(provider, model, tokens, now=None)` một lần trong tiến trình: gọi hàm gốc trước, rồi `ghi(tokens, time.time())` trong `try/except` (lỗi chỉ in stderr). Gọi lại `cai_dem` với `ghi` mới thì chỉ thay `ghi` (giữ trên thuộc tính `_friday_han_muc_ghi` của hàm bọc), không bọc thêm lớp. `dem.go_dem() -> None` trả hàm gốc (dùng cho test và khi plugin tắt).

- [ ] **Step 1: Viết test hỏng**: `test_dem_sau_record` (đặt `JAVIS_STATE_DIR` tạm, `cai_dem(ghi)`, gọi `usage_store.record("cli", "opus", 1000, 50)` → `ghi` nhận đúng `1050` một lần); `test_cai_hai_lan_khong_dem_hai_lan` (cài với `ghi1` rồi `ghi2`, `quota_scheduler.observe("p", "m", 10)` → chỉ `ghi2` nhận, một lần); `test_ghi_loi_khong_lam_hong_observe` (`ghi` ném lỗi → `observe` vẫn chạy, `quota_scheduler.used("p", "m") == 10`); `tearDown` gọi `go_dem()`.
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Viết `dem.py`.
- [ ] **Step 4:** Chạy → đạt.
- [ ] **Step 5:** Commit `"Hạn mức: đếm token qua quota_scheduler.observe"`.

### Task 4: Cửa chặn (`cong.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/cong.py`
- Test: `friday/plugins/friday-han-muc/tests/test_cong.py`, `tests/test_cong_phu_kin.py`

**Interfaces:**
- Produces:
  - `class HanMucHet(RuntimeError)` (chuỗi lỗi = lời chặn).
  - `cong.DICH_QUERY = [("claude_sdk_engine", "ClaudeSDK"), ("claude_cli", "CodexCLI"), ("grok_cli", "GrokCLI"), ("antigravity_cli", "AntigravityCLI")]`: bọc `query(self, prompt)`. Bị chặn → `yield {"type": "error", "content": loi, "han_muc_het": True}` rồi dừng, không gọi hàm gốc.
  - `cong.DICH_HTTP = [("engine", "_observed_stream"), ("engine", "_observed_post")]`: bị chặn → ném `HanMucHet`. Cho qua theo lượt: lần đầu một lượt (binding hiện tại của `turn_context._CURRENT`) được cho qua thì các yêu cầu sau cùng lượt luôn qua (giữ `id(binding)` tối đa 2 giờ). Không có binding → kiểm từng yêu cầu.
  - `cong.DICH_HAM = [("engine", "single_tool_plan"), ("transcript_fix", "_ask_model"), ("stt", "_api_transcribe")]`: `single_tool_plan` bị chặn trả `{"status": "error", "error_code": "han_muc_het", "input": 0, "output": 0}`; `_ask_model` trả lại nguyên câu nhận vào (không sửa); `_api_transcribe` ném `HanMucHet`.
  - `cong.DICH_KET_NOI`: mọi lớp trong `voice_live` tự định nghĩa `connect` (tìm lúc cài: `LiveProvider` và lớp con có `"connect" in vars(cls)`): bị chặn → ném `HanMucHet`.
  - `cong.cai_cong(kiem: Callable[[], str | None]) -> list[str]`: cài mọi đích (import module; module không có thì bỏ qua và ghi vào danh sách trả về dạng `"thieu:<module>.<ten>"`), dùng `functools.wraps` (để dấu của các bọc khác như `claude_exit_reason` vẫn thấy được), một lần mỗi tiến trình; gọi lại chỉ thay `kiem` (giữ ở thuộc tính `_friday_han_muc_kiem` trên mỗi hàm bọc). `kiem()` trả `None` = cho qua, chuỗi = lời chặn. Trả về tên các đích đã cài.
  - `cong.go_cong() -> None` trả mọi hàm gốc.

- [ ] **Step 1: Viết test hỏng (`test_cong.py`)**: `test_query_bi_chan_tra_su_kien_loi` (lớp giả có `async def query` gắn vào bằng cách tạm thay `DICH_QUERY`; chặn → nhận đúng một sự kiện `type == "error"` chứa `"Đã hết hạn mức token tuần này."`, hàm gốc không chạy); `test_query_cho_qua_khi_con`; `test_engine_stream_bi_chan` (gọi `engine.openrouter_stream("k", "m", [{"role": "user", "content": "hi"}])`, gom sự kiện → có sự kiện lỗi chứa lời chặn, không có yêu cầu mạng nào: thay `httpx.AsyncClient.stream` bằng hàm ném lỗi nếu bị gọi); `test_luot_da_cho_qua_thi_chay_not` (trong một `turn_context` binding: yêu cầu 1 khi còn → qua; đổi `kiem` sang chặn; yêu cầu 2 cùng lượt → qua; lượt mới → chặn); `test_single_tool_plan_bi_chan` (trả đúng dict `han_muc_het`); `test_ask_model_tra_nguyen_cau`; `test_cai_hai_lan_khong_chong` (cài hai lần, `ClaudeSDK.query.__wrapped__` là hàm gốc, `kiem` mới có hiệu lực); `test_dau_cua_boc_khac_con_thay` (sau `cai_cong`, `claude_exit_reason.install()` không bọc thêm lần nữa khi gọi hai lần); `test_loi_chan_khong_bi_hieu_la_het_goi` (`limit_learner.subscription_dominates(loi) is False` với lời chặn đã điền `lien_he`, và `chatbot_runtime._CAU_ENGINE_RE.search(loi) is None`).
- [ ] **Step 2: Viết test phủ kín (`test_cong_phu_kin.py`)**: quét AST mọi `server/*.py`: (a) mọi lớp có `async def query(self` phải nằm trong `DICH_QUERY` hoặc `CHUYEN_TIEP = {"aux_engine._ApiAuxEngine", "aux_engine._FallbackChain", "main._PlanRotation"}` (ba lớp này gọi qua động cơ đã bọc); (b) mọi module có chuỗi `"/chat/completions"`, `"/v1/messages"`, `"/v1/responses"`, `"generateContent"` hoặc `"wss://"` của nhà cung cấp AI phải nằm trong `{"engine", "transcript_fix", "voice_live"}` hoặc `CHI_LIET_KE = {...}` (module chỉ gọi danh sách model; ghi lý do từng tên ngay trong test). Khi bản tác giả thêm cửa mới, test này đỏ.
- [ ] **Step 3:** Chạy → hỏng.
- [ ] **Step 4:** Viết `cong.py`. Nếu test (b) chỉ ra module gọi AI khác chưa có trong danh sách, thêm đích vào `DICH_HAM` cùng test, không thêm vào danh sách bỏ qua.
- [ ] **Step 5:** Chạy → đạt.
- [ ] **Step 6:** Commit `"Hạn mức: cửa chặn mọi lượt gọi AI"`.

### Task 5: Kho và trang quản lý trên FRIDAY chủ (`kho_chu.py`, `web_chu.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/kho_chu.py`, `friday/plugins/friday-han-muc/web_chu.py`
- Test: `tests/test_kho_chu.py`, `tests/test_web_chu.py` (ctx giả theo mẫu `friday/plugins/friday-cham-khach-zalo/tests/test_web.py`, gọi route qua `starlette.testclient.TestClient`)

**Interfaces:**
- Consumes: `so_hoc.*`.
- Produces:
  - `kho_chu.KhoChu(duong: Path)`:
    - `them_nhan_vien(ten: str, tran_tuan: int = TRAN_MAC_DINH) -> int`
    - `tao_ma(nv_id: int) -> str`: `secrets.token_urlsafe(32)`, chỉ lưu `sha256`; xóa ràng buộc máy cũ; trả mã thô một lần.
    - `thu_hoi(nv_id: int) -> None`
    - `tim_theo_ma(ma: str) -> dict | None` (so băm bằng `hmac.compare_digest`)
    - `doi_tran(nv_id: int, tran: int, luc: float) -> None` (ghi cả trần của tuần hiện tại)
    - `cong_them(nv_id: int, so_token: int, ghi_chu: str, luc: float) -> None` (âm phải có `ghi_chu`; không xóa dòng cũ)
    - `ghi_bao_cao(nv_id: int, ngay_token: dict[str, int], luc: float, dia_chi: str, bi_chan: bool) -> None` (ghi đè theo ngày, nên gửi lặp không cộng hai lần; lưu trần của tuần nếu tuần đó chưa có)
    - `kiem_may(nv_id: int, may_id: str) -> str`: `"ok"` (lần đầu gắn hoặc trùng) hoặc `"may_la"` (ghi lại máy lạ, luc)
    - `xac_nhan_may(nv_id: int) -> None` (gắn sang máy lạ gần nhất)
    - `han_muc_cho(nv_id: int, luc: float) -> dict`: `{"ten", "tuan", "tran_tuan", "so_du_mua", "lien_he"}`; `so_du_mua = so_du_dau_tuan(...)` từ báo cáo các tuần cũ, trần từng tuần, sổ cộng thêm.
    - `danh_sach(luc: float) -> list[dict]`: mỗi dòng `{"id", "ten", "dia_chi", "dung_tuan", "tran_tuan", "so_du_mua", "con_lai", "bao_luc", "trang_thai"}`; `trang_thai` ∈ `"chua_noi"` (chưa có mã hoặc chưa báo), `"dang_chay"`, `"da_ngat"`, `"mat_lien_lac"` (`luc - bao_luc > MAT_LIEN_LAC_GIAY`), `"may_la"`, `"thu_hoi"`.
    - `chi_tiet(nv_id: int, luc: float) -> dict`: `{"ngay": {ngày: token} 28 ngày, "cong_them": [{"luc", "so_token", "ghi_chu"}]}`
    - `cai_dat() -> dict` / `luu_cai_dat(lien_he: str) -> None`
  - `web_chu.dang_ky(ctx, lay_kho: Callable[[], KhoChu], bao: Callable[[str], None]) -> None`. Route (đòi đăng nhập trừ dòng có ghi công khai):
    - `GET api/ds` → `{"nhan_vien": danh_sach, "lien_he": ...}`
    - `POST api/nhan-vien` `{ten, tran_tuan?}`; `POST api/ma-noi` `{id}` → `{"ma_noi": "..."}`; `POST api/thu-hoi` `{id}`; `POST api/tran` `{id, tran_tuan}`; `POST api/cong-them` `{id, so_token, ghi_chu}`; `POST api/xac-nhan-may` `{id}`; `GET api/chi-tiet?id=`; `POST api/cai-dat` `{lien_he}`
    - `POST api/nv/dong-bo` (**công khai**, `public=True, no_cookie=True`): đầu `Authorization: Bearer <ma>`, thân `{"may_id", "dia_chi", "ngay": {ngày: token}, "bi_chan": bool}` (tối đa 16 KB; ngày phải dạng `YYYY-MM-DD` trong 60 ngày gần nhất; token nguyên 0..10^12). Sai mã → 401, mã đã thu hồi → 403, máy lạ → 409 `{"loi": "may_la"}` và `bao()` một lần cho mỗi máy lạ, quá 10 lần sai mã trong 10 phút từ một IP → 429. Đúng → `ghi_bao_cao`, trả `han_muc_cho`. `bi_chan` chuyển từ sai sang đúng trong tuần → `bao("<tên> đã hết hạn mức token tuần này.")` một lần mỗi tuần.

- [ ] **Step 1: Viết test hỏng**: kho: `test_ma_chi_luu_bam` (đọc thẳng SQLite không thấy mã thô), `test_tim_theo_ma_sai_la_none`, `test_gui_lap_khong_cong_hai_lan`, `test_han_muc_cho_dung_cong_thuc` (một tuần cũ vượt 20 triệu, cộng 50 triệu trước đó → `so_du_mua == 30_000_000`), `test_mat_lien_lac_sau_hai_gio`, `test_may_la_roi_xac_nhan`, `test_tao_ma_moi_xoa_rang_buoc_may`, `test_dong_tru_can_ghi_chu`. web: `test_dong_bo_dung_ma_tra_han_muc`, `test_dong_bo_sai_ma_401`, `test_thu_hoi_403`, `test_may_la_409_va_bao_mot_lan`, `test_qua_nhieu_lan_sai_429`, `test_than_qua_lon_bi_tu_choi`, `test_ngay_sai_dang_bi_tu_choi`, `test_bao_chu_khi_bi_ngat_mot_lan_moi_tuan`, `test_route_quan_ly_khong_cong_khai` (đăng ký route: chỉ `api/nv/dong-bo` có `public=True`).
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Viết hai module.
- [ ] **Step 4:** Chạy → đạt.
- [ ] **Step 5:** Commit `"Hạn mức: kho và API quản lý trên FRIDAY chủ"`.

### Task 6: Trạng thái, đồng bộ, báo trước trên máy nhân viên (`trang_thai.py`, `dong_bo.py`, `web_nv.py`)

**Files:**
- Create: `friday/plugins/friday-han-muc/trang_thai.py`, `dong_bo.py`, `web_nv.py`
- Test: `tests/test_trang_thai.py`, `tests/test_dong_bo.py`, `tests/test_web_nv.py`

**Interfaces:**
- Consumes: `KhoNV`, `doc_cau_hinh`, `ma_may`, `so_hoc.*`, route `api/nv/dong-bo` (Task 5).
- Produces:
  - `trang_thai.TrangThaiNV(kho: KhoNV, cau_hinh: dict, bao: Callable[[str], None], kich_dong_bo: Callable[[], None])`:
    - `tinh_hinh(luc: float | None = None) -> dict`: `{"vai": "nhan_vien", "tuan", "dung", "tran", "so_du_mua", "con_lai", "bi_chan", "lam_moi_luc", "lien_he", "dong_bo": kho.trang_thai_dong_bo()}`. Chưa từng nhận hạn mức → `tran = TRAN_MAC_DINH`, `so_du_mua = 0`, `lien_he` mặc định. Hạn mức nhận được thuộc tuần cũ → `so_du_mua = so_du_sang_tuan(...)` với số dùng của tuần đó, trần giữ nguyên.
    - `kiem() -> str | None`: lời chặn đã điền `lien_he` khi `het(...)`; lời lỗi cấu hình khi vai `nhan_vien_loi`; còn lại `None`. Phải nhanh (đọc số trong bộ nhớ, làm mới từ kho tối đa mỗi 5 giây).
    - `sau_khi_dem() -> None`: gọi sau mỗi lần đếm; tới mức 80/95 lần đầu trong tuần → `bao("Đã dùng 80% hạn mức token tuần này (...)")`; vừa hết → `bao(lời chặn)` một lần mỗi tuần và `kich_dong_bo()`.
  - `dong_bo.dong_bo_mot_lan(kho: KhoNV, cau_hinh: dict, may_id: str, bi_chan: bool, gui: Callable[[str, dict, dict], tuple[int, dict]] = gui_httpx) -> dict`: gửi `NGAY_GUI` ngày, nhận hạn mức → `kho.luu_han_muc`; lỗi mạng, 401, 403, 409 → `kho.ghi_dong_bo(False, <lý do tiếng Việt>, luc)` và giữ hạn mức cũ. Trả `{"ok": bool, "loi": str}`.
  - `dong_bo.gui_httpx(url: str, headers: dict, body: dict) -> tuple[int, dict]` (timeout 15 giây).
  - `dong_bo.NenDongBo(chay: Callable[[], dict], khoa: Path)`: luồng nền, mỗi `NHIP_DONG_BO_GIAY` gọi `chay()`; `kich()` gọi ngay; chỉ một luồng làm việc nhờ khóa tệp (theo mẫu `friday-cham-khach-zalo/nen.py`); `dung()`.
  - `web_nv.dang_ky(ctx, trang_thai: TrangThaiNV, nen: NenDongBo)`: `GET api/tinh-hinh`, `POST api/kiem-tra-lai` (chạy đồng bộ ngay, trả `tinh_hinh`). Cả hai đòi đăng nhập.

- [ ] **Step 1: Viết test hỏng**: `test_chua_nhan_han_muc_dung_mac_dinh`, `test_het_thi_kiem_tra_loi_chan_co_lien_he`, `test_cau_hinh_loi_thi_chan`, `test_bao_80_95_mot_lan`, `test_vua_het_thi_kich_dong_bo_va_bao_mot_lan`, `test_mat_mang_giu_han_muc_cu` (`gui` ném lỗi → `kiem()` vẫn chặn theo số cũ, `trang_thai_dong_bo()["loi"]` khác rỗng), `test_sang_tuan_moi_khi_mat_mang` (hạn mức nhận tuần 21/12 với `so_du_mua = 50_000_000`, dùng 320 triệu tuần đó; sang 28/12 → `so_du_mua == 30_000_000`, `dung == 0`, `bi_chan` sai), `test_dong_bo_that_voi_trang_chu` (dựng `web_chu` bằng TestClient, `gui` chuyển yêu cầu sang TestClient: thêm nhân viên, tạo mã, đồng bộ → `kho.han_muc()["tran_tuan"] == 300_000_000`; chủ cộng thêm 50 triệu; đồng bộ lại → `so_du_mua == 50_000_000`), `test_409_ghi_loi_may_la`, `test_kiem_tra_lai_tra_tinh_hinh`.
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Viết ba module.
- [ ] **Step 4:** Chạy → đạt.
- [ ] **Step 5:** Commit `"Hạn mức: trạng thái, đồng bộ, báo trước trên máy nhân viên"`.

### Task 7: Lắp plugin và trang (`plugin.yaml`, `plugin.py`, `trang/`)

**Files:**
- Create: `friday/plugins/friday-han-muc/plugin.yaml`, `plugin.py`, `trang/index.html`, `trang/app.js`, `trang/style.css`
- Test: `tests/test_plugin.py`

**Interfaces:**
- Consumes: mọi module trên.
- Produces: `plugin.register(ctx)`: đọc `doc_cau_hinh()`.
  - Vai `chu`: mở `KhoChu(ctx.data_dir / "han-muc-chu.sqlite3")`, `web_chu.dang_ky`, không gọi `cai_dem`/`cai_cong`. `GET api/tinh-hinh` trả `{"vai": "chu"}`.
  - Vai `nhan_vien`/`nhan_vien_loi`: `KhoNV(ctx.data_dir / "han-muc-nv.sqlite3")`, `TrangThaiNV`, `cai_dem(lambda t, l: (kho.cong(t, l), tt.sau_khi_dem()))`, `cai_cong(tt.kiem)`, `NenDongBo`, `web_nv.dang_ky`. `ctx.on_unload`: dừng luồng, đóng kho. Không gỡ cửa khi unload (bản nạp kế tiếp sẽ thay `kiem`); tắt plugin hẳn thì cửa mất ở lần khởi động lại.
  - `bao(chu)` = `inbox.add(chu, kind="system", source="friday-han-muc", title="Hạn mức")` trong `try/except`.
  - Trang `""` → `trang/index.html` (gọi `api/tinh-hinh`, rồi vẽ trang chủ hoặc trang nhân viên theo `vai`, đúng hai khung phác trong spec mục 6.7; mã nối mới tạo hiện một lần kèm nút chép; số token hiện dạng "182 triệu").
  - `plugin.yaml`: `name: "Hạn mức"`, `slug: friday-han-muc`, `version: 1.0.0`, `enabled: false`, `min_mode: readonly`, `tools: []`, `hooks: []`, mô tả tiếng Việt và tiếng Anh.

- [ ] **Step 1: Viết test hỏng**: `test_vai_chu_khong_cai_cong` (nạp với `FRIDAY_HAN_MUC_CAU_HINH` trỏ tệp không có → `ClaudeSDK.query` không có `_friday_han_muc_kiem`; route `api/nv/dong-bo` có), `test_vai_nhan_vien_cai_cong_va_dem` (tệp cấu hình tạm hợp lệ → có cửa; `quota_scheduler.observe("p", "m", 5)` → `kho.dung_tuan(...) == 5`), `test_nap_lai_khong_dem_hai_lan` (gọi `register` hai lần → một lần `observe` cộng 5, không phải 10), `test_trang_index_co_hai_che_do` (index.html chứa chuỗi "Hạn mức nhân viên" và "Tuần này").
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Viết `plugin.yaml`, `plugin.py`, trang.
- [ ] **Step 4:** Chạy cả bộ test plugin → đạt. Chạy `bash friday/plugins/cai-dat.sh --kiem` → mọi plugin đạt.
- [ ] **Step 5:** Commit `"Hạn mức: lắp plugin và trang quản lý"`.

### Task 8: Mục thanh bên và viên hạn mức cạnh khung chat

**Files:**
- Modify: `friday/rebrand.py` (`PATCHES`: mục thanh bên trong `dashboard/console.js` ngay sau mục Zalo Auto; thêm `<script src="/static/friday-han-muc.js?v=1"></script>` vào bản vá `index.html` đang chèn `friday-welcome.js`)
- Create: `friday/brand/dashboard/friday-han-muc.js`
- Test: `friday/tests/test_han_muc_dashboard.py`, `friday/tests/test_han_muc_dashboard.js`

**Interfaces:**
- Consumes: `GET /ext/friday-han-muc/api/tinh-hinh`.
- Produces:
  - Mục thanh bên `{ id: "han_muc", label: "Hạn mức", launch() { window.open("/ext/friday-han-muc/", "_blank", "noopener"); } }`, biểu tượng SVG một vòng tiến độ màu FRIDAY.
  - `friday-han-muc.js`: gọi `api/tinh-hinh` lúc mở và mỗi 60 giây; `404` hoặc `vai !== "nhan_vien"` → không vẽ gì. Vai nhân viên → một viên nhỏ cố định cạnh khung soạn tin: `Tuần này 182/300 triệu`, thanh %, đổi sang màu cảnh báo từ 80%; `bi_chan` → viên hiện "Đã hết hạn mức tuần này" và bấm vào mở trang plugin. Hàm thuần `veVien(d) -> string` (HTML) để test bằng node.

- [ ] **Step 1: Viết test hỏng**: Python: sau `python3 friday/rebrand.py` trên cây hiện tại, `dashboard/console.js` có `id: "han_muc"` và `dashboard/index.html` có `friday-han-muc.js`; JS (node, theo mẫu `friday/tests/test_chat_dam_link.js`): `veVien({vai:"chu"}) === ""`, `veVien({vai:"nhan_vien", dung:182e6, tran:300e6, so_du_mua:0, bi_chan:false})` chứa `"182/300 triệu"`, `bi_chan:true` chứa `"Đã hết hạn mức tuần này"`.
- [ ] **Step 2:** Chạy → hỏng.
- [ ] **Step 3:** Sửa `PATCHES`, viết `friday-han-muc.js`, chạy `python3 friday/rebrand.py` (chạy lại nhiều lần không đổi thêm).
- [ ] **Step 4:** Chạy hai test → đạt; chạy lại toàn bộ test JS của dashboard (`for f in tests/js/*.js friday/tests/*.js; do node "$f"; done`, không dùng `timeout`) → không thêm test đỏ.
- [ ] **Step 5:** Commit `"Hạn mức: mục thanh bên và viên hạn mức cạnh khung chat"`.

### Task 9: Tài liệu và hướng dẫn cài cho nhân viên

**Files:**
- Create: `friday/plugins/friday-han-muc/HUONG-DAN-CAI.md`
- Modify: `friday/README.md` (thêm một dòng bảng cho `plugins/friday-han-muc/`)

- [ ] **Step 1:** Viết `HUONG-DAN-CAI.md`: (1) trên FRIDAY chủ: bật plugin "Hạn mức", đặt dòng liên hệ, thêm nhân viên, tạo mã nối; (2) trên máy nhân viên, bằng `root`: tạo `/etc/friday-han-muc.json` (`{"vai": "nhan_vien", "may_chu": "https://<FRIDAY chủ>", "ma_noi": "<dán mã>", "dia_chi": "<địa chỉ FRIDAY nhân viên>"}`), `chown root:root`, `chmod 644`; cài plugin bằng `bash friday/plugins/cai-dat.sh`, bật plugin, khởi động lại FRIDAY; (3) kiểm: trang Hạn mức của nhân viên hiện "Tuần này 0/300 triệu", trang chủ hiện "Đang chạy"; (4) khóa API Anthropic theo workspace tên nhân viên (spec mục 6.8); (5) giới hạn đã biết: rào mềm, tắt plugin thì trang chủ báo "mất liên lạc".
- [ ] **Step 2:** Thêm dòng README.
- [ ] **Step 3:** Commit `"Hạn mức: hướng dẫn cài và README"`.

### Task 10: Kiểm toàn bộ, PR, chạy thật

- [ ] **Step 1:** Chạy toàn bộ test plugin và `friday/tests` trên Mac → đạt. Chạy các test lõi liên quan: `"$HOME/FRIDAY OS/.venv/bin/python" -m pytest tests -q -k "usage or quota or engine or chatbot" -x` → không đỏ thêm so với nhánh `friday`.
- [ ] **Step 2:** Chạy thử trên Mac ở vai nhân viên với trần nhỏ: FRIDAY tạm (`JAVIS_STATE_DIR` tạm, cổng riêng), cấu hình trỏ một FRIDAY chủ chạy tạm ở cổng khác (tệp cấu hình đặt qua `FRIDAY_HAN_MUC_CAU_HINH`, `may_chu = http://127.0.0.1:<cổng>`), trần 1 token. Một lượt chat → bị chặn đúng lời; trang chủ hiện "Đã ngắt"; cộng thêm → bấm "Kiểm tra lại" → chat lại được; nút "Thử" của chatbot khi bị chặn không trả câu nào. Chụp màn hình hai trang.
- [ ] **Step 3:** Đẩy nhánh `han-muc-token`, mở PR vào `friday`, xem CI.
- [ ] **Step 4:** Báo anh kết quả kèm bằng chứng; gộp PR và cài lên FRIDAY của anh (vai chủ) chỉ sau khi anh đồng ý.
