import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._nap import nap

kho_nv = nap("kho_nv")


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc).timestamp()


class TestKhoNV(unittest.TestCase):
    def setUp(self):
        self.duong = Path(tempfile.mkdtemp(prefix="fhm-kho-")) / "nv.sqlite3"
        self.kho = kho_nv.KhoNV(self.duong)

    def tearDown(self):
        self.kho.dong()

    def test_cong_theo_ngay_viet_nam(self):
        self.kho.cong(100, utc(2026, 12, 27, 16, 59))
        self.kho.cong(200, utc(2026, 12, 27, 17, 0))
        self.assertEqual(self.kho.dung_tuan("2026-12-21"), 100)
        self.assertEqual(self.kho.dung_tuan("2026-12-28"), 200)

    def test_bo_qua_so_khong_duong(self):
        self.kho.cong(0, utc(2026, 12, 22))
        self.kho.cong(-5, utc(2026, 12, 22))
        self.assertEqual(self.kho.dung_tuan("2026-12-21"), 0)

    def test_dung_theo_ngay_co_ngay_trong(self):
        luc = utc(2026, 12, 23, 5)
        self.kho.cong(7, luc)
        d = self.kho.dung_theo_ngay(14, luc)
        self.assertEqual(len(d), 14)
        self.assertEqual(d["2026-12-23"], 7)
        self.assertEqual(d["2026-12-10"], 0)
        self.assertNotIn("2026-12-09", d)

    def test_han_muc_luu_va_doc(self):
        self.assertIsNone(self.kho.han_muc())
        self.kho.luu_han_muc({"tran_tuan": 300, "so_du_mua": 5, "tuan": "2026-12-21", "lien_he": "x", "ten": "Lan"})
        h = self.kho.han_muc()
        self.assertEqual((h["tran_tuan"], h["so_du_mua"], h["tuan"], h["lien_he"], h["ten"]),
                         (300, 5, "2026-12-21", "x", "Lan"))
        self.assertIn("nhan_luc", h)

    def test_bao_moi_muc_mot_lan(self):
        self.assertFalse(self.kho.da_bao("2026-12-21", "80"))
        self.kho.danh_dau_bao("2026-12-21", "80")
        self.kho.danh_dau_bao("2026-12-21", "80")
        self.assertTrue(self.kho.da_bao("2026-12-21", "80"))
        self.assertFalse(self.kho.da_bao("2026-12-28", "80"))

    def test_trang_thai_dong_bo(self):
        self.assertEqual(self.kho.trang_thai_dong_bo(), {"luc_ok": None, "loi": "", "luc_thu": None})
        self.kho.ghi_dong_bo(False, "mất mạng", 10.0)
        self.assertEqual(self.kho.trang_thai_dong_bo(), {"luc_ok": None, "loi": "mất mạng", "luc_thu": 10.0})
        self.kho.ghi_dong_bo(True, "", 20.0)
        self.assertEqual(self.kho.trang_thai_dong_bo(), {"luc_ok": 20.0, "loi": "", "luc_thu": 20.0})

    def test_mo_lai_kho_van_con_so(self):
        self.kho.cong(42, utc(2026, 12, 22))
        self.kho.dong()
        self.kho = kho_nv.KhoNV(self.duong)
        self.assertEqual(self.kho.dung_tuan("2026-12-21"), 42)


if __name__ == "__main__":
    unittest.main()
