import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._tai import BAI_DAT, Dong, FacebookGia, NaoTam, bay_gio, goi, mod, tham

anh = mod("anh")
web = mod("web")
nv_mod = mod("nghiep_vu")


class CtxGia:
    """Giả PluginContext của Friday (cùng tên hàm)."""
    def __init__(self, vault, data_dir):
        self.slug = "friday-noi-dung"
        self.vault_root = str(vault)
        self.dir = Path(__file__).resolve().parent.parent
        self._data = Path(data_dir)
        self.tools, self.http, self.unload = {}, [], []

    @property
    def data_dir(self):
        self._data.mkdir(parents=True, exist_ok=True)
        return self._data

    def register_tool(self, name, description, handler, schema=None, min_mode="readonly", **kw):
        assert name not in self.tools, "trùng tên tool"
        self.tools[name] = {"handler": handler, "min_mode": min_mode, "schema": schema, "description": description}

    def register_http(self, path, handler, methods=("GET",), public=False, no_cookie=False):
        self.http.append({"path": path, "handler": handler, "methods": tuple(methods), "public": public})

    def on_unload(self, fn):
        self.unload.append(fn)


class TestPlugin(unittest.TestCase):
    def setUp(self):
        self.nao = NaoTam()
        self.ctx = CtxGia(self.nao.goc, self.nao.du_lieu)
        goi().register(self.ctx)

    def tearDown(self):
        for f in self.ctx.unload:
            f()
        self.nao.don()

    def test_dang_ky_du_tool_dung_muc_quyen(self):
        self.assertEqual({k: v["min_mode"] for k, v in self.ctx.tools.items()},
                         {"noidung_kiem": "readonly", "hopduyet_them": "safe", "hopduyet_xem": "readonly",
                          "anh_ghep_chu": "safe"})
        for v in self.ctx.tools.values():
            self.assertLessEqual(len(v["description"]), 600)
        self.assertTrue(all(not r["public"] for r in self.ctx.http), "mọi trang phải đòi đăng nhập")
        duong = {r["path"] for r in self.ctx.http}
        self.assertTrue({"", "app.js", "style.css", "api/ds", "api/duyet", "api/loai"} <= duong)
        for r in self.ctx.http:
            if r["path"] in ("api/duyet", "api/sua", "api/loai", "api/tra-ve-sua", "api/bo-hen", "api/duyet-nhieu"):
                self.assertEqual(r["methods"], ("POST",), r["path"])
        # Không có tool nào duyệt, đăng hay loại bài: chỉ anh bấm trên trang.
        self.assertFalse(any(k in self.ctx.tools for k in ("hopduyet_duyet", "hopduyet_loai")))

    def test_manifest_khop_tool(self):
        import yaml
        m = yaml.safe_load((Path(__file__).resolve().parent.parent / "plugin.yaml").read_text(encoding="utf-8"))
        self.assertEqual(sorted(m["tools"]), sorted(self.ctx.tools))
        self.assertIs(m["enabled"], False)
        self.assertEqual(m["slug"], "friday-noi-dung")

    def goi_tool(self, ten, args):
        return self.ctx.tools[ten]["handler"](args, self.ctx)

    def test_tool_kiem_them_xem(self):
        kq = json.loads(self.goi_tool("noidung_kiem", {"noi_dung": BAI_DAT + " làm giàu nhanh", "trang": "TM"}))
        self.assertEqual(kq["so_nang"], 1)
        kq = json.loads(self.goi_tool("noidung_kiem", {"file": "noi-dung/2026-11-27/TM-20261127.md", "trang": "TM"}))
        self.assertEqual(kq["so_nang"], 0)
        self.assertTrue(self.goi_tool("noidung_kiem", {"file": "../x"}).startswith("ERROR"))
        kq = json.loads(self.goi_tool("hopduyet_them", {"file": "noi-dung/2026-11-27/TM-20261127.md", "cham": tham()}))
        self.assertEqual(kq["trang_thai"], "cho_duyet")
        ds = json.loads(self.goi_tool("hopduyet_xem", {"trang_thai": "cho_duyet", "so_ngay": 7}))
        self.assertEqual((ds["so_bai"], ds["ds"][0]["diem"]), (1, 90.0))
        mot = json.loads(self.goi_tool("hopduyet_xem", {"ma": "TM-20261127"}))
        self.assertIn("lich_su", mot)
        self.assertTrue(self.goi_tool("hopduyet_them", {"ma": "../x"}).startswith("ERROR"))

    @unittest.skipUnless(anh.tim_chrome() and anh.tim_font(), "máy không có Chrome hay font Be Vietnam Pro")
    def test_tool_ghep_chu(self):
        nen = self.nao.goc / "noi-dung/2026-11-27/TM-20261127-nen.png"
        that = Path.home() / "FRIDAY OS/brains/Brain Default/noi-dung/2026-11-16/TM-20261116.png"
        if that.is_file():
            shutil.copy(that, nen)
        else:
            self.skipTest("không có ảnh mẫu")
        (self.nao.goc / "logo").mkdir()
        logo = Path.home() / ".claude/skills/slide-viet-anh/assets/logo/logo_white.png"
        if logo.is_file():
            shutil.copy(logo, self.nao.goc / "logo/tm.png")
        kq = json.loads(self.goi_tool("anh_ghep_chu", {"nen": "noi-dung/2026-11-27/TM-20261127-nen.png",
                                                       "tieu_de": "Bán được chưa chắc đã thu được", "trang": "TM",
                                                       "logo": "logo/tm.png" if logo.is_file() else "khong"}))
        self.assertEqual(kq["duong"], "noi-dung/2026-11-27/TM-20261127.png")
        p = self.nao.goc / kq["duong"]
        self.assertEqual(p.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
        w = int.from_bytes(p.read_bytes()[16:20], "big")
        h = int.from_bytes(p.read_bytes()[20:24], "big")
        self.assertEqual((w, h), (1080, 1350))
        loi = self.goi_tool("anh_ghep_chu", {"nen": "noi-dung/2026-11-27/TM-20261127-nen.png",
                                             "tieu_de": "một hai ba bốn năm sáu bảy tám chín", "trang": "TM"})
        self.assertIn("tối đa 8 từ", loi)
        self.assertTrue(self.goi_tool("anh_ghep_chu", {"nen": "khong-co.png", "tieu_de": "a"}).startswith("ERROR"))
        self.assertTrue(self.goi_tool("anh_ghep_chu", {"nen": "noi-dung/2026-11-27/TM-20261127-nen.png", "tieu_de": "a",
                                                       "ra": "../../ngoai.png"}).startswith("ERROR"))


class TestAnh(unittest.TestCase):
    def test_tieu_de(self):
        self.assertEqual(anh.kiem_tieu_de("Bán được chưa chắc đã thu được"), "")
        self.assertIn("tối đa", anh.kiem_tieu_de(" ".join(["từ"] * 9)))
        self.assertIn("gạch", anh.kiem_tieu_de("A — B"))
        self.assertEqual(anh.kiem_tieu_de(""), "thiếu tiêu đề")

    def test_html_thoat_ky_tu(self):
        td = Path(tempfile.mkdtemp())
        try:
            nen = td / "n.png"
            nen.write_bytes(b"x")
            h = anh.dung_html(nen, "<script>x</script>", "a & b", None, "TM", "4:5")
            self.assertNotIn("<script>x", h)
            self.assertIn("&lt;script&gt;", h)
            self.assertIn("a &amp; b", h)
        finally:
            shutil.rmtree(td)


class TestWeb(unittest.TestCase):
    """Dựng lại đúng cách lõi Friday chuyển request tới plugin, gọi qua HTTP thật (TestClient)."""

    def setUp(self):
        from starlette.applications import Starlette
        from starlette.responses import HTMLResponse, JSONResponse, Response
        from starlette.routing import Route
        from starlette.testclient import TestClient
        self.nao = NaoTam()
        self.fb = FacebookGia()
        self.dong = Dong(bay_gio(h=9))
        self.ctx = CtxGia(self.nao.goc, self.nao.du_lieu)
        nv = lambda: nv_mod.NghiepVu(self.nao.goc, self.nao.du_lieu, fb=self.fb, now_fn=self.dong)  # noqa: E731
        self.nv = nv
        web.dang_ky(self.ctx, nv)
        routes = []
        for r in self.ctx.http:
            async def ep(request, h=r["handler"]):
                import asyncio
                kq = await h(request, self.ctx) if asyncio.iscoroutinefunction(h) else h(request, self.ctx)
                if isinstance(kq, Response):
                    return kq
                if isinstance(kq, (dict, list)):
                    return JSONResponse(kq)
                return HTMLResponse(kq)
            routes.append(Route("/ext/friday-noi-dung/" + r["path"], ep, methods=list(r["methods"])))
        self.c = TestClient(Starlette(routes=routes))
        nv().them({"file": "noi-dung/2026-11-27/TM-20261127.md", "cham": tham()})
        nv().them({"ma": "TM-2", "noi_dung": BAI_DAT + " cam kết thu nhập", "cham": tham()})

    def tearDown(self):
        self.nao.don()

    def url(self, p):
        return "/ext/friday-noi-dung/" + p

    def test_trang_va_tep_tinh(self):
        r = self.c.get(self.url(""))
        self.assertEqual(r.status_code, 200)
        self.assertIn("Hộp duyệt Fanpage", r.text)
        self.assertIn("javascript", self.c.get(self.url("app.js")).headers["content-type"])
        self.assertIn("text/css", self.c.get(self.url("style.css")).headers["content-type"])

    def test_tong_quan_ds_anh(self):
        tq = self.c.get(self.url("api/tong-quan")).json()
        self.assertEqual(tq["dem"]["cho_duyet"], 2)
        self.assertFalse(tq["cai_dat"]["tu_duyet"])
        self.assertIn("sai giọng", tq["nhom_ly_do"])
        ds = self.c.get(self.url("api/ds?trang_thai=cho_duyet,can_sua&trang=TM")).json()["ds"]
        self.assertEqual(len(ds), 2)
        r = self.c.get(self.url("api/anh?ma=TM-20261127"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.c.get(self.url("api/anh?ma=TM-2")).status_code, 404)
        self.assertEqual(self.c.get(self.url("api/anh?ma=../x")).status_code, 400)
        self.assertEqual(self.c.get(self.url("api/goi-y-gio?ma=TM-20261127")).json()["gio"], "2026-11-27T20:15:00+07:00")

    def test_duyet_sua_loai_bo_hen_qua_http(self):
        r = self.c.post(self.url("api/duyet"), json={"ma": "TM-20261127", "gio_dang": "2026-11-27T20:15:00+07:00"})
        self.assertEqual(r.json()["bai"]["trang_thai"], "da_hen_gio")
        r = self.c.post(self.url("api/duyet"), json={"ma": "TM-2", "gio_dang": "2026-11-28T20:15:00+07:00"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("lỗi nặng", r.json()["loi"])
        self.assertEqual(self.c.post(self.url("api/loai"), json={"ma": "TM-2", "nhom": "x", "ly_do": "y"}).status_code, 400)
        r = self.c.post(self.url("api/loai"), json={"ma": "TM-2", "nhom": "hứa hẹn quá đà", "ly_do": "hứa thu nhập"})
        self.assertEqual(r.json()["bai"]["trang_thai"], "da_loai")
        r = self.c.post(self.url("api/bo-hen"), json={"ma": "TM-20261127"})
        self.assertEqual(r.json()["bai"]["trang_thai"], "cho_duyet")
        r = self.c.post(self.url("api/sua"), json={"ma": "TM-20261127", "noi_dung": BAI_DAT + " Thêm."})
        self.assertTrue(r.json()["ok"])
        r = self.c.post(self.url("api/tra-ve-sua"), json={"ma": "TM-20261127", "nhom": "sai giọng", "ly_do": "mở bài sáo"})
        self.assertEqual(r.json()["bai"]["trang_thai"], "can_sua")
        self.assertEqual(self.c.post(self.url("api/duyet"), data="khong-json").status_code, 400)

    def test_duyet_nhieu_bo_qua_bai_co_co_do(self):
        r = self.c.post(self.url("api/duyet-nhieu"), json={"ds": ["TM-20261127", "TM-2", "KHONG-CO"]}).json()
        kq = {x["ma"]: x["ok"] for x in r["ket_qua"]}
        self.assertEqual(kq, {"TM-20261127": True, "TM-2": False, "KHONG-CO": False})

    def test_cai_dat(self):
        r = self.c.post(self.url("api/cai-dat"), json={"tu_duyet": True, "nguong": 60}).json()
        self.assertEqual((r["cai_dat"]["tu_duyet"], r["cai_dat"]["nguong"]), (True, 70))
        self.assertTrue(self.c.get(self.url("api/cai-dat")).json()["cai_dat"]["tu_duyet"])

    def test_get_khong_duoc_ghi(self):
        self.assertEqual(self.c.get(self.url("api/duyet")).status_code, 405)


if __name__ == "__main__":
    unittest.main()
