import asyncio
import sys
import types
import unittest
from pathlib import Path

from tests._tai import CONN, MoiTruong, goi, mod, ts

web = mod("web")
cong_mod = mod("cong")


class CtxGia:
    """Giả PluginContext (cùng tên hàm)."""
    def __init__(self, data_dir):
        self.slug = "friday-datcarplay"
        self.vault_root = None
        self.dir = Path(__file__).resolve().parent.parent
        self._data = Path(data_dir)
        self.http, self.hooks, self.unload, self.tools = [], {}, [], {}

    @property
    def data_dir(self):
        self._data.mkdir(parents=True, exist_ok=True)
        return self._data

    def register_http(self, path, handler, methods=("GET",), public=False, no_cookie=False):
        assert not (no_cookie and not public)
        self.http.append({"path": path, "handler": handler, "methods": tuple(methods), "public": public,
                          "no_cookie": no_cookie})

    def register_hook(self, event, cb):
        self.hooks.setdefault(event, []).append(cb)

    def register_tool(self, name, *a, **kw):
        self.tools[name] = True

    def on_unload(self, fn):
        self.unload.append(fn)


def ung_dung(ctx, co_phien_friday: bool):
    """Dựng lại cách lõi chuyển request tới plugin: đường không công khai đòi phiên FRIDAY; đường no_cookie bị gỡ cookie."""
    from starlette.applications import Starlette
    from starlette.requests import Request
    from starlette.responses import JSONResponse, Response
    from starlette.routing import Route

    async def chuyen(request):
        rest = request.path_params.get("rest", "")
        r = next((x for x in ctx.http if x["path"] == rest and request.method in x["methods"]), None)
        if not r:
            return JSONResponse({"error": "not_found"}, status_code=404)
        if not r["public"] and not co_phien_friday:
            return JSONResponse({"error": "login"}, status_code=401)
        if r["no_cookie"]:
            scope = dict(request.scope)
            scope["headers"] = [(k, v) for k, v in scope["headers"] if k.lower() != b"cookie"]
            request = Request(scope, request.receive)
        kq = await r["handler"](request, ctx) if asyncio.iscoroutinefunction(r["handler"]) else r["handler"](request, ctx)
        if isinstance(kq, Response):
            return kq
        return JSONResponse(kq)

    return Starlette(routes=[Route("/ext/friday-datcarplay/{rest:path}", chuyen, methods=["GET", "POST"])])


class TestWeb(unittest.TestCase):
    def setUp(self):
        from starlette.testclient import TestClient
        self.mt = MoiTruong(now=ts(2026, 11, 26, 10))
        self.mt.cong.them_chat(1, "c1", "Anh Hùng")
        self.mt.cong.them_chat(5, "x1", "Nick khác", tk="zalo_personal:nick-khac")
        self.mt.xt.dat_mat_khau("datcarplay", "mat-khau-dai-1")
        self.ctx = CtxGia(self.mt.goc / "du-lieu")
        web.dang_ky(self.ctx, lambda: self.mt.nv, lambda: self.mt.xt)
        self.c = TestClient(ung_dung(self.ctx, co_phien_friday=False))
        self.qt = TestClient(ung_dung(self.ctx, co_phien_friday=True))
        r = self.c.post("/ext/friday-datcarplay/api/dang-nhap", json={"ten": "datcarplay", "mk": "mat-khau-dai-1"})
        self.assertEqual(r.status_code, 200)
        self.h = {"Authorization": "Bearer " + r.json()["token"]}

    def tearDown(self):
        self.mt.don()

    def test_phan_loai_duong(self):
        cong_khai = {r["path"] for r in self.ctx.http if r["public"]}
        for r in self.ctx.http:
            if r["public"]:
                self.assertTrue(r["no_cookie"], f"{r['path']}: đường công khai phải gỡ cookie")
            if r["path"].startswith("qt/") or r["path"].startswith("quan-tri"):
                self.assertFalse(r["public"], f"{r['path']}: quản trị phải đòi đăng nhập FRIDAY")
        self.assertTrue({"", "app.js", "style.css", "api/dang-nhap", "api/khach", "api/gui"} <= cong_khai)

    def test_moi_api_tru_dang_nhap_can_phien(self):
        for r in self.ctx.http:
            p = r["path"]
            if not r["public"] or not p.startswith("api/") or p in ("api/dang-nhap", "api/dang-xuat"):
                continue
            m = r["methods"][0]
            for h in ({}, {"Authorization": "Bearer sai"}, {"Cookie": "javis_session=abc"}):
                res = self.c.request(m, "/ext/friday-datcarplay/" + p, headers=h, json={})
                self.assertEqual(res.status_code, 401, f"{m} {p} {h}")

    def test_trang_co_csp_va_khong_luu_dem(self):
        for p in ("", "app.js", "style.css"):
            r = self.c.get("/ext/friday-datcarplay/" + p)
            self.assertEqual(r.status_code, 200)
            self.assertIn("require-trusted-types-for 'script'", r.headers["content-security-policy"])
            self.assertIn("frame-ancestors 'none'", r.headers["content-security-policy"])
            self.assertEqual(r.headers["cache-control"], "no-store")
        r = self.c.get("/ext/friday-datcarplay/api/khach", headers=self.h)
        self.assertIn("default-src 'none'", r.headers["content-security-policy"])

    def test_quan_tri_khong_vao_duoc_khi_khong_co_phien_friday(self):
        for p, m in (("quan-tri", "GET"), ("qt/tong-quan", "GET"), ("qt/nguoi-dung", "POST"), ("qt/cai-dat", "POST")):
            self.assertEqual(self.c.request(m, "/ext/friday-datcarplay/" + p, headers=self.h, json={}).status_code, 401)
        r = self.qt.get("/ext/friday-datcarplay/qt/tong-quan")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["nguoi_dung"][0]["ten"], "datcarplay")

    def test_dat_khong_doi_duoc_nick_va_chat_luyen(self):
        r = self.c.post("/ext/friday-datcarplay/api/cai-dat", headers=self.h,
                        json={"conn_id": "nick-khac", "bot_ma_chat": "c1", "gia_ban": "800.000", "ai_tu_tra_loi": False})
        self.assertTrue(self.mt.kho.cai_dat()["ai_tu_tra_loi"], "anh Đạt không tự đổi được chế độ bot")
        self.assertEqual(r.status_code, 200)
        cd = self.mt.kho.cai_dat()
        self.assertEqual((cd["conn_id"], cd["bot_ma_chat"], cd["gia_ban"]), (CONN, "", 800000))
        r = self.c.post("/ext/friday-datcarplay/api/cai-dat", headers=self.h, json={"link_nhom": "https://lua.com/x"})
        self.assertEqual(r.status_code, 400)

    def test_chat_nick_khac_tra_404(self):
        self.assertEqual(self.c.get("/ext/friday-datcarplay/api/chat?id=5", headers=self.h).status_code, 404)
        self.assertEqual(self.c.get("/ext/friday-datcarplay/api/chat?id=1", headers=self.h).status_code, 200)
        r = self.c.post("/ext/friday-datcarplay/api/gui", headers=self.h,
                        json={"id": 5, "req_id": "req-12345678", "text": "x", "loai": "tay"})
        self.assertEqual(r.status_code, 404)
        self.assertFalse(any(g[0] == "gui_tay" for g in self.mt.cong.goi))

    def test_gui_va_dang_xuat(self):
        r = self.c.post("/ext/friday-datcarplay/api/gui", headers=self.h,
                        json={"id": 1, "req_id": "req-12345678", "text": "Dạ em chào anh", "loai": "nhap"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn(("gui_nhap", 1, "Dạ em chào anh"), self.mt.cong.goi)
        self.c.post("/ext/friday-datcarplay/api/dang-xuat", headers=self.h)
        self.assertEqual(self.c.get("/ext/friday-datcarplay/api/toi", headers=self.h).status_code, 401)

    def test_dang_nhap_sai_ghi_nhat_ky_bao_mat_va_khoa(self):
        for i in range(5):
            r = self.c.post("/ext/friday-datcarplay/api/dang-nhap", json={"ten": "datcarplay", "mk": "sai"},
                            headers={"x-test-ip": "9.9.9.9"})
        self.assertEqual(r.status_code, 401)
        r = self.c.post("/ext/friday-datcarplay/api/dang-nhap", json={"ten": "datcarplay", "mk": "mat-khau-dai-1"},
                        headers={"x-test-ip": "9.9.9.9"})
        self.assertEqual(r.status_code, 429)
        # 5 lần sai + 1 lần bị từ chối khi đang khoá: đều vào nhật ký bảo mật của FRIDAY.
        self.assertEqual(sum(1 for g in self.mt.cong.goi if g[:2] == ("bao_mat", "plugin_login_failed")), 6)

    def test_than_qua_lon_bi_chan(self):
        r = self.c.post("/ext/friday-datcarplay/api/luu-khach", headers=self.h,
                        content=b'{"id":1,"ghi_chu":"' + b"x" * 70000 + b'"}')
        self.assertEqual(r.status_code, 400)

    def test_quan_tri_cai_bot_ma_va_chan_bot(self):
        r = self.qt.post("/ext/friday-datcarplay/qt/cai-dat", json={"bot_ma_chat": "botma", "nhom_nhan_ma": "nhom1",
                                                                     "mau_xin_ma": "{vin}", "mau_tra_ma": "{ten}: {ma}"})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertIn(("chan_bot", "botma", False), self.mt.cong.goi)
        self.assertIn(("chan_bot", "nhom1", True), self.mt.cong.goi)
        self.assertGreater(self.mt.kho.cai_dat()["xin_ma_tu_luc"], 0, "mới bật bot mã thì ghi mốc thời gian")
        self.assertEqual(self.qt.post("/ext/friday-datcarplay/qt/cai-dat", json={"mau_xin_ma": "xin mã"}).status_code, 400)
        self.assertEqual(self.qt.post("/ext/friday-datcarplay/qt/cai-dat", json={"mau_tra_ma": "xong"}).status_code, 400)

    def test_quan_tri_doi_che_do_bot(self):
        r = self.qt.post("/ext/friday-datcarplay/qt/cai-dat", json={"ai_tu_tra_loi": False})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(self.mt.kho.cai_dat()["ai_tu_tra_loi"])

    def test_api_che_do_can_phien(self):
        self.assertEqual(self.c.post("/ext/friday-datcarplay/api/che-do", json={"id": 1, "che_do": "human"}).status_code, 401)
        r = self.c.post("/ext/friday-datcarplay/api/che-do", headers=self.h, json={"id": 1, "che_do": "human"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.mt.cong.conv[1]["mode"], "human")

    def test_api_them_khach(self):
        self.assertEqual(self.c.post("/ext/friday-datcarplay/api/them-khach", json={"ten": "A"}).status_code, 401)
        r = self.c.post("/ext/friday-datcarplay/api/them-khach", headers=self.h, json={"ten": "Anh Minh", "ket_qua": "da_cai"})
        self.assertEqual(r.status_code, 200, r.text)
        kid = r.json()["id"]
        r = self.c.get("/ext/friday-datcarplay/api/chat?id=" + kid, headers=self.h)
        self.assertEqual((r.status_code, r.json()["tay"]), (200, True))
        r = self.c.post("/ext/friday-datcarplay/api/gui", headers=self.h,
                        json={"id": kid, "req_id": "req-tay00009", "text": "x", "loai": "tay"})
        self.assertEqual(r.status_code, 400)

    def test_tai_media_quan_tri(self):
        r = self.qt.post("/ext/friday-datcarplay/qt/media", files={"tep": ("fb.mp4", b"0" * 2048, "video/mp4")})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["loai"], "video")
        r = self.qt.post("/ext/friday-datcarplay/qt/media", files={"tep": ("x.html", b"<script>", "text/html")})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(len(list((self.mt.goc / "media").glob("*.tam"))), 0, "không để lại file tạm")


class TestCongThat(unittest.TestCase):
    """CongThat gọi đúng endpoint Hộp thư, và /ai-reply luôn ở chế độ nháp."""

    def setUp(self):
        self.goi = []
        goi_ra = self.goi

        class R:
            def __init__(self, path, fn):
                self.path, self.methods, self.endpoint = path, {"POST"}, fn

        async def ai_reply(conv_id, mode, instruction):
            goi_ra.append(("ai-reply", conv_id, mode, instruction))
            return {"ok": True, "text": "nháp"}

        async def draft(conv_id, action, text):
            goi_ra.append(("draft", conv_id, action, text))
            return {"ok": True}

        async def reply(conv_id, text):
            goi_ra.append(("reply", conv_id, text))
            from starlette.responses import JSONResponse
            return JSONResponse({"ok": False, "code": "send_failed", "error": "mất mạng"}, status_code=400)

        rc = types.ModuleType("routes.conversations")
        rc.router = types.SimpleNamespace(routes=[R("/conversations/{conv_id}/ai-reply", ai_reply),
                                                  R("/conversations/{conv_id}/draft", draft),
                                                  R("/conversations/{conv_id}/reply", reply)])
        self._cu = {k: sys.modules.get(k) for k in ("routes", "routes.conversations")}
        sys.modules["routes"] = types.ModuleType("routes")
        sys.modules["routes.conversations"] = rc
        self.cong = cong_mod.CongThat()

    def tearDown(self):
        for k, v in self._cu.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v

    def test_ai_soan_luon_la_nhap(self):
        asyncio.run(self.cong.ai_soan(7, ""))
        asyncio.run(self.cong.ai_soan(7, "nhắc USB"))
        self.assertTrue(all(g[2] == "draft" for g in self.goi if g[0] == "ai-reply"))

    def test_gui_nhap_bo_nhap_gui_tay(self):
        self.assertTrue(asyncio.run(self.cong.gui_nhap(7, "Dạ"))["ok"])
        asyncio.run(self.cong.bo_nhap(7))
        r = asyncio.run(self.cong.gui_tay(7, "hi"))
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "mất mạng")
        self.assertEqual([g[:3] for g in self.goi],
                         [("draft", 7, "send"), ("draft", 7, "discard"), ("reply", 7, "hi")])

    def test_khong_thay_endpoint_thi_tu_choi(self):
        sys.modules["routes.conversations"].router.routes = []
        with self.assertRaises(cong_mod.LoiCong):
            asyncio.run(self.cong.gui_nhap(7, "Dạ"))


class TestDangKyPlugin(unittest.TestCase):
    def test_nap_lai_bo_module_con_cu(self):
        import importlib.util
        from tests._tai import GOC, TEN
        goi()
        luu = {k: v for k, v in sys.modules.items() if k == TEN or k.startswith(TEN + ".")}
        cu = sys.modules[TEN + ".web"]
        try:
            spec = importlib.util.spec_from_file_location(TEN, str(GOC / "plugin.py"), submodule_search_locations=[str(GOC)])
            m = importlib.util.module_from_spec(spec)
            sys.modules[TEN] = m
            spec.loader.exec_module(m)
            self.assertIsNot(sys.modules[TEN + ".web"], cu, "nạp lại phải lấy web.py mới trên đĩa")
        finally:
            # Trả lại module cũ cho các bài kiểm thử khác (chúng giữ tham chiếu tới module đã nạp lúc đầu).
            for k in [k for k in sys.modules if k == TEN or k.startswith(TEN + ".")]:
                sys.modules.pop(k, None)
            sys.modules.update(luu)

    def test_register_khong_co_tool_co_hook_va_trang(self):
        import tempfile
        ctx = CtxGia(tempfile.mkdtemp(prefix="fdcp-ctx-"))
        goi().register(ctx)
        try:
            self.assertEqual(ctx.tools, {}, "CRM không mở tool cho bộ não AI")
            self.assertEqual(list(ctx.hooks), ["chatbot_turn_context"])
            self.assertTrue(asyncio.iscoroutinefunction(ctx.hooks["chatbot_turn_context"][0]))
            self.assertTrue(any(r["path"] == "quan-tri" and not r["public"] for r in ctx.http))
            # Hook lỗi (chưa cấu hình, lõi giả không có) thì im, không làm hỏng lượt soạn.
            self.assertIsNone(asyncio.run(ctx.hooks["chatbot_turn_context"][0](
                channel="zalo_personal", account_id="x", chat_id="y", chat_type="private")))
        finally:
            for f in ctx.unload:
                f()


if __name__ == "__main__":
    unittest.main()
