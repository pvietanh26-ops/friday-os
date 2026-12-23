import unittest
from datetime import datetime, timezone

from tests._nap import nap

so_hoc = nap("so_hoc")
T = 300_000_000


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc).timestamp()


class TestSoHoc(unittest.TestCase):
    def test_tuan_doi_luc_0h_thu_hai_gio_viet_nam(self):
        self.assertEqual(so_hoc.tuan_cua(utc(2026, 12, 27, 16, 59)), "2026-12-21")
        self.assertEqual(so_hoc.tuan_cua(utc(2026, 12, 27, 17, 0)), "2026-12-28")
        self.assertEqual(so_hoc.ngay_cua(utc(2026, 12, 27, 17, 0)), "2026-12-28")
        self.assertEqual(so_hoc.ngay_cua(utc(2026, 12, 27, 16, 59)), "2026-12-27")

    def test_het_tuan_luc(self):
        self.assertEqual(so_hoc.het_tuan_luc("2026-12-21"), utc(2026, 12, 27, 17, 0))

    def test_cac_ngay_cua_tuan(self):
        ngay = so_hoc.cac_ngay_cua_tuan("2026-12-28")
        self.assertEqual(ngay[0], "2026-12-28")
        self.assertEqual(ngay[-1], "2027-01-03")
        self.assertEqual(len(ngay), 7)

    def test_con_lai_va_het(self):
        self.assertEqual(so_hoc.con_lai(T, 182_000_000, 0), 118_000_000)
        self.assertEqual(so_hoc.con_lai(T, 320_000_000, 50_000_000), 30_000_000)
        self.assertEqual(so_hoc.con_lai(T, 400_000_000, 50_000_000), 0)
        self.assertFalse(so_hoc.het(T, 299_999_999, 0))
        self.assertTrue(so_hoc.het(T, 300_000_000, 0))
        self.assertTrue(so_hoc.het(T, 350_000_000, 50_000_000))
        self.assertFalse(so_hoc.het(T, 349_999_999, 50_000_000))

    def test_muc_bao(self):
        self.assertIsNone(so_hoc.muc_bao(T, 239_999_999, 0))
        self.assertEqual(so_hoc.muc_bao(T, 240_000_000, 0), 80)
        self.assertEqual(so_hoc.muc_bao(T, 285_000_000, 0), 95)
        self.assertEqual(so_hoc.muc_bao(T, 320_000_000, 100_000_000), 80)

    def test_so_du_sang_tuan(self):
        self.assertEqual(so_hoc.so_du_sang_tuan(50_000_000, T, 320_000_000), 30_000_000)
        self.assertEqual(so_hoc.so_du_sang_tuan(0, T, 300_400_000), 0)
        self.assertEqual(so_hoc.so_du_sang_tuan(50_000_000, T, 100_000_000), 50_000_000)

    def test_so_du_dau_tuan_vuot_khi_khong_co_so_du_khong_tru_lan_cong_sau(self):
        cong = [(utc(2026, 12, 22, 3), 50_000_000)]
        cu = [("2026-12-14", T, 300_400_000)]
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", cu, cong), 50_000_000)

    def test_so_du_dau_tuan_tru_dan_qua_cac_tuan(self):
        cong = [(utc(2026, 12, 15, 3), 50_000_000)]
        cu = [("2026-12-14", T, 320_000_000)]
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", cu, cong), 30_000_000)

    def test_so_du_dau_tuan_lan_cong_sau_tuan_cu_khong_bi_tru_vuot_cu(self):
        # cộng trong tuần 21/12 (sau khi tuần 14/12 đã vượt 20 triệu không có số dư)
        cong = [(utc(2026, 12, 21, 3), 50_000_000)]
        cu = [("2026-12-14", T, 320_000_000)]
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", cu, cong), 50_000_000)

    def test_dong_tru_khong_lam_am(self):
        luc = utc(2026, 12, 22, 3)
        self.assertEqual(so_hoc.so_du_dau_tuan("2026-12-21", [], [(luc, 10), (luc + 1, -50)]), 0)

    def test_tuan_cua_ngay(self):
        self.assertEqual(so_hoc.tuan_cua_ngay("2026-12-27"), "2026-12-21")
        self.assertEqual(so_hoc.tuan_cua_ngay("2026-12-28"), "2026-12-28")

    def test_hang_so(self):
        self.assertEqual((so_hoc.NHIP_DONG_BO_GIAY, so_hoc.MAT_LIEN_LAC_GIAY, so_hoc.NGAY_GUI), (300, 7200, 14))
        self.assertEqual(so_hoc.LIEN_HE_MAC_DINH, "liên hệ người quản lý để mua thêm hạn mức")

    def test_trieu(self):
        self.assertEqual(so_hoc.trieu(182_000_000), "182")
        self.assertEqual(so_hoc.trieu(182_400_000), "182")
        self.assertEqual(so_hoc.trieu(1_500_000), "1,5")
        self.assertEqual(so_hoc.trieu(300_000), "0,3")
        self.assertEqual(so_hoc.trieu(0), "0")


if __name__ == "__main__":
    unittest.main()
