import unittest
from datetime import date, timedelta

from tests._tai import NaoTam, bay_gio, mod

lich = mod("lich")
kho = mod("kho")


class TestLich(unittest.TestCase):
    def test_khung_hen_gio_facebook(self):
        now = bay_gio()
        self.assertTrue(lich.kiem_gio_hen(now + timedelta(minutes=5), now))
        self.assertEqual(lich.kiem_gio_hen(now + timedelta(minutes=11), now), "")
        self.assertEqual(lich.kiem_gio_hen(now + timedelta(days=29), now), "")
        self.assertTrue(lich.kiem_gio_hen(now + timedelta(days=31), now))

    def test_gio_yen_lang(self):
        self.assertTrue(lich.trong_gio_yen_lang(bay_gio(h=23), (22, 7)))
        self.assertTrue(lich.trong_gio_yen_lang(bay_gio(h=6, mi=59), (22, 7)))
        self.assertFalse(lich.trong_gio_yen_lang(bay_gio(h=7, mi=15), (22, 7)))
        self.assertFalse(lich.trong_gio_yen_lang(bay_gio(h=20), (22, 7)))
        self.assertTrue(lich.trong_gio_yen_lang(bay_gio(h=13), (12, 14)))
        self.assertFalse(lich.trong_gio_yen_lang(bay_gio(h=13), (5, 5)))

    def test_goi_y_gio(self):
        now = bay_gio(h=9)
        g = lich.goi_y_gio("20:15", None, lambda d: 0, 1, now)
        self.assertEqual((g.date(), g.hour, g.minute), (now.date(), 20, 15))
        g = lich.goi_y_gio("07:15", None, lambda d: 0, 1, now)       # 7h15 hôm nay đã qua
        self.assertEqual(g.date(), now.date() + timedelta(days=1))
        g = lich.goi_y_gio("20:15", None, lambda d: 1 if d == now.date() else 0, 1, now)   # hôm nay đủ bài
        self.assertEqual(g.date(), now.date() + timedelta(days=1))
        g = lich.goi_y_gio("20:15", date(2026, 12, 3), lambda d: 0, 1, now)
        self.assertEqual(g.date(), date(2026, 12, 3))
        self.assertIsNone(lich.goi_y_gio("20:15", None, lambda d: 9, 1, now))
        self.assertIsNone(lich.goi_y_gio("23:00", None, lambda d: 0, 1, now, (22, 7)))

    def test_utm(self):
        self.assertEqual(lich.gan_utm("https://bando.vietanhmentor.com", "TM-1"),
                         "https://bando.vietanhmentor.com/?utm_source=facebook&utm_medium=post&utm_campaign=tm-1")
        u = lich.gan_utm("bando.vietanhmentor.com/dk?utm_source=zalo&a=1", "TM-1")
        self.assertIn("utm_source=zalo", u)
        self.assertNotIn("utm_source=facebook", u)
        self.assertIn("a=1", u)
        self.assertEqual(lich.gan_utm("", "x"), "")

    def test_moc_so_lieu(self):
        len_luc = bay_gio(h=8)
        self.assertEqual(lich.moc_den_han(len_luc, {}, len_luc + timedelta(minutes=30)), [])
        self.assertEqual(lich.moc_den_han(len_luc, {}, len_luc + timedelta(hours=7)), ["1h", "6h"])
        self.assertEqual(lich.moc_den_han(len_luc, {"1h": {}}, len_luc + timedelta(hours=7)), ["6h"])
        self.assertEqual(lich.moc_den_han(len_luc, {}, len_luc + timedelta(days=20)), [])


class TestKho(unittest.TestCase):
    def setUp(self):
        self.nao = NaoTam()
        self.k = kho.Kho(self.nao.goc)

    def tearDown(self):
        self.nao.don()

    def test_ghi_doc_tieng_viet(self):
        self.k.tao_hoac_cap_nhat("TM-1", lambda cu: {"trang": "TM", "trang_thai": "cho_duyet",
                                                     "tieu_de": "Bán được chưa chắc đã thu được",
                                                     "noi_dung": "Dòng một\n\nDòng hai có dấu: ắ ặ ỗ"})
        it = self.k.doc("TM-1")
        self.assertEqual(it["tieu_de"], "Bán được chưa chắc đã thu được")
        self.assertEqual(it["noi_dung"], "Dòng một\n\nDòng hai có dấu: ắ ặ ỗ")
        self.assertTrue(it["cap_nhat"])
        self.assertEqual([x["ma"] for x in self.k.ds(trang_thai="cho_duyet", trang="tm")], ["TM-1"])
        self.assertEqual(self.k.ds(trang_thai="da_dang"), [])

    def test_ma_khong_hop_le(self):
        for ma in ("../x", "", "a/b", ".an"):
            with self.assertRaises(kho.LoiKho):
                self.k.duong(ma)

    def test_trong_nao_chan_thoat_ra_ngoai(self):
        self.assertIsNone(self.k.trong_nao("../../etc/passwd"))
        self.assertIsNone(self.k.trong_nao("/etc/passwd"))
        self.assertIsNotNone(self.k.trong_nao("wiki/DNA và sản phẩm.md"))

    def test_cap_nhat_bai_khong_co(self):
        with self.assertRaises(kho.LoiKho):
            self.k.cap_nhat("TM-9", lambda it: it)

    def test_lich_su_gioi_han(self):
        it = {}
        for i in range(80):
            kho.ghi_lich_su(it, "viec", "anh", str(i))
        self.assertEqual(len(it["lich_su"]), kho.LICH_SU_TOI_DA)
        self.assertEqual(it["lich_su"][-1]["ghi_chu"], "79")


class TestTuDuyet(unittest.TestCase):
    BAI = {"loai": "bai-fanpage", "cham": {"pass": True, "diem": 90}, "loi_ma": []}
    BAT = {"tu_duyet": True, "nguong": 85}

    def test_tat_thi_khong(self):
        self.assertFalse(kho.xet_tu_duyet(self.BAI, {"tu_duyet": False, "nguong": 70})[0])
        self.assertFalse(kho.xet_tu_duyet(self.BAI, kho.chuan_cai_dat({}))[0])

    def test_khong_bao_gio_tu_duyet_tin_khach_quang_cao_don(self):
        for loai in ("tin-khach", "quang-cao", "don-hang"):
            it = dict(self.BAI, loai=loai, cham={"pass": True, "diem": 100})
            ok, ly = kho.xet_tu_duyet(it, {"tu_duyet": True, "nguong": 70})
            self.assertFalse(ok, loai)
            self.assertIn("không bao giờ", ly)

    def test_dieu_kien(self):
        self.assertTrue(kho.xet_tu_duyet(self.BAI, self.BAT)[0])
        self.assertTrue(kho.xet_tu_duyet(dict(self.BAI, cham={"pass": True, "diem": 85}), self.BAT)[0])
        self.assertFalse(kho.xet_tu_duyet(dict(self.BAI, cham={"pass": True, "diem": 84.9}), self.BAT)[0])
        self.assertFalse(kho.xet_tu_duyet(dict(self.BAI, cham={"pass": False, "diem": 99}), self.BAT)[0])
        self.assertFalse(kho.xet_tu_duyet(dict(self.BAI, cham={}), self.BAT)[0])
        self.assertFalse(kho.xet_tu_duyet(dict(self.BAI, loi_ma=[{"muc_do": "nhe"}]), self.BAT)[0])
        self.assertFalse(kho.xet_tu_duyet(dict(self.BAI, loai=""), self.BAT)[0])

    def test_nguong_bi_kep(self):
        self.assertEqual(kho.nguong_hop_le(10), 70)
        self.assertEqual(kho.nguong_hop_le(150), 100)
        self.assertEqual(kho.nguong_hop_le("x"), 85)
        cd = kho.chuan_cai_dat({"tu_duyet": "true", "toi_da_moi_ngay": 99, "gio_yen_lang": [25, 1], "het_han_gio": 1})
        self.assertFalse(cd["tu_duyet"])            # chỉ True thật mới bật
        self.assertEqual(cd["toi_da_moi_ngay"], 5)
        self.assertEqual(cd["gio_yen_lang"], [22, 7])
        self.assertEqual(cd["het_han_gio"], 12)


if __name__ == "__main__":
    unittest.main()
