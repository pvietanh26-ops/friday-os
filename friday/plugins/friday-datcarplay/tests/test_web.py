import inspect
import unittest

try:
    from starlette.applications import Starlette
    from starlette.routing import Route
    from starlette.testclient import TestClient
except ImportError:       # chạy bằng python3 hệ thống (không có thư viện của FRIDAY): bỏ qua phần web
    Starlette = None

from tests._tai import VIN1, MoiTruong, mod

web = mod("web")
TOKEN = "1234567890:abcDEFghiJKLmno"
GOC = "/ext/friday-datcarplay/"


class CongGia:
    """Hộp thư FRIDAY giả: một nhóm Zalo id 12067."""

    def nhom(self, conv):
        return {"id": 12067, "ten": "", "chat": "1268878513054889335", "tai_khoan": "Đạt Carplay"} if conv == 12067 else None

    def ds_nhom(self):
        return [{"id": 12067, "ten": "", "tai_khoan": "Đạt Carplay", "tin_cuoi_luc": 1, "nguoi_gan_day": ["Hùng"]}]

    def nguoi_gui(self, conv):
        return [{"id": "999", "ten": "Bot DatCarplay", "so_tin": 2}]


class CtxGia:
    def __init__(self):
        self.routes = []

    def register_http(self, path, handler, methods=("GET",), public=False, no_cookie=False):
        self.routes.append((path, handler, tuple(methods), public, no_cookie))


@unittest.skipIf(Starlette is None, "thiếu starlette (chạy bằng .venv của FRIDAY)")
class TestWeb(unittest.TestCase):
    def setUp(self):
        self.m = MoiTruong()
        self.ctx = CtxGia()
        web.dang_ky(self.ctx, lambda: self.m.nv, CongGia())
        rs = []
        for path, h, methods, _p, _n in self.ctx.routes:
            async def ep(request, h=h):
                r = h(request, self.ctx)
                return await r if inspect.isawaitable(r) else r
            rs.append(Route(GOC + path, ep, methods=list(methods)))
        self.c = TestClient(Starlette(routes=rs))
        self.khoa = web.dam_bao_khoa(self.m.nv)

    def tearDown(self):
        self.m.don()

    def h(self, loai="khoa_sua"):
        return {"Authorization": "Bearer " + self.khoa[loai]}

    def test_cong_khai_dung_cho(self):
        for path, _h, _m, public, no_cookie in self.ctx.routes:
            trang_crm = path.startswith("api/") or path in ("", "app.js", "style.css")
            self.assertEqual(public, trang_crm, path)
            self.assertEqual(no_cookie, trang_crm, path)

    def test_khoa_moi_dai_va_khac_nhau(self):
        self.assertGreaterEqual(len(self.khoa["khoa_sua"]), 30)
        self.assertNotEqual(self.khoa["khoa_sua"], self.khoa["khoa_xem"])
        self.assertEqual(web.dam_bao_khoa(self.m.nv), self.khoa)     # tạo một lần, không đổi

    def test_thieu_hay_sai_khoa_401(self):
        for path, _h, methods, _p, _n in self.ctx.routes:
            if not path.startswith("api/"):
                continue
            for mt in methods:
                for hd in ({}, {"Authorization": "Bearer " + "x" * 32}, {"Authorization": self.khoa["khoa_sua"]}):
                    r = self.c.request(mt, GOC + path, headers=hd, json={} if mt == "POST" else None)
                    self.assertEqual(r.status_code, 401, (path, mt, hd))

    def test_link_sua_va_link_xem(self):
        d = self.c.get(GOC + "api/toi", headers=self.h()).json()
        self.assertEqual(d["quyen"], "sua")
        self.assertEqual(d["khoa_xem"], self.khoa["khoa_xem"])
        self.assertEqual(d["cai_dat"]["link_bot"], "https://zalo.me/506073808841996239")
        d = self.c.get(GOC + "api/toi", headers=self.h("khoa_xem")).json()
        self.assertEqual((d["quyen"], d["khoa_xem"]), ("xem", ""))
        self.assertNotIn(self.khoa["khoa_sua"], str(d))

    def test_link_xem_khong_sua_duoc(self):
        ca = self.m.nv.them_ca({"ten": "A", "vin": VIN1})
        for path, body in (("api/them-ca", {"ten": "B"}), ("api/luu-ca", {"id": ca["id"], "ten": "C"}),
                           ("api/cap-ma", {"id": ca["id"]}), ("api/an", {"id": ca["id"], "an": True}),
                           ("api/sales-sua", {"user_id": "u1", "viec": "duyet"}), ("api/cai-dat", {"gia_ban": 1})):
            r = self.c.post(GOC + path, headers=self.h("khoa_xem"), json=body)
            self.assertEqual(r.status_code, 403, path)
        self.assertEqual(self.m.kho.ca(ca["id"])["ten"], "A")
        self.assertIsNone(self.m.kho.cai_dat()["gia_ban"])
        # xem thì được
        for path in ("api/ca", "api/doanh-thu", "api/sales", "api/cai-dat"):
            self.assertEqual(self.c.get(GOC + path, headers=self.h("khoa_xem")).status_code, 200, path)

    def test_luong_crm_bang_link_sua(self):
        r = self.c.post(GOC + "api/them-ca", headers=self.h(), json={"ten": "Anh Hùng", "vin": VIN1, "cap_ma": True})
        self.assertEqual(r.status_code, 200, r.text)
        cid = r.json()["id"]
        self.assertEqual(r.json()["ma"], "MA-234567")
        r = self.c.post(GOC + "api/luu-ca", headers=self.h(), json={"id": cid, "ket_qua": "da_cai", "da_thu": True,
                                                                     "so_tien": "1500000"})
        self.assertEqual(r.json()["ngay_cai"], "2026-12-10")
        d = self.c.get(GOC + "api/ca?loc=da_thu", headers=self.h()).json()
        self.assertEqual([k["id"] for k in d["ds"]], [cid])
        d = self.c.get(GOC + "api/doanh-thu?ky=hom_nay", headers=self.h()).json()
        self.assertEqual(d["doanh_thu"], 1500000)
        r = self.c.post(GOC + "api/luu-ca", headers=self.h(), json={"id": cid, "sdt": "123"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("điện thoại", r.json()["loi"])
        self.assertEqual(self.c.post(GOC + "api/luu-ca", headers=self.h(), json={"id": 999}).status_code, 404)

    def test_cai_dat_crm(self):
        r = self.c.post(GOC + "api/cai-dat", headers=self.h(), json={"mau_tra_ma": "xin chào"})
        self.assertEqual(r.status_code, 400)
        r = self.c.post(GOC + "api/cai-dat", headers=self.h(), json={"gia_ban": "1.200.000", "zalo_bot_token": "x" * 20,
                                                                      "khoa_sua": "y" * 30})
        self.assertEqual(r.json()["cai_dat"]["gia_ban"], 1200000)
        cd = self.m.kho.cai_dat()
        self.assertEqual(cd["zalo_bot_token"], "")            # link sửa không đổi được token hay khoá
        self.assertEqual(cd["khoa_sua"], self.khoa["khoa_sua"])

    def test_csp_va_khong_luu_dem(self):
        for path, hd in (("", {}), ("app.js", {}), ("api/toi", self.h())):
            r = self.c.get(GOC + path, headers=hd)
            self.assertIn("script-src 'self'", r.headers["content-security-policy"], path)
            self.assertEqual(r.headers["cache-control"], "no-store", path)
            self.assertEqual(r.headers["referrer-policy"], "no-referrer", path)

    def test_token_khong_bao_gio_ra_trinh_duyet(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        r = self.c.get(GOC + "qt/tong-quan")
        self.assertNotIn(TOKEN, r.text)
        self.assertNotIn(TOKEN[:-4], r.text)
        self.assertEqual(r.json()["token_duoi"], TOKEN[-4:])
        self.assertNotIn(TOKEN, self.c.get(GOC + "api/toi", headers=self.h()).text)

    def test_qt_cai_dat_token(self):
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"zalo_bot_token": "có dấu cách"}).status_code, 400)
        self.c.post(GOC + "qt/cai-dat", json={"zalo_bot_token": TOKEN})
        self.c.post(GOC + "qt/cai-dat", json={"zalo_bot_token": "", "link_bot": "https://zalo.me/123"})
        self.assertEqual(self.m.kho.cai_dat()["zalo_bot_token"], TOKEN)          # ô trống: giữ token cũ
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"link_bot": "http://la.com"}).status_code, 400)
        self.c.post(GOC + "qt/cai-dat", json={"zalo_bot_token": "", "xoa_token": True})
        self.assertEqual(self.m.kho.cai_dat()["zalo_bot_token"], "")

    def test_doi_link_thi_link_cu_het_tac_dung(self):
        cu = self.h()
        r = self.c.post(GOC + "qt/doi-link", json={"loai": "khoa_sua"})
        moi = r.json()["khoa"]["khoa_sua"]
        self.assertNotEqual(moi, self.khoa["khoa_sua"])
        self.assertEqual(self.c.get(GOC + "api/toi", headers=cu).status_code, 401)
        self.assertEqual(self.c.get(GOC + "api/toi", headers={"Authorization": "Bearer " + moi}).status_code, 200)

    def test_qt_chon_nhom(self):
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"nhom_conv": 5}).status_code, 400)
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"bot_ma_id": "a b"}).status_code, 400)
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"nhom_conv": 12067, "bot_ma_id": "999"}).status_code, 200)
        self.assertEqual((self.m.nv.cd()["nhom_conv"], self.m.nv.cd()["bot_ma_id"]), (12067, "999"))
        d = self.c.get(GOC + "qt/nhom").json()
        self.assertEqual((d["dang_doc"], d["ds"][0]["id"], d["nguoi_gui"][0]["id"]), (12067, 12067, "999"))
        bot = self.c.get(GOC + "api/toi", headers=self.h("khoa_xem")).json()["bot"]
        self.assertEqual(bot["nhom_conv"], 12067)
        self.assertNotIn("bot_ma_id", bot)
        self.assertEqual(self.c.post(GOC + "qt/cai-dat", json={"nhom_conv": 0}).status_code, 200)

    def test_qt_thu_ma(self):
        self.assertEqual(self.c.post(GOC + "qt/thu-ma", json={"vin": VIN1, "nam_xe": 2016}).json()["ma"], "MA-234567-2016")
        self.assertEqual(self.c.post(GOC + "qt/thu-ma", json={"vin": "abc"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
