import unittest

from tests._tai import VIN1, mod

tr = mod("trich")


class TestDocTinSales(unittest.TestCase):
    def test_mot_tin_du_bon_o(self):
        d = tr.doc_tin_sales(f"Anh Hùng 0912345678\nVIN {VIN1}\nMazda 3 2016")
        self.assertEqual(d, {"ten": "Anh Hùng", "sdt": "0912345678", "vin": VIN1, "dong_xe": "Mazda 3", "nam_xe": 2016})

    def test_co_nhan(self):
        d = tr.doc_tin_sales(f"Tên: Trần Văn Bình\nSĐT: 0987.654.321\nVIN: {VIN1}\nĐời: 2015")
        self.assertEqual(d["ten"], "Trần Văn Bình")
        self.assertEqual(d["sdt"], "0987654321")
        self.assertEqual(d["nam_xe"], 2015)

    def test_ten_nam_khong_bi_coi_la_nhan(self):
        d = tr.doc_tin_sales(f"Nam 0912345678 cx5 đời 17 vin {VIN1}")
        self.assertEqual(d["ten"], "Nam")
        self.assertEqual(d["dong_xe"], "CX-5")
        self.assertEqual(d["nam_xe"], 2017)

    def test_vin_go_cach(self):
        d = tr.doc_tin_sales("khách Lan 0901234567 vin JM7 BN327 101234567 năm 2018")
        self.assertEqual(d["vin"], VIN1)
        self.assertEqual(d["ten"], "Lan")
        self.assertEqual(d["nam_xe"], 2018)

    def test_ten_va_so_dien_thoai_khong_thanh_vin(self):
        self.assertNotIn("vin", tr.doc_tin_sales("khách Lan 0901234567 mazda 3"))
        self.assertNotIn("vin", tr.doc_tin_sales("anh Hung ABCDEF 0901234567 2016"))

    def test_vin_go_cach_co_nhan_cum_khong_so(self):
        self.assertEqual(tr.tim_vin("số khung: JMZ BL14F 201234567"), "JMZBL14F201234567")

    def test_bo_cau_xin_ma(self):
        d = tr.doc_tin_sales("cho em xin mã khách Hoa 0901234567 ạ")
        self.assertEqual(d.get("ten"), "Hoa")
        self.assertEqual(d["sdt"], "0901234567")

    def test_so_84(self):
        self.assertEqual(tr.doc_tin_sales("+84 912 345 678")["sdt"], "0912345678")

    def test_tin_chi_co_chu_khong_phai_ten(self):
        self.assertEqual(tr.doc_tin_sales("alo em ơi"), {})

    def test_hai_nam_khong_doan(self):
        self.assertNotIn("nam_xe", tr.doc_tin_sales(f"{VIN1} 2015 hay 2016"))

    def test_hai_dong_xe_khong_doan(self):
        self.assertNotIn("dong_xe", tr.doc_tin_sales(f"{VIN1} cx5 hay mazda 3"))

    def test_vin_sai_khong_lay(self):
        self.assertNotIn("vin", tr.doc_tin_sales("12345678901234567 0912345678"))
        self.assertFalse(tr.hop_le_vin("JM7BN3271O1234567"))   # có chữ O

    def test_ten_tu_tin(self):
        self.assertEqual(tr.ten_tu_tin("Anh Tuấn ạ"), "Anh Tuấn")
        self.assertEqual(tr.ten_tu_tin("Tên khách: Chị Mai"), "Chị Mai")
        self.assertEqual(tr.ten_tu_tin("1234"), "")

    def test_chuan_sdt(self):
        self.assertEqual(tr.chuan_sdt("84912345678"), "0912345678")
        self.assertEqual(tr.chuan_sdt("0212345678"), "")


if __name__ == "__main__":
    unittest.main()
