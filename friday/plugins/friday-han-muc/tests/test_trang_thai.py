import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._nap import nap

kho_nv = nap("kho_nv")
trang_thai = nap("trang_thai")
T = 300_000_000
CH = {"vai": "nhan_vien", "may_chu": "https://chu.example.com", "ma_noi": "m", "dia_chi": "lan.vn"}


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc).timestamp()


NAY = utc(2026, 12, 23, 5)


class TestTrangThai(unittest.TestCase):
    def setUp(self):
        self.kho = kho_nv.KhoNV(Path(tempfile.mkdtemp(prefix="fhm-tt-")) / "nv.sqlite3")
        self.bao, self.kich = [], []
        self.luc = [NAY]
        self.tt = self.moi(CH)

    def moi(self, ch):
        return trang_thai.TrangThaiNV(self.kho, ch, self.bao.append, lambda: self.kich.append(1),
                                      dong_ho=lambda: self.luc[0])

    def tearDown(self):
        self.kho.dong()

    def test_chua_nhan_han_muc_dung_mac_dinh(self):
        th = self.tt.tinh_hinh()
        self.assertEqual((th["vai"], th["tuan"], th["dung"], th["tran"], th["so_du_mua"], th["con_lai"],
                          th["bi_chan"], th["lien_he"]),
                         ("nhan_vien", "2026-12-21", 0, T, 0, T, False, "liên hệ người quản lý để mua thêm hạn mức"))
        self.assertEqual(th["lam_moi_luc"], utc(2026, 12, 27, 17))
        self.assertIsNone(self.tt.kiem())

    def test_het_thi_kiem_tra_loi_chan_co_lien_he(self):
        self.kho.luu_han_muc({"tran_tuan": 100, "so_du_mua": 0, "tuan": "2026-12-21",
                              "lien_he": "nhắn Zalo cho anh Việt Anh", "ten": "Lan"})
        self.kho.cong(100, NAY)
        self.tt.sau_khi_dem()
        loi = self.tt.kiem()
        self.assertTrue(loi.startswith("Đã hết hạn mức token tuần này."))
        self.assertIn("Muốn dùng tiếp: nhắn Zalo cho anh Việt Anh.", loi)
        self.assertTrue(self.tt.tinh_hinh()["bi_chan"])

    def test_cau_hinh_loi_thi_chan(self):
        tt = self.moi({"vai": "nhan_vien_loi", "loi": "thiếu ma_noi"})
        self.assertTrue(tt.kiem().startswith("Cấu hình hạn mức trên máy này bị lỗi."))
        th = tt.tinh_hinh()
        self.assertTrue(th["bi_chan"])
        self.assertEqual(th["loi_cau_hinh"], "thiếu ma_noi")

    def test_bao_80_95_mot_lan(self):
        self.kho.luu_han_muc({"tran_tuan": 100, "so_du_mua": 0, "tuan": "2026-12-21", "lien_he": "", "ten": "Lan"})
        for so in (79, 1, 1, 14, 1):
            self.kho.cong(so, NAY)
            self.tt.sau_khi_dem()
        self.assertEqual(len(self.bao), 2)
        self.assertTrue(self.bao[0].startswith("Đã dùng 80% hạn mức token tuần này"))
        self.assertTrue(self.bao[1].startswith("Đã dùng 95% hạn mức token tuần này"))
        self.assertEqual(self.kich, [])

    def test_vua_het_thi_kich_dong_bo_va_bao_mot_lan(self):
        self.kho.luu_han_muc({"tran_tuan": 100, "so_du_mua": 0, "tuan": "2026-12-21", "lien_he": "", "ten": "Lan"})
        self.kho.cong(100, NAY)
        self.tt.sau_khi_dem()
        self.kho.cong(5, NAY)
        self.tt.sau_khi_dem()
        het = [b for b in self.bao if b.startswith("Đã hết hạn mức token tuần này.")]
        self.assertEqual(len(het), 1)
        self.assertEqual(self.kich, [1])

    def test_sang_tuan_moi_khi_mat_mang(self):
        self.kho.luu_han_muc({"tran_tuan": T, "so_du_mua": 50_000_000, "tuan": "2026-12-21", "lien_he": "",
                              "ten": "Lan"})
        self.kho.cong(320_000_000, NAY)
        self.luc[0] = utc(2026, 12, 28, 5)
        th = self.tt.tinh_hinh()
        self.assertEqual((th["tuan"], th["dung"], th["so_du_mua"], th["bi_chan"]),
                         ("2026-12-28", 0, 30_000_000, False))
        self.assertIsNone(self.tt.kiem())

    def test_mat_mang_nhieu_tuan_cuon_tung_tuan(self):
        self.kho.luu_han_muc({"tran_tuan": T, "so_du_mua": 50_000_000, "tuan": "2026-12-14", "lien_he": "",
                              "ten": "Lan"})
        self.kho.cong(310_000_000, utc(2026, 12, 16))
        self.kho.cong(320_000_000, utc(2026, 12, 23))
        self.luc[0] = utc(2026, 12, 28, 5)
        self.assertEqual(self.tt.tinh_hinh()["so_du_mua"], 20_000_000)

    def test_kiem_nhanh_khong_doc_kho_moi_lan(self):
        self.tt.kiem()
        self.kho.luu_han_muc({"tran_tuan": 0, "so_du_mua": 0, "tuan": "2026-12-21", "lien_he": "", "ten": "Lan"})
        self.assertIsNone(self.tt.kiem())            # còn trong 5 giây: dùng số đã nhớ
        self.luc[0] += 6
        self.assertIsNotNone(self.tt.kiem())


if __name__ == "__main__":
    unittest.main()
