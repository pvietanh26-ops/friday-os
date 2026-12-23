import asyncio
import unittest

import httpx

from tests._nap import nap

cong = nap("cong")
import claude_exit_reason  # noqa: E402
import claude_sdk_engine  # noqa: E402
import engine  # noqa: E402
import limit_learner  # noqa: E402
import turn_context  # noqa: E402
import claude_warm  # noqa: E402
import claude_agent_sdk  # noqa: E402
from claude_agent_sdk._internal.transport import Transport  # noqa: E402

LOI = cong.loi_chan("liên hệ người quản lý để mua thêm hạn mức")


def chay(coro):
    return asyncio.run(coro)


async def gom(agen):
    return [ev async for ev in agen]


class _DongCoGia:
    da_chay = 0

    async def query(self, prompt):
        _DongCoGia.da_chay += 1
        yield {"type": "text", "content": "xin chào"}


class _Mang:
    """Đếm yêu cầu thật đi ra mạng; trả 200 rỗng thay vì gửi."""

    def __init__(self):
        self.goi = []

    def __enter__(self):
        self._goc_async = httpx.AsyncClient.send
        self._goc_sync = httpx.Client.send
        mang = self

        async def send_async(client, request, **kw):
            mang.goi.append(str(request.url))
            return httpx.Response(200, json={}, request=request)

        def send_sync(client, request, **kw):
            mang.goi.append(str(request.url))
            return httpx.Response(200, json={}, request=request)

        httpx.AsyncClient.send = send_async
        httpx.Client.send = send_sync
        return self

    def __exit__(self, *a):
        httpx.AsyncClient.send = self._goc_async
        httpx.Client.send = self._goc_sync


class _ChayThat(Exception):
    """Đường ống giả bị mở: lệnh đã đi tới bước chạy chương trình claude thật."""


class _DuongOngGia(Transport):
    """Thay chương trình claude: bị mở là ném _ChayThat, để bài kiểm hỏng nhanh thay vì chạy thật."""

    async def connect(self):
        raise _ChayThat()

    async def write(self, data):
        raise _ChayThat()

    def read_messages(self):
        raise _ChayThat()

    async def close(self):
        pass

    def is_ready(self):
        return False

    async def end_input(self):
        pass


class TestCong(unittest.TestCase):
    def setUp(self):
        self.trang_thai = {"loi": None}
        self._dich_query = cong.DICH_QUERY
        cong.DICH_QUERY = cong.DICH_QUERY + [("tests.test_cong", "_DongCoGia")]
        _DongCoGia.da_chay = 0

    def tearDown(self):
        cong.go_cong()
        cong.DICH_QUERY = self._dich_query

    def kiem(self):
        return self.trang_thai["loi"]

    def test_loi_chan_dung_chu(self):
        self.assertEqual(LOI, "Đã hết hạn mức token tuần này.\nFRIDAY tạm ngừng mọi việc dùng AI, kể cả trả lời "
                              "khách.\nMuốn dùng tiếp: liên hệ người quản lý để mua thêm hạn mức.")

    def test_query_bi_chan_tra_su_kien_loi(self):
        cong.cai_cong(self.kiem)
        self.trang_thai["loi"] = LOI
        evs = chay(gom(_DongCoGia().query("hi")))
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["type"], "error")
        self.assertIn("Đã hết hạn mức token tuần này.", evs[0]["content"])
        self.assertTrue(evs[0]["han_muc_het"])
        self.assertEqual(_DongCoGia.da_chay, 0)

    def test_query_cho_qua_khi_con(self):
        cong.cai_cong(self.kiem)
        evs = chay(gom(_DongCoGia().query("hi")))
        self.assertEqual(evs, [{"type": "text", "content": "xin chào"}])

    def test_claude_sdk_query_duoc_boc(self):
        goc = claude_sdk_engine.ClaudeSDK.query
        cong.cai_cong(self.kiem)
        self.assertIsNot(claude_sdk_engine.ClaudeSDK.query, goc)
        cong.go_cong()
        self.assertIs(claude_sdk_engine.ClaudeSDK.query, goc)

    def test_engine_stream_bi_chan_khong_ra_mang(self):
        cong.cai_cong(self.kiem)
        self.trang_thai["loi"] = LOI
        with _Mang() as mang:
            cong.cai_cong(self.kiem)   # cài lại sau khi thay send giả: cửa phải bọc lớp ngoài cùng
            evs = chay(gom(engine.openrouter_stream("k", "m", [{"role": "user", "content": "hi"}])))
        loi = [e for e in evs if e.get("type") == "error"]
        self.assertTrue(loi and "Đã hết hạn mức token tuần này." in loi[0]["content"], evs)
        self.assertEqual(mang.goi, [])

    def test_engine_openai_stream_bi_chan(self):
        with _Mang() as mang:
            cong.cai_cong(self.kiem)
            self.trang_thai["loi"] = LOI
            evs = chay(gom(engine.openai_stream("k", "gpt", [{"role": "user", "content": "hi"}])))
        self.assertTrue(any("Đã hết hạn mức token tuần này." in str(e.get("content")) for e in evs), evs)
        self.assertEqual(mang.goi, [])

    def test_khong_chan_tin_nhan_ngoai_ai(self):
        with _Mang() as mang:
            cong.cai_cong(self.kiem)
            self.trang_thai["loi"] = LOI

            async def gui():
                async with httpx.AsyncClient() as c:
                    await c.post("https://api.telegram.org/botX/sendMessage", json={})
                    await c.post("https://open.larksuite.com/open-apis/im/v1/messages", json={})
                    await c.post("https://discord.com/api/v10/channels/1/messages", json={})
                    await c.get("https://api.openai.com/v1/models")
            chay(gui())
            httpx.Client().post("https://api.github.com/repos/x/y/issues", json={})
        self.assertEqual(len(mang.goi), 5)

    def test_chan_moi_cua_ai_bang_httpx(self):
        with _Mang() as mang:
            cong.cai_cong(self.kiem)
            self.trang_thai["loi"] = LOI
            for url in ("https://api.anthropic.com/v1/messages",
                        "https://api.openai.com/v1/audio/speech",
                        "https://chatgpt.com/backend-api/codex/responses",
                        "https://generativelanguage.googleapis.com/v1beta/models/g:generateContent",
                        "https://api.elevenlabs.io/v1/text-to-speech/abc",
                        "https://llm.cong-ty.vn/v1/chat/completions",
                        "https://proxy.cong-ty.vn/v1/messages"):
                with self.assertRaises(cong.HanMucHet, msg=url):
                    httpx.Client().post(url, json={})
        self.assertEqual(mang.goi, [])

    def test_luot_da_cho_qua_thi_chay_not(self):
        with _Mang() as mang:
            cong.cai_cong(self.kiem)

            async def mot_luot():
                async with httpx.AsyncClient() as c:
                    await c.post("https://api.openai.com/v1/chat/completions", json={})
                    self.trang_thai["loi"] = LOI           # chạm trần giữa lượt
                    await c.post("https://api.openai.com/v1/chat/completions", json={})

            async def luot_moi():
                async with httpx.AsyncClient() as c:
                    await c.post("https://api.openai.com/v1/chat/completions", json={})

            async def ca_hai():
                tk = turn_context.bind({"la_chu": True})
                try:
                    await mot_luot()
                finally:
                    turn_context.reset(tk)
                tk = turn_context.bind({"la_chu": True})
                try:
                    with self.assertRaises(cong.HanMucHet):
                        await luot_moi()
                finally:
                    turn_context.reset(tk)
            chay(ca_hai())
        self.assertEqual(len(mang.goi), 2)

    def test_single_tool_plan_bi_chan(self):
        with _Mang() as mang:
            cong.cai_cong(self.kiem)
            self.trang_thai["loi"] = LOI
            spec = {"function": {"name": "f", "parameters": {"type": "object"}}}
            kq = chay(engine.single_tool_plan("openai", "k", "gpt", [{"role": "user", "content": "x"}],
                                              "off", spec))
        self.assertEqual(kq["status"], "error")
        self.assertEqual(mang.goi, [])

    def test_cai_hai_lan_khong_chong(self):
        goc = claude_sdk_engine.ClaudeSDK.query
        cong.cai_cong(lambda: None)
        lop1 = claude_sdk_engine.ClaudeSDK.query
        cong.cai_cong(self.kiem)
        self.assertIs(claude_sdk_engine.ClaudeSDK.query, lop1)
        self.assertIs(lop1.__wrapped__, goc)
        self.trang_thai["loi"] = LOI
        evs = chay(gom(_DongCoGia().query("hi")))
        self.assertEqual(evs[0]["type"], "error")

    def test_boc_khac_ben_ngoai_van_dung_kiem_moi(self):
        goc = claude_sdk_engine.ClaudeSDK.query
        try:
            cong.cai_cong(lambda: None)
            claude_exit_reason.install()
            claude_exit_reason.install()
            ngoai = claude_sdk_engine.ClaudeSDK.query
            self.assertIs(ngoai.__wrapped__.__wrapped__, goc)   # exit_reason → cửa → gốc, không lớp thừa
            cong.cai_cong(self.kiem)                               # bản nạp mới của plugin
            self.assertIs(claude_sdk_engine.ClaudeSDK.query, ngoai)
            self.trang_thai["loi"] = LOI
            sdk = claude_sdk_engine.ClaudeSDK.__new__(claude_sdk_engine.ClaudeSDK)
            evs = chay(gom(claude_sdk_engine.ClaudeSDK.query(sdk, "hi")))
            self.assertEqual(evs[0]["type"], "error")
            self.assertIn("Đã hết hạn mức token tuần này.", evs[0]["content"])
        finally:
            cong.go_cong()
            claude_sdk_engine.ClaudeSDK.query = goc

    def test_loi_chan_khong_bi_hieu_la_het_goi(self):
        self.assertFalse(limit_learner.subscription_dominates(LOI))
        self.assertIsNone(limit_learner.subscription_span(LOI))
        self.assertIsNone(limit_learner.parse_subscription_limit(LOI))
        self.assertIsNone(limit_learner.parse_limit_error(429, LOI))
        self.assertEqual(claude_exit_reason.rewrite({"type": "error", "content": LOI})["content"], LOI)

    def test_kiem_loi_thi_chan(self):
        def hong():
            raise RuntimeError("kho hỏng")
        cong.cai_cong(hong)
        evs = chay(gom(_DongCoGia().query("hi")))
        self.assertEqual(evs[0]["type"], "error")
        self.assertEqual(_DongCoGia.da_chay, 0)


    def test_claude_warm_query_bi_chan(self):
        # Đường chat chính của FRIDAY (main.py) gọi claude_warm.query, không qua ClaudeSDK.query.
        cong.cai_cong(self.kiem)
        self.trang_thai["loi"] = LOI
        evs = chay(gom(claude_warm.query(object(), "hi", "phien-1")))
        self.assertEqual(len(evs), 1, evs)
        self.assertEqual(evs[0]["type"], "error")
        self.assertIn("Đã hết hạn mức token tuần này.", evs[0]["content"])
        self.assertTrue(evs[0]["han_muc_het"])

    def test_claude_warm_query_go_cua_tra_lai_goc(self):
        goc = claude_warm.query
        cong.cai_cong(self.kiem)
        self.assertIsNot(claude_warm.query, goc)
        cong.go_cong()
        self.assertIs(claude_warm.query, goc)

    def test_sdk_client_bi_chan_truoc_khi_chay_claude(self):
        # Giọng nói Claude (voice_brain), tự cải thiện, đường chat giữ ấm: đều mở ClaudeSDKClient trực tiếp.
        cong.cai_cong(self.kiem)
        self.trang_thai["loi"] = LOI
        kh = claude_agent_sdk.ClaudeSDKClient(options=claude_agent_sdk.ClaudeAgentOptions(), transport=_DuongOngGia())
        with self.assertRaises(cong.HanMucHet):
            chay(kh.connect())
        with self.assertRaises(cong.HanMucHet):
            chay(kh.query("hi"))

    def test_sdk_ham_query_bi_chan_truoc_khi_chay_claude(self):
        cong.cai_cong(self.kiem)
        self.trang_thai["loi"] = LOI
        with self.assertRaises(cong.HanMucHet):
            chay(gom(claude_agent_sdk.query(prompt="hi", transport=_DuongOngGia())))

    def test_sdk_client_con_han_muc_thi_cho_qua(self):
        cong.cai_cong(self.kiem)
        kh = claude_agent_sdk.ClaudeSDKClient(options=claude_agent_sdk.ClaudeAgentOptions(), transport=_DuongOngGia())
        with self.assertRaises(_ChayThat):
            chay(kh.connect())


if __name__ == "__main__":
    unittest.main()
