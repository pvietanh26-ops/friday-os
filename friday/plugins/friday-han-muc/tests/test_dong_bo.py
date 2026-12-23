import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._nap import nap
from tests.ctx_gia import CtxGia, client

kho_nv = nap("kho_nv")
kho_chu = nap("kho_chu")
web_chu = nap("web_chu")
web_nv = nap("web_nv")
dong_bo = nap("dong_bo")
trang_thai = nap("trang_thai")
cong = nap("cong")

NAY = datetime(2026, 12, 23, 5, tzinfo=timezone.utc).timestamp()
CH = {"vai": "nhan_vien", "may_chu": "https://chu.example.com", "ma_noi": "", "dia_chi": "lan.vn"}


class TestDongBo(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp(prefix="fhm-db-"))
        self.thu_muc = d
        self.chu = kho_chu.KhoChu(d / "chu.sqlite3")
        self.ctx_chu = CtxGia(d / "chu")
        self.bao_chu = []
        web_chu.dang_ky(self.ctx_chu, lambda: self.chu, self.bao_chu.append, dong_ho=lambda: NAY)
        self.c_chu = client(self.ctx_chu)
        self.lan = self.c_chu.post("/api/nhan-vien", json={"ten": "Lan"}).json()["id"]
        self.ch = dict(CH, ma_noi=self.c_chu.post("/api/ma-noi", json={"id": self.lan}).json()["ma_noi"])
        self.kho = kho_nv.KhoNV(d / "nv.sqlite3")
        self.urls = []

    def tearDown(self):
        self.kho.dong()
        self.chu.dong()

    def gui_that(self, url, headers, body):
        self.urls.append(url)
        r = self.c_chu.post(url.split("/ext/friday-han-muc", 1)[1], json=body, headers=headers)
        return r.status_code, r.json()

    def mot_lan(self, gui=None, may_id="may-1", bi_chan=False):
        return dong_bo.dong_bo_mot_lan(self.kho, self.ch, may_id, bi_chan, gui=gui or self.gui_that,
                                       dong_ho=lambda: NAY)

    def test_dong_bo_that_voi_trang_chu(self):
        self.kho.cong(1234, NAY)
        self.assertEqual(self.mot_lan(), {"ok": True, "loi": ""})
        self.assertEqual(self.urls, ["https://chu.example.com/ext/friday-han-muc/api/nv/dong-bo"])
        self.assertEqual(self.kho.han_muc()["tran_tuan"], 300_000_000)
        self.assertEqual(self.c_chu.get("/api/ds").json()["nhan_vien"][0]["dung_tuan"], 1234)
        self.c_chu.post("/api/cong-them", json={"id": self.lan, "so_token": 50_000_000, "ghi_chu": "ck"})
        self.mot_lan()
        self.assertEqual(self.kho.han_muc()["so_du_mua"], 50_000_000)
        self.assertEqual(self.kho.trang_thai_dong_bo()["loi"], "")

    def test_mat_mang_giu_han_muc_cu(self):
        self.mot_lan()
        self.kho.luu_han_muc({**self.kho.han_muc(), "tran_tuan": 10})
        self.kho.cong(10, NAY)

        def hong(url, headers, body):
            raise OSError("không kết nối được")
        kq = self.mot_lan(gui=hong)
        self.assertFalse(kq["ok"])
        self.assertIn("Không kết nối được FRIDAY chủ", kq["loi"])
        self.assertEqual(self.kho.han_muc()["tran_tuan"], 10)
        self.assertIn("Không kết nối được", self.kho.trang_thai_dong_bo()["loi"])
        tt = trang_thai.TrangThaiNV(self.kho, self.ch, lambda s: None, lambda: None, dong_ho=lambda: NAY)
        self.assertIsNotNone(tt.kiem())

    def test_409_ghi_loi_may_la(self):
        self.mot_lan()
        kq = self.mot_lan(may_id="may-khac")
        self.assertFalse(kq["ok"])
        self.assertIn("máy", kq["loi"])

    def test_401_403(self):
        ch = dict(self.ch)
        self.ch["ma_noi"] = "sai"
        self.assertIn("Mã nối không đúng", self.mot_lan()["loi"])
        self.ch = ch
        self.c_chu.post("/api/thu-hoi", json={"id": self.lan})
        self.assertIn("thu hồi", self.mot_lan()["loi"])

    def test_tra_loi_la_bi_bo_qua(self):
        self.mot_lan()
        kq = self.mot_lan(gui=lambda u, h, b: (200, {"tran_tuan": "rất nhiều"}))
        self.assertFalse(kq["ok"])
        self.assertEqual(self.kho.han_muc()["tran_tuan"], 300_000_000)

    def test_cau_hinh_loi_khong_gui(self):
        kq = dong_bo.dong_bo_mot_lan(self.kho, {"vai": "nhan_vien_loi", "loi": "x"}, "may-1", True,
                                     gui=self.gui_that, dong_ho=lambda: NAY)
        self.assertFalse(kq["ok"])
        self.assertEqual(self.urls, [])

    def test_duong_dong_bo_khong_bi_cua_chan(self):
        self.assertFalse(cong.la_goi_ai("POST", "https://chu.example.com/ext/friday-han-muc/api/nv/dong-bo"))

    def test_nen_chay_va_kich(self):
        dem = []
        nen = dong_bo.NenDongBo(lambda: dem.append(1) or {"ok": True, "loi": ""}, self.thu_muc / "nen.lock",
                                nhip=3600, cho_dau=0)
        nen.bat()
        try:
            for _ in range(50):
                if dem:
                    break
                time.sleep(0.02)
            self.assertEqual(len(dem), 1)
            nen.kich()
            for _ in range(50):
                if len(dem) >= 2:
                    break
                time.sleep(0.02)
            self.assertEqual(len(dem), 2)
        finally:
            nen.dung()

    def test_hai_nen_chi_mot_lam_viec(self):
        dem = []
        khoa = self.thu_muc / "chung.lock"
        n1 = dong_bo.NenDongBo(lambda: dem.append(1) or {"ok": True, "loi": ""}, khoa, nhip=3600, cho_dau=0)
        n2 = dong_bo.NenDongBo(lambda: dem.append(2) or {"ok": True, "loi": ""}, khoa, nhip=3600, cho_dau=0)
        n1.bat()
        time.sleep(0.2)
        n2.bat()
        time.sleep(0.3)
        n1.dung()
        n2.dung()
        self.assertEqual(dem, [1])

    def test_kiem_tra_lai_tra_tinh_hinh(self):
        tt = trang_thai.TrangThaiNV(self.kho, self.ch, lambda s: None, lambda: None, dong_ho=lambda: NAY)
        nen = dong_bo.NenDongBo(lambda: self.mot_lan(), self.thu_muc / "nv.lock", nhip=3600, cho_dau=3600)
        ctx = CtxGia(self.thu_muc / "nv")
        web_nv.dang_ky(ctx, tt, nen)
        c = client(ctx)
        th = c.get("/api/tinh-hinh").json()
        self.assertEqual((th["vai"], th["tran"], th["dong_bo"]["luc_ok"]), ("nhan_vien", 300_000_000, None))
        self.c_chu.post("/api/cong-them", json={"id": self.lan, "so_token": 7_000_000, "ghi_chu": ""})
        th = c.post("/api/kiem-tra-lai").json()
        self.assertEqual((th["so_du_mua"], th["dong_bo"]["luc_ok"], th["ten"]), (7_000_000, NAY, "Lan"))
        self.assertEqual([r["public"] for r in ctx.http], [False, False])


if __name__ == "__main__":
    unittest.main()
