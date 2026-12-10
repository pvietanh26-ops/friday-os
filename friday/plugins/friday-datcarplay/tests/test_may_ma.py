import shutil
import tempfile
import unittest
from pathlib import Path

from tests._tai import CHUONG_TRINH_GIA, VIN1, VIN_LOI, mod

mm = mod("may_ma")


class TestMayMa(unittest.TestCase):
    def setUp(self):
        self.td = Path(tempfile.mkdtemp(prefix="fdcp-ma-"))
        self.may = mm.MayTinhMa(self.td, gioi_han_giay=5)

    def tearDown(self):
        shutil.rmtree(self.td, ignore_errors=True)

    def viet(self, s):
        (self.td / "tinh_ma.py").write_text(s, encoding="utf-8")

    def test_chua_cai(self):
        self.assertFalse(self.may.co())
        with self.assertRaises(mm.LoiMa) as c:
            self.may.tinh(VIN1)
        self.assertTrue(c.exception.chua_cai)

    def test_tinh_duoc_du_chuong_trinh_tu_in(self):
        self.viet(CHUONG_TRINH_GIA)
        self.assertEqual(self.may.tinh(VIN1, "Mazda 3", 2016), "MA-234567-2016")
        self.assertEqual(self.may.tinh(VIN1), "MA-234567")

    def test_loi_cua_chuong_trinh_bao_dung_cau(self):
        self.viet(CHUONG_TRINH_GIA)
        with self.assertRaises(mm.LoiMa) as c:
            self.may.tinh(VIN_LOI)
        self.assertIn("VIN không có trong bảng", str(c.exception))
        self.assertFalse(c.exception.chua_cai)

    def test_thieu_ham(self):
        self.viet("X = 1\n")
        with self.assertRaises(mm.LoiMa) as c:
            self.may.tinh(VIN1)
        self.assertIn("tinh_ma", str(c.exception))

    def test_tra_rong(self):
        self.viet("def tinh_ma(vin, dong_xe='', nam_xe=None):\n    return None\n")
        with self.assertRaises(mm.LoiMa):
            self.may.tinh(VIN1)

    def test_qua_gio(self):
        self.viet("import time\ndef tinh_ma(vin, dong_xe='', nam_xe=None):\n    time.sleep(5)\n    return 'x'\n")
        may = mm.MayTinhMa(self.td, gioi_han_giay=1)
        with self.assertRaises(mm.LoiMa) as c:
            may.tinh(VIN1)
        self.assertIn("quá", str(c.exception))

    def test_ma_qua_dai(self):
        self.viet("def tinh_ma(vin, dong_xe='', nam_xe=None):\n    return 'x' * 600\n")
        with self.assertRaises(mm.LoiMa):
            self.may.tinh(VIN1)

    def test_thoat_giua_chung(self):
        self.viet("import sys\ndef tinh_ma(vin, dong_xe='', nam_xe=None):\n    sys.exit(3)\n")
        with self.assertRaises(mm.LoiMa):
            self.may.tinh(VIN1)


if __name__ == "__main__":
    unittest.main()
