import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tests._nap import nap

kho_chu = nap("kho_chu")
T = 300_000_000


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc).timestamp()


NAY = utc(2026, 12, 23, 5)   # thứ Tư, tuần 21/12


class TestKhoChu(unittest.TestCase):
    def setUp(self):
        self.duong = Path(tempfile.mkdtemp(prefix="fhm-chu-")) / "chu.sqlite3"
        self.kho = kho_chu.KhoChu(self.duong)
        self.lan = self.kho.them_nhan_vien("Lan")

    def tearDown(self):
        self.kho.dong()

    def test_them_nhan_vien_tran_mac_dinh(self):
        ds = self.kho.danh_sach(NAY)
        self.assertEqual([(d["ten"], d["tran_tuan"], d["trang_thai"]) for d in ds], [("Lan", T, "chua_noi")])

    def test_ten_rong_bi_tu_choi(self):
        with self.assertRaises(kho_chu.LoiKho):
            self.kho.them_nhan_vien("  ")

    def test_ma_chi_luu_bam(self):
        ma = self.kho.tao_ma(self.lan)
        self.assertGreaterEqual(len(ma), 40)
        db = sqlite3.connect(str(self.duong))
        tho = b"".join(str(v).encode() for row in db.execute("SELECT * FROM nhan_vien") for v in row)
        db.close()
        self.assertNotIn(ma.encode(), tho)
        self.assertEqual(self.kho.tim_theo_ma(ma)["id"], self.lan)

    def test_tim_theo_ma_sai_la_none(self):
        self.kho.tao_ma(self.lan)
        self.assertIsNone(self.kho.tim_theo_ma("sai"))
        self.assertIsNone(self.kho.tim_theo_ma(""))

    def test_thu_hoi(self):
        ma = self.kho.tao_ma(self.lan)
        self.kho.thu_hoi(self.lan)
        self.assertTrue(self.kho.tim_theo_ma(ma)["thu_hoi"])
        self.assertEqual(self.kho.danh_sach(NAY)[0]["trang_thai"], "thu_hoi")

    def test_gui_lap_khong_cong_hai_lan(self):
        self.kho.tao_ma(self.lan)
        for _ in range(3):
            self.kho.ghi_bao_cao(self.lan, {"2026-12-22": 100, "2026-12-23": 50}, NAY, "lan.vn", False)
        d = self.kho.danh_sach(NAY)[0]
        self.assertEqual(d["dung_tuan"], 150)
        self.assertEqual((d["trang_thai"], d["dia_chi"]), ("dang_chay", "lan.vn"))

    def test_han_muc_cho_dung_cong_thuc(self):
        self.kho.cong_them(self.lan, 50_000_000, "chuyển khoản", utc(2026, 12, 15, 3))
        self.kho.ghi_bao_cao(self.lan, {"2026-12-16": 320_000_000}, utc(2026, 12, 20), "lan.vn", True)
        hm = self.kho.han_muc_cho(self.lan, NAY)
        self.assertEqual((hm["ten"], hm["tuan"], hm["tran_tuan"], hm["so_du_mua"]),
                         ("Lan", "2026-12-21", T, 30_000_000))
        self.assertEqual(hm["lien_he"], "liên hệ người quản lý để mua thêm hạn mức")

    def test_tran_cu_cua_tuan_cu_giu_nguyen(self):
        self.kho.ghi_bao_cao(self.lan, {"2026-12-16": 250_000_000}, utc(2026, 12, 20), "lan.vn", False)
        self.kho.cong_them(self.lan, 10_000_000, "", utc(2026, 12, 15))
        self.kho.doi_tran(self.lan, 200_000_000, NAY)       # hạ trần từ tuần này
        hm = self.kho.han_muc_cho(self.lan, NAY)
        self.assertEqual((hm["tran_tuan"], hm["so_du_mua"]), (200_000_000, 10_000_000))

    def test_mat_lien_lac_sau_hai_gio(self):
        self.kho.tao_ma(self.lan)
        self.kho.ghi_bao_cao(self.lan, {"2026-12-23": 1}, NAY, "lan.vn", False)
        self.assertEqual(self.kho.danh_sach(NAY + 7200)[0]["trang_thai"], "dang_chay")
        self.assertEqual(self.kho.danh_sach(NAY + 7201)[0]["trang_thai"], "mat_lien_lac")

    def test_da_ngat_khi_het(self):
        self.kho.tao_ma(self.lan)
        self.kho.ghi_bao_cao(self.lan, {"2026-12-22": T}, NAY, "lan.vn", True)
        d = self.kho.danh_sach(NAY)[0]
        self.assertEqual((d["trang_thai"], d["con_lai"]), ("da_ngat", 0))

    def test_cong_them_sau_khi_ngat_thi_het_ghi_da_ngat_ngay(self):
        # Chạy thử 23/12: anh cộng thêm xong, nhân viên đã chạy lại mà trang chủ vẫn ghi "Đã ngắt" tới lần báo sau.
        self.kho.tao_ma(self.lan)
        self.kho.ghi_bao_cao(self.lan, {"2026-12-22": T}, NAY, "lan.vn", True)
        self.kho.cong_them(self.lan, 500_000, "chuyển khoản", NAY + 60)
        d = self.kho.danh_sach(NAY + 61)[0]
        self.assertEqual((d["trang_thai"], d["con_lai"]), ("dang_chay", 500_000))

    def test_nang_tran_sau_khi_ngat_thi_het_ghi_da_ngat_ngay(self):
        self.kho.tao_ma(self.lan)
        self.kho.ghi_bao_cao(self.lan, {"2026-12-22": T}, NAY, "lan.vn", True)
        self.kho.doi_tran(self.lan, T + 1_000_000, NAY + 60)
        self.assertEqual(self.kho.danh_sach(NAY + 61)[0]["trang_thai"], "dang_chay")

    def test_bao_ngat_moi_tuan_mot_lan(self):
        self.kho.tao_ma(self.lan)
        self.assertTrue(self.kho.ghi_bao_cao(self.lan, {"2026-12-22": T}, NAY, "x", True))
        self.assertFalse(self.kho.ghi_bao_cao(self.lan, {"2026-12-22": T}, NAY + 60, "x", True))
        self.assertTrue(self.kho.ghi_bao_cao(self.lan, {"2026-12-28": T}, utc(2026, 12, 28, 5), "x", True))

    def test_may_la_roi_xac_nhan(self):
        self.kho.tao_ma(self.lan)
        self.assertEqual(self.kho.kiem_may(self.lan, "may-1"), "ok")
        self.assertEqual(self.kho.kiem_may(self.lan, "may-1"), "ok")
        self.assertEqual(self.kho.kiem_may(self.lan, "may-2"), "may_la_moi")
        self.assertEqual(self.kho.kiem_may(self.lan, "may-2"), "may_la")
        self.assertEqual(self.kho.danh_sach(NAY)[0]["trang_thai"], "may_la")
        self.kho.xac_nhan_may(self.lan)
        self.assertEqual(self.kho.kiem_may(self.lan, "may-2"), "ok")
        self.assertEqual(self.kho.kiem_may(self.lan, "may-1"), "may_la_moi")

    def test_tao_ma_moi_xoa_rang_buoc_may(self):
        ma1 = self.kho.tao_ma(self.lan)
        self.kho.kiem_may(self.lan, "may-1")
        ma2 = self.kho.tao_ma(self.lan)
        self.assertIsNone(self.kho.tim_theo_ma(ma1))
        self.assertEqual(self.kho.kiem_may(self.lan, "may-9"), "ok")
        self.assertEqual(self.kho.tim_theo_ma(ma2)["id"], self.lan)

    def test_dong_tru_can_ghi_chu(self):
        with self.assertRaises(kho_chu.LoiKho):
            self.kho.cong_them(self.lan, -5, " ", NAY)
        with self.assertRaises(kho_chu.LoiKho):
            self.kho.cong_them(self.lan, 0, "x", NAY)
        self.kho.cong_them(self.lan, -5, "nhập nhầm", NAY)
        self.assertEqual(self.kho.chi_tiet(self.lan, NAY)["cong_them"][0]["so_token"], -5)

    def test_chi_tiet_28_ngay(self):
        self.kho.ghi_bao_cao(self.lan, {"2026-12-23": 9}, NAY, "x", False)
        ct = self.kho.chi_tiet(self.lan, NAY)
        self.assertEqual(len(ct["ngay"]), 28)
        self.assertEqual(ct["ngay"]["2026-12-23"], 9)

    def test_khong_thay_nhan_vien(self):
        with self.assertRaises(kho_chu.KhongThay):
            self.kho.han_muc_cho(999, NAY)

    def test_cai_dat_lien_he(self):
        self.assertEqual(self.kho.cai_dat()["lien_he"], "liên hệ người quản lý để mua thêm hạn mức")
        self.kho.luu_cai_dat("nhắn Zalo cho anh Việt Anh")
        self.assertEqual(self.kho.han_muc_cho(self.lan, NAY)["lien_he"], "nhắn Zalo cho anh Việt Anh")


if __name__ == "__main__":
    unittest.main()
