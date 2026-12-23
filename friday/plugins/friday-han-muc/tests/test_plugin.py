import asyncio
import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from tests._nap import TEN, nap
from tests.ctx_gia import CtxGia, client

import quota_scheduler  # noqa: E402

CH_DUNG = {"vai": "nhan_vien", "may_chu": "http://127.0.0.1:9", "ma_noi": "ma-thu", "dia_chi": "lan.vn"}


class TestPlugin(unittest.TestCase):
    def setUp(self):
        self.thu_muc = Path(tempfile.mkdtemp(prefix="fhm-pl-"))
        self.env_cu = os.environ.get("FRIDAY_HAN_MUC_CAU_HINH")
        self.ctxs = []
        quota_scheduler.reset()

    def tearDown(self):
        for ctx in self.ctxs:
            for fn in ctx.unload:
                fn()
        nap("cong").go_cong()
        nap("dem").go_dem()
        if self.env_cu is None:
            os.environ.pop("FRIDAY_HAN_MUC_CAU_HINH", None)
        else:
            os.environ["FRIDAY_HAN_MUC_CAU_HINH"] = self.env_cu

    def cau_hinh(self, noi_dung):
        p = self.thu_muc / "cau-hinh.json"
        if noi_dung is None:
            os.environ["FRIDAY_HAN_MUC_CAU_HINH"] = str(self.thu_muc / "khong-co.json")
            return
        p.write_text(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung), encoding="utf-8")
        os.environ["FRIDAY_HAN_MUC_CAU_HINH"] = str(p)

    def nap_plugin(self):
        plugin = importlib.import_module(TEN + ".plugin")
        plugin = importlib.reload(plugin)
        ctx = CtxGia(self.thu_muc)
        plugin.register(ctx)
        self.ctxs.append(ctx)
        return ctx

    def kiem_hien_tai(self):
        return sys.modules["_friday_han_muc_chung"].kiem if "_friday_han_muc_chung" in sys.modules else None

    def test_vai_chu_khong_cai_cong(self):
        self.cau_hinh(None)
        ctx = self.nap_plugin()
        self.assertIsNone(self.kiem_hien_tai())
        self.assertIsNotNone(ctx.route("api/nv/dong-bo"))
        self.assertEqual(client(ctx).get("/api/tinh-hinh").json(), {"vai": "chu"})

    def test_vai_nhan_vien_cai_cong_va_dem(self):
        self.cau_hinh(CH_DUNG)
        ctx = self.nap_plugin()
        self.assertIsNotNone(self.kiem_hien_tai())
        self.assertIsNone(ctx.route("api/nv/dong-bo"))
        quota_scheduler.observe("p", "m", 5)
        th = client(ctx).get("/api/tinh-hinh").json()
        self.assertEqual((th["vai"], th["dung"], th["bi_chan"]), ("nhan_vien", 5, False))

    def test_nap_lai_khong_dem_hai_lan(self):
        self.cau_hinh(CH_DUNG)
        self.nap_plugin()
        ctx = self.nap_plugin()
        quota_scheduler.observe("p", "m", 5)
        self.assertEqual(client(ctx).get("/api/tinh-hinh").json()["dung"], 5)

    def test_cau_hinh_hong_van_chan(self):
        self.cau_hinh("{hỏng")
        ctx = self.nap_plugin()
        self.assertTrue(self.kiem_hien_tai()().startswith("Cấu hình hạn mức trên máy này bị lỗi."))
        self.assertTrue(client(ctx).get("/api/tinh-hinh").json()["bi_chan"])

    def test_trang_index_co_hai_che_do(self):
        self.cau_hinh(None)
        ctx = self.nap_plugin()
        r = client(ctx).get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("default-src 'none'", r.headers["content-security-policy"])
        js = client(ctx).get("/app.js").text
        self.assertIn("Hạn mức nhân viên", js)
        self.assertIn("Tuần này", js)
        self.assertEqual(client(ctx).get("/logo.svg").status_code, 200)

    def test_trang_dat_kieu_qua_cssom_vi_csp(self):
        # CSP style-src 'self' chặn thuộc tính style viết thẳng (setAttribute): thanh tiến độ mất độ rộng, luôn đầy.
        self.cau_hinh(None)
        ctx = self.nap_plugin()
        r = client(ctx).get("/")
        self.assertNotIn("'unsafe-inline'", r.headers["content-security-policy"])
        js = client(ctx).get("/app.js").text
        self.assertIn('k === "style"', js)
        self.assertIn("e.style.cssText = v", js)
        self.assertNotIn('"·"', js, "dấu chấm giữa đứng riêng thì dính chữ: flex gộp các đoạn chữ liền nhau")


if __name__ == "__main__":
    unittest.main()
