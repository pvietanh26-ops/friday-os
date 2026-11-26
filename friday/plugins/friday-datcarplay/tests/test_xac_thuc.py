import unittest

from tests._tai import MoiTruong, mod

xt_mod = mod("xac_thuc")
kho_mod = mod("kho")


class TestXacThuc(unittest.TestCase):
    def setUp(self):
        self.mt = MoiTruong()
        self.xt = self.mt.xt
        self.xt.dat_mat_khau("datcarplay", "mat-khau-dai-1")

    def tearDown(self):
        self.mt.don()

    def test_dang_nhap_dung_va_phien_luu_ban_bam(self):
        kq = self.xt.dang_nhap("DatCarPlay", "mat-khau-dai-1", "1.1.1.1")
        self.assertEqual(kq["ten"], "datcarplay")
        self.assertEqual(self.xt.kiem_phien(kq["token"]), "datcarplay")
        luu = self.mt.kho._q("SELECT bam_token FROM phien")
        self.assertEqual(len(luu), 1)
        self.assertNotEqual(luu[0]["bam_token"], kq["token"], "kho không được giữ mã phiên thô")
        bam = self.mt.kho._q("SELECT bam FROM nguoi_dung")[0]["bam"]
        self.assertTrue(bam.startswith("scrypt$") and "mat-khau" not in bam)

    def test_sai_5_lan_bi_khoa_15_phut(self):
        for _ in range(4):
            with self.assertRaises(xt_mod.LoiDangNhap) as c:
                self.xt.dang_nhap("datcarplay", "sai", "2.2.2.2")
            self.assertEqual(c.exception.cho_giay, 0)
        with self.assertRaises(xt_mod.LoiDangNhap) as c:
            self.xt.dang_nhap("datcarplay", "sai", "2.2.2.2")
        self.assertTrue(c.exception.khoa_vua_bat)
        # Đúng mật khẩu cũng bị chặn khi đang khoá, kể cả từ IP khác (khoá theo tên).
        with self.assertRaises(xt_mod.LoiDangNhap) as c:
            self.xt.dang_nhap("datcarplay", "mat-khau-dai-1", "3.3.3.3")
        self.assertGreater(c.exception.cho_giay, 0)
        self.mt.dong.t += 15 * 60 + 1
        self.assertTrue(self.xt.dang_nhap("datcarplay", "mat-khau-dai-1", "3.3.3.3")["token"])

    def test_khoa_theo_ip_khi_do_nhieu_ten(self):
        for i in range(5):
            with self.assertRaises(xt_mod.LoiDangNhap):
                self.xt.dang_nhap(f"ten{i}", "x", "4.4.4.4")
        with self.assertRaises(xt_mod.LoiDangNhap) as c:
            self.xt.dang_nhap("datcarplay", "mat-khau-dai-1", "4.4.4.4")
        self.assertGreater(c.exception.cho_giay, 0)

    def test_ten_khong_ton_tai_cung_cau_loi(self):
        with self.assertRaises(xt_mod.LoiDangNhap) as a:
            self.xt.dang_nhap("khongco", "mat-khau-dai-1", "5.5.5.5")
        with self.assertRaises(xt_mod.LoiDangNhap) as b:
            self.xt.dang_nhap("datcarplay", "sai-mat-khau", "6.6.6.6")
        self.assertEqual(str(a.exception), str(b.exception))

    def test_het_han_va_gia_han(self):
        tok = self.xt.dang_nhap("datcarplay", "mat-khau-dai-1")["token"]
        self.mt.dong.t += 20 * 86400
        self.assertEqual(self.xt.kiem_phien(tok), "datcarplay")       # dùng lại thì gia hạn
        self.mt.dong.t += 25 * 86400
        self.assertEqual(self.xt.kiem_phien(tok), "datcarplay")
        self.mt.dong.t += 31 * 86400
        self.assertIsNone(self.xt.kiem_phien(tok))

    def test_doi_mat_khau_va_thu_hoi_xoa_phien(self):
        tok = self.xt.dang_nhap("datcarplay", "mat-khau-dai-1")["token"]
        self.xt.thu_hoi("datcarplay")
        self.assertIsNone(self.xt.kiem_phien(tok))
        tok = self.xt.dang_nhap("datcarplay", "mat-khau-dai-1")["token"]
        with self.assertRaises(kho_mod.LoiKho):
            self.xt.doi_mat_khau("datcarplay", "sai", "mat-khau-moi-123")
        self.xt.doi_mat_khau("datcarplay", "mat-khau-dai-1", "mat-khau-moi-123")
        self.assertIsNone(self.xt.kiem_phien(tok))
        self.assertTrue(self.xt.dang_nhap("datcarplay", "mat-khau-moi-123")["token"])
        self.assertIsNone(self.xt.kiem_phien(""))
        self.assertIsNone(self.xt.kiem_phien("x" * 500))

    def test_mat_khau_ngan_va_ten_xau_bi_tu_choi(self):
        with self.assertRaises(kho_mod.LoiKho):
            self.xt.dat_mat_khau("dat", "ngan")
        with self.assertRaises(kho_mod.LoiKho):
            self.xt.dat_mat_khau("Tên Có Dấu", "mat-khau-dai-1")


if __name__ == "__main__":
    unittest.main()
