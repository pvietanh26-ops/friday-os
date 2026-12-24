"""Bài kiểm phủ kín: bản cập nhật FRIDAY thêm động cơ AI hay đường gọi mạng mới mà chưa qua cửa thì bài này đỏ.

Cửa HTTP nằm ở httpx nên mọi module dùng httpx đã được phủ. Bài này canh hai thứ còn lại:
(a) lớp động cơ mới (có `async def query(self, ...)`) chạy chương trình ngoài;
(b) module gọi mạng bằng thư viện khác httpx.
"""
import ast
import unittest
from pathlib import Path

from tests._nap import SERVER, nap

cong = nap("cong")

# Lớp có query nhưng chỉ chuyển tiếp sang động cơ đã có cửa.
CHUYEN_TIEP = {
    "aux_engine._ApiAuxEngine": "gọi engine.py (httpx, đã có cửa)",
    "aux_engine._FallbackChain": "gọi lần lượt các động cơ khác",
    "main._PlanRotation": "chuyển tiếp sang eng.query của tài khoản đang dùng",
}
# Module gọi mạng không qua httpx, kèm lý do không cần cửa (hoặc cửa nằm ở đâu).
MANG_KHAC = {
    "voice_live": "gọi thoại AI qua websockets: cửa ở connect (cong.py lớp 3)",
    "discord_bot": "kênh chat Discord, không phải AI",
    "lark_bot": "kênh chat Lark/Feishu, không phải AI",
    "slack_bot": "kênh chat Slack, không phải AI",
    "sdk_update": "đọc phiên bản trên PyPI",
    "star_nudge": "đọc số sao GitHub",
    "cdp_client": "điều khiển trình duyệt trên máy, không phải AI",
    "install_ping": "báo số bản cài cho nhà phát triển Javis, không phải AI",
    "npm_latest": "đọc phiên bản trên npm",
    "muse": "chỉ quản lý tài khoản Muse; lượt chat đi qua httpx (đường /v1/chat/completions, đã có cửa)",
    "updater": "kiểm bản cập nhật FRIDAY",
}
THU_VIEN_MANG = {"aiohttp", "requests", "websockets", "urllib.request", "http.client", "openai", "anthropic",
                 "google.genai", "google.generativeai", "groq", "litellm"}


def _cac_module():
    for p in sorted(SERVER.glob("*.py")):
        try:
            yield p.stem, ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue


class TestPhuKin(unittest.TestCase):
    def test_moi_lop_dong_co_deu_co_cua(self):
        co_cua = {f"{m}.{c}" for m, c in cong.DICH_QUERY}
        thieu = []
        for mod, cay in _cac_module():
            for nut in ast.walk(cay):
                if not isinstance(nut, ast.ClassDef):
                    continue
                for ham in nut.body:
                    if (isinstance(ham, ast.AsyncFunctionDef) and ham.name == "query" and ham.args.args
                            and ham.args.args[0].arg == "self"):
                        ten = f"{mod}.{nut.name}"
                        if ten not in co_cua and ten not in CHUYEN_TIEP:
                            thieu.append(ten)
        self.assertEqual(thieu, [], "Lớp động cơ mới chưa có cửa hạn mức: thêm vào cong.DICH_QUERY")

    def test_khong_co_duong_mang_la(self):
        la = []
        for mod, cay in _cac_module():
            dung = set()
            for nut in ast.walk(cay):
                if isinstance(nut, ast.Import):
                    dung |= {a.name for a in nut.names}
                elif isinstance(nut, ast.ImportFrom) and nut.module:
                    dung.add(nut.module)
            trung = {t for t in dung if t in THU_VIEN_MANG or t.split(".")[0] in {"aiohttp", "websockets",
                                                                                 "requests", "openai",
                                                                                 "anthropic", "groq", "litellm"}}
            if trung and mod not in MANG_KHAC:
                la.append(f"{mod}: {sorted(trung)}")
        self.assertEqual(la, [], "Module gọi mạng không qua httpx: thêm cửa vào cong.py hoặc ghi lý do vào MANG_KHAC")

    def test_khong_buoc_ham_query_cua_sdk_luc_nap(self):
        # Cửa bọc claude_agent_sdk.query trên module. "from claude_agent_sdk import query" giữ hàm gốc từ lúc nạp
        # và đi vòng qua cửa; ClaudeSDKClient thì an toàn vì cửa nằm trên chính lớp.
        la = []
        for mod, cay in _cac_module():
            for nut in ast.walk(cay):
                if isinstance(nut, ast.ImportFrom) and (nut.module or "").startswith("claude_agent_sdk"):
                    if any(a.name == "query" for a in nut.names):
                        la.append(mod)
        self.assertEqual(la, [], "Gọi claude_agent_sdk.query qua tên module (import claude_agent_sdk) để đi qua cửa")

    def test_cac_dich_deu_tim_thay(self):
        nhan = cong.cai_cong(lambda: None)
        try:
            self.assertEqual([n for n in nhan if n.startswith("thieu:")], [])
            self.assertIn("claude_sdk_engine.ClaudeSDK.query", nhan)
            self.assertIn("httpx.AsyncClient.send", nhan)
            self.assertTrue(any(n.startswith("voice_live.") for n in nhan))
            for n in ("claude_warm.query", "claude_agent_sdk.ClaudeSDKClient.connect",
                      "claude_agent_sdk.ClaudeSDKClient.query", "claude_agent_sdk.query",
                      "cloud_policy.recheck_submission"):
                self.assertIn(n, nhan)
        finally:
            cong.go_cong()

    def test_cloud_bi_chan_truoc_khi_gui(self):
        import cloud_policy
        import cloud_store
        cong.cai_cong(lambda: "hết hạn mức")
        try:
            with self.assertRaises(cloud_store.Conflict):
                cloud_policy.recheck_submission({}, True)
        finally:
            cong.go_cong()


if __name__ == "__main__":
    unittest.main()
