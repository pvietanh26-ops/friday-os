import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._nap import nap
from tests.ctx_gia import CtxGia, client

kho_chu = nap("kho_chu")
web_chu = nap("web_chu")
NAY = datetime(2026, 12, 23, 5, tzinfo=timezone.utc).timestamp()


class TestWebChu(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp(prefix="fhm-web-"))
        self.kho = kho_chu.KhoChu(d / "chu.sqlite3")
        self.ctx = CtxGia(d)
        self.bao = []
        self.luc = [NAY]
        web_chu.dang_ky(self.ctx, lambda: self.kho, self.bao.append, dong_ho=lambda: self.luc[0])
        self.c = client(self.ctx)
        self.lan = self.c.post("/api/nhan-vien", json={"ten": "Lan"}).json()["id"]
        self.ma = self.c.post("/api/ma-noi", json={"id": self.lan}).json()["ma_noi"]

    def tearDown(self):
        self.kho.dong()

    def dong_bo(self, ma=None, **than):
        body = {"may_id": "may-1", "dia_chi": "lan.vn", "ngay": {"2026-12-23": 1000}, "bi_chan": False}
        body.update(than)
        return self.c.post("/api/nv/dong-bo", json=body,
                           headers={"Authorization": "Bearer " + (self.ma if ma is None else ma)})

    def test_dong_bo_dung_ma_tra_han_muc(self):
        r = self.dong_bo()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"ten": "Lan", "tuan": "2026-12-21", "tran_tuan": 300_000_000, "so_du_mua": 0,
                                    "lien_he": "liên hệ người quản lý để mua thêm hạn mức"})
        ds = self.c.get("/api/ds").json()["nhan_vien"]
        self.assertEqual((ds[0]["dung_tuan"], ds[0]["trang_thai"], ds[0]["dia_chi"]), (1000, "dang_chay", "lan.vn"))

    def test_dong_bo_sai_ma_401(self):
        self.assertEqual(self.dong_bo(ma="sai").status_code, 401)
        self.assertEqual(self.c.post("/api/nv/dong-bo", json={}).status_code, 401)

    def test_thu_hoi_403(self):
        self.c.post("/api/thu-hoi", json={"id": self.lan})
        self.assertEqual(self.dong_bo().status_code, 403)

    def test_may_la_409_va_bao_mot_lan(self):
        self.dong_bo()
        for _ in range(3):
            r = self.dong_bo(may_id="may-2")
            self.assertEqual((r.status_code, r.json()["loi"]), (409, "may_la"))
        self.assertEqual(len([b for b in self.bao if "máy khác" in b]), 1)
        self.c.post("/api/xac-nhan-may", json={"id": self.lan})
        self.assertEqual(self.dong_bo(may_id="may-2").status_code, 200)

    def test_qua_nhieu_lan_sai_429(self):
        for _ in range(10):
            self.assertEqual(self.dong_bo(ma="sai").status_code, 401)
        self.assertEqual(self.dong_bo().status_code, 429)
        self.luc[0] += 601
        self.assertEqual(self.dong_bo().status_code, 200)

    def test_than_qua_lon_bi_tu_choi(self):
        r = self.c.post("/api/nv/dong-bo", content=b"{" + b" " * 17000 + b"}",
                        headers={"Authorization": "Bearer " + self.ma, "Content-Type": "application/json"})
        self.assertEqual(r.status_code, 413)

    def test_du_lieu_sai_bi_tu_choi(self):
        for than in ({"ngay": {"23/12/2026": 1}}, {"ngay": {"2026-10-01": 1}}, {"ngay": {"2026-12-23": -1}},
                     {"ngay": {"2026-12-23": "nhiều"}}, {"ngay": []}, {"may_id": ""}, {"bi_chan": "có"}):
            self.assertEqual(self.dong_bo(**than).status_code, 400, than)

    def test_bao_chu_khi_bi_ngat_mot_lan_moi_tuan(self):
        self.dong_bo(bi_chan=True, ngay={"2026-12-23": 300_000_000})
        self.dong_bo(bi_chan=True, ngay={"2026-12-23": 300_000_000})
        self.assertEqual(self.bao, ["Lan đã hết hạn mức token tuần này."])

    def test_cong_them_va_tran(self):
        r = self.c.post("/api/cong-them", json={"id": self.lan, "so_token": 50_000_000, "ghi_chu": "chuyển khoản"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.dong_bo().json()["so_du_mua"], 50_000_000)
        self.assertEqual(self.c.post("/api/tran", json={"id": self.lan, "tran_tuan": 100_000_000}).status_code, 200)
        self.assertEqual(self.dong_bo().json()["tran_tuan"], 100_000_000)
        r = self.c.post("/api/cong-them", json={"id": self.lan, "so_token": -1, "ghi_chu": ""})
        self.assertEqual(r.status_code, 400)
        self.assertIn("lý do", r.json()["loi"])

    def test_chi_tiet_va_khong_thay(self):
        self.assertEqual(len(self.c.get(f"/api/chi-tiet?id={self.lan}").json()["ngay"]), 28)
        self.assertEqual(self.c.get("/api/chi-tiet?id=999").status_code, 404)

    def test_cai_dat_lien_he(self):
        self.c.post("/api/cai-dat", json={"lien_he": "nhắn Zalo cho anh Việt Anh"})
        self.assertEqual(self.c.get("/api/ds").json()["lien_he"], "nhắn Zalo cho anh Việt Anh")
        self.assertEqual(self.dong_bo().json()["lien_he"], "nhắn Zalo cho anh Việt Anh")

    def test_ma_noi_chi_hien_mot_lan(self):
        ds = self.c.get("/api/ds").json()
        self.assertNotIn(self.ma, json.dumps(ds))

    def test_route_quan_ly_khong_cong_khai(self):
        cong_khai = [r["path"] for r in self.ctx.http if r["public"]]
        self.assertEqual(cong_khai, ["api/nv/dong-bo"])
        self.assertTrue(self.ctx.route("api/nv/dong-bo")["no_cookie"])
        self.assertIn("POST", self.ctx.route("api/nv/dong-bo")["methods"])


if __name__ == "__main__":
    unittest.main()
