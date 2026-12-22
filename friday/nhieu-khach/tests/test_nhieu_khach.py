"""Kiểm sổ và cổng. Chạy: python -m unittest discover -s friday/nhieu-khach/tests (cần requirements.txt)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cong  # noqa: E402
import kho as k_  # noqa: E402

BI_MAT, GOC = "x" * 40, "https://f.vn"


class Nen(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tam = tempfile.TemporaryDirectory()
        self.addCleanup(self.tam.cleanup)
        self.kho = k_.Kho(self.tam.name + "/so.db", BI_MAT)
        self.a, self.ma_a = self.kho.tao_khach("shop-a", "A", "a@x.vn")
        self.b, self.ma_b = self.kho.tao_khach("shop-b", "B", "b@x.vn")


class So(Nen):
    def test_khoa_rieng_va_doi_duoc(self):
        a, b = self.kho.khach(self.a), self.kho.khach(self.b)
        self.assertNotEqual(self.kho.mk_ban(a), self.kho.mk_ban(b))
        self.kho.doi_khoa(self.a)
        self.assertNotEqual(self.kho.mk_ban(a), self.kho.mk_ban(self.kho.khach(self.a)))

    def test_link_mat_khau_mot_lan_va_dang_xuat_het(self):
        tid = self.kho.dat_mat_khau(self.ma_a, "mat-khau-dai")
        phien = self.kho.cap_ma("phien", tid, 99)
        with self.assertRaises(k_.Loi):
            self.kho.dat_mat_khau(self.ma_a, "mat-khau-khac")
        self.kho.dat_mat_khau(self.kho.ma_mat_khau_khach(self.a), "mat-khau-moi")
        self.assertIsNone(self.kho.doc_ma("phien", phien))
        self.assertIsNone(self.kho.dang_nhap("a@x.vn", "mat-khau-dai"))
        self.assertTrue(self.kho.dang_nhap("A@x.vn", "mat-khau-moi"))
        self.assertIsNone(self.kho.dang_nhap("b@x.vn", ""))            # chưa đặt mật khẩu thì không vào được

    def test_dia_chi_xau(self):
        for s in ("ad", "admin", "a--b", "-abc", "abc-", "a.b.c", "é-shop", "a" * 31):
            with self.subTest(s), self.assertRaises(k_.Loi):
                self.kho.tao_khach(s, "X", s.encode().hex()[:20] + "@x.vn")

    def test_khoa_khach_huy_phien(self):
        tid = self.kho.dat_mat_khau(self.ma_a, "mat-khau-dai")
        ma = self.kho.cap_ma("ban", tid, 99)
        self.kho.dat_trang_thai(self.a, "khoa")
        self.assertIsNone(self.kho.doc_ma("ban", ma))


def friday_gia(ten: str, mk: str) -> FastAPI:
    """Một FRIDAY giả: đăng nhập thật bằng cookie, trả lại đúng những gì nó nhận."""
    app = FastAPI()
    app.state.so_lan = 0

    @app.api_route("/{p:path}", methods=["GET", "POST"])
    async def moi(p: str, req: Request):
        if p == "auth/login":
            f = await req.form()
            if f["password"] != mk:
                return JSONResponse({}, 401)
            app.state.so_lan += 1
            r = JSONResponse({"ok": True})
            r.set_cookie("javis_session", f"{ten}-{app.state.so_lan}")
            return r
        vao = req.cookies.get("javis_session") == f"{ten}-{app.state.so_lan}"
        if p == "auth/status":
            return {"authed": vao}
        if p == "bi-mat" and not vao:
            return JSONResponse({"auth_required": True}, 401)

        than = (await req.body()).decode()

        async def x():
            yield json.dumps({"toi": ten, "vao": vao, "cookie": req.headers.get("cookie", ""), "xff": req.headers.get("x-forwarded-for"),
                              "than": than, "url": str(req.url.query)})
        r = StreamingResponse(x())
        r.headers.append("set-cookie", "javis_session=lo; Path=/")
        r.headers.append("set-cookie", "doc=1; Domain=f.vn")
        r.headers.append("set-cookie", "javis_lang=vi; Path=/")
        return r
    return app


class CongVao(Nen):
    def setUp(self):
        super().setUp()
        self.ban = {k["slug"]: friday_gia(k["slug"], self.kho.mk_ban(k)) for k in self.kho.ds_khach()}
        ong = {s: httpx.ASGITransport(app=x) for s, x in self.ban.items()}

        async def chon(r):
            return await ong[r.url.host].handle_async_request(r)
        self.app = cong.tao(self.kho, "f.vn", dich=lambda k: "http://" + k["slug"], client=httpx.AsyncClient(transport=httpx.MockTransport(chon)))
        self.kho.dat_mat_khau(self.ma_a, "mat-khau-cua-a")
        self.kho.dat_mat_khau(self.ma_b, "mat-khau-cua-b")
        self.kho.dat_mat_khau(self.kho.tao_quan_tri("chu@x.vn"), "mat-khau-chu-may")

    def trinh_duyet(self):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), headers={"Origin": GOC})

    async def vao(self, ten):
        c = self.trinh_duyet()
        await c.post(GOC + "/dang-nhap", data={"email": f"{ten}@x.vn", "mk": f"mat-khau-cua-{ten}"})
        r = await c.post(GOC + "/mo")
        self.ve = r.headers["location"]
        self.assertTrue(self.ve.startswith(f"https://shop-{ten}.f.vn/_cong/vao?ve="))
        self.assertEqual((await c.get(self.ve)).status_code, 303)
        c.headers.pop("Origin")
        return c

    async def test_dung_nguoi_dung_ban(self):
        a = await self.vao("a")
        r = await a.get("https://shop-a.f.vn/bi-mat?x=1%202")
        self.assertEqual((r.json()["toi"], r.json()["vao"], r.json()["url"]), ("shop-a", True, "x=1%202"))
        self.assertNotIn("__Host-friday", r.json()["cookie"])
        self.assertEqual(r.headers.get_list("set-cookie"), ["javis_lang=vi; Path=/"])
        self.assertEqual((await a.get("https://shop-b.f.vn/bi-mat")).status_code, 401)
        ma = next(x.value for x in a.cookies.jar if x.domain == "shop-a.f.vn" and x.name == "__Host-friday")
        for h in ({"Cookie": "__Host-friday=" + ma}, {"Cookie": "javis_session=shop-b-1"}):
            self.assertEqual((await self.trinh_duyet().get("https://shop-b.f.vn/bi-mat", headers=h)).status_code, 401)
        self.assertEqual((await self.trinh_duyet().get(GOC + "/quan-tri", headers={"Cookie": "__Host-friday=" + ma})).status_code, 303)

    async def test_ve_mot_lan_va_dung_ban(self):
        await self.vao("a")
        x = self.trinh_duyet()
        await x.get(self.ve)
        self.assertEqual(len(x.cookies.jar), 0)
        t = self.kho.dang_nhap("a@x.vn", "mat-khau-cua-a")
        await x.get("https://shop-b.f.vn/_cong/vao?ve=" + self.kho.cap_ma("ve", t["id"], 60))
        self.assertEqual(len(x.cookies.jar), 0)

    async def test_ghi_cheo_trang_bi_chan(self):
        a = await self.vao("a")
        u = "https://shop-a.f.vn/settings"
        self.assertEqual((await a.post(u, content="x", headers={"Origin": "https://shop-b.f.vn"})).status_code, 403)
        self.assertEqual((await a.post(u, content="xin", headers={"Origin": "https://shop-a.f.vn"})).json()["than"], "xin")
        for p in ("/auth/password", "/auth/disable", "/auth/2fa/start", "/auth/tokens", "/update",
                  "/claude/login", "/claude/login-start", "/claude/login-code", "/plan-accounts/login-code", "/oauth/openai/start", "/grok/login-start"):
            self.assertEqual((await a.post("https://shop-a.f.vn" + p)).status_code, 403)

    async def test_webhook_cong_khai_khong_mang_quyen_chu(self):
        r = await self.trinh_duyet().post("https://shop-a.f.vn/messenger/webhook", content="tin")
        self.assertEqual((r.json()["vao"], r.json()["than"]), (False, "tin"))
        a = await self.vao("a")
        r = await a.post("https://shop-a.f.vn/hooks/x", headers={"Origin": "https://la.vn"})
        self.assertFalse(r.json()["vao"])

    async def test_phien_ben_trong_het_thi_tu_vao_lai(self):
        a = await self.vao("a")
        await a.get("https://shop-a.f.vn/bi-mat")
        self.ban["shop-a"].state.so_lan += 1
        self.assertTrue((await a.get("https://shop-a.f.vn/auth/status")).json()["authed"])
        self.ban["shop-a"].state.so_lan += 1
        self.assertEqual((await a.get("https://shop-a.f.vn/bi-mat")).status_code, 200)

    async def test_khoa_va_dang_xuat(self):
        a = await self.vao("a")
        self.assertEqual((await a.post("https://shop-a.f.vn/auth/logout", headers={"Origin": "https://shop-a.f.vn"})).status_code, 200)
        self.assertEqual((await a.get("https://shop-a.f.vn/bi-mat")).status_code, 401)
        self.kho.dat_trang_thai(self.b, "khoa")
        self.assertEqual((await self.trinh_duyet().post("https://shop-b.f.vn/hooks/x")).status_code, 403)

    async def test_quan_tri(self):
        c = self.trinh_duyet()
        tao = {"ten": "<b>C</b>", "email": "c@x.vn", "slug": "shop-c"}
        self.assertEqual((await c.post(GOC + "/quan-tri/tao", data=tao)).status_code, 303)
        self.assertIsNone(self.kho.khach_slug("shop-c"))
        await c.post(GOC + "/dang-nhap", data={"email": "chu@x.vn", "mk": "mat-khau-chu-may"})
        self.assertEqual((await c.post(GOC + "/quan-tri/tao", data=tao, headers={"Origin": "https://shop-a.f.vn"})).status_code, 403)
        r = await c.post(GOC + "/quan-tri/tao", data=tao)
        self.assertNotIn("<b>C</b>", r.text)
        self.assertTrue(self.kho.khach_slug("shop-c"))
        self.assertEqual((await c.post(GOC + "/quan-tri/tao", data=tao)).status_code, 400)
        await c.post(f"{GOC}/quan-tri/{self.a}/khoa")
        self.assertEqual(self.kho.khach(self.a)["trang_thai"], "khoa")

    async def test_do_mat_khau(self):
        c = self.trinh_duyet()
        ma = [(await c.post(GOC + "/dang-nhap", data={"email": "a@x.vn", "mk": "sai"})).status_code for _ in range(9)]
        self.assertEqual(ma, [401] * 8 + [429])

    async def test_ten_mien_la(self):
        c = self.trinh_duyet()
        for h, ma in (("la.vn", 404), ("f.vn.la.vn", 404), ("a.b.f.vn", 404), ("shop-z.f.vn", 404)):
            self.assertEqual((await c.get("https://" + h + "/")).status_code, ma)
        self.assertEqual((await c.get("http://cong/_cong/tls?domain=shop-a.f.vn")).status_code, 200)
        self.assertEqual((await c.get("http://cong/_cong/tls?domain=shop-z.f.vn")).status_code, 404)


if __name__ == "__main__":
    unittest.main()
