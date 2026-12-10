import unittest

from tests._tai import VIN1, VIN2, VIN_LOI, MoiTruong, mod, ts

nv_mod = mod("nghiep_vu")
kho_mod = mod("kho")
DU = f"Anh Hùng 0912345678\nVIN {VIN1}\nMazda 3 2016"


class CoMoiTruong(unittest.TestCase):
    co_chuong_trinh = True

    def setUp(self):
        self.m = MoiTruong(co_chuong_trinh=self.co_chuong_trinh)
        self.kho, self.nv = self.m.kho, self.m.nv

    def tearDown(self):
        self.m.don()


class TestSalesLa(CoMoiTruong):
    def test_nguoi_la_vao_cho_duyet_bao_mot_lan_moi_ngay(self):
        cau = self.m.tin(DU, uid="la", ten="Người Lạ")
        self.assertIn("chưa được cấp quyền", cau)
        self.assertEqual(self.kho.sales("la")["trang_thai"], "cho")
        self.assertEqual(self.m.tin(DU, uid="la"), "")
        self.assertEqual(self.kho.ds_ca(), [])
        self.m.dong.t += 86401
        self.assertIn("chưa được cấp quyền", self.m.tin("alo", uid="la"))

    def test_duyet_xong_bot_bao_cho_sales(self):
        self.m.tin("alo", uid="la", ten="Người Lạ")
        self.nv.sua_sales("la", "duyet", ten="Tuấn")
        s = self.kho.sales("la")
        self.assertEqual((s["trang_thai"], s["ten"]), ("duyet", "Tuấn"))
        self.nv.bao_ma_cho_sales(self.m.gui)
        self.assertEqual(len(self.m.gui.da_gui), 1)
        self.assertEqual(self.m.gui.da_gui[0][0], "c-la")
        self.assertIn("được duyệt", self.m.gui.da_gui[0][1])
        self.nv.bao_ma_cho_sales(self.m.gui)
        self.assertEqual(len(self.m.gui.da_gui), 1)       # không báo lại

    def test_bi_chan_thi_im(self):
        self.m.tin("alo", uid="la")
        self.nv.sua_sales("la", "chan")
        self.assertEqual(self.m.tin(DU, uid="la"), "")
        self.assertEqual(self.kho.ds_ca(), [])

    def test_tin_nhom_bo_qua_khong_ghi_sales(self):
        self.assertEqual(self.m.tin(DU, uid="g1", nhom=True), "")
        self.assertIsNone(self.kho.sales("g1"))


class TestCapMa(CoMoiTruong):
    def setUp(self):
        super().setUp()
        self.m.duyet()

    def test_mot_tin_du_thi_ghi_khach_va_tra_ma(self):
        self.assertEqual(self.m.tin(DU), "")          # mã đi qua đường gửi chung
        ca = self.kho.ds_ca()[0]
        self.assertEqual((ca["ten"], ca["sdt"], ca["vin"], ca["dong_xe"], ca["nam_xe"]),
                         ("Anh Hùng", "0912345678", VIN1, "Mazda 3", 2016))
        self.assertEqual((ca["ma"], ca["ma_tt"], ca["nguon"], ca["sales_ten"]), ("MA-234567-2016", "co", "bot", "Sales Một"))
        self.assertEqual(self.nv.bao_ma_cho_sales(self.m.gui), 1)
        chat, text = self.m.gui.da_gui[0]
        self.assertEqual(chat, "c-u1")
        self.assertIn("MA-234567-2016", text)
        self.assertIn("Anh Hùng", text)
        self.assertTrue(self.kho.ca(ca["id"])["da_bao_sales"])
        self.assertEqual(self.nv.bao_ma_cho_sales(self.m.gui), 0)

    def test_nhieu_tin_ghep_lai(self):
        cau = self.m.tin("Anh Hùng 0912345678")
        self.assertIn("VIN", cau)
        self.assertIn("đời xe", cau)
        self.assertIn("Anh Hùng", cau)
        self.assertEqual(self.kho.ds_ca(), [])
        self.assertEqual(self.m.tin(f"{VIN1} 2016"), "")
        self.assertEqual(self.kho.ds_ca()[0]["ten"], "Anh Hùng")

    def test_tin_sau_chi_la_ten(self):
        self.assertIn("tên khách", self.m.tin(f"0912345678 {VIN1} đời 16"))
        self.assertEqual(self.m.tin("Chị Mai"), "")
        self.assertEqual(self.kho.ds_ca()[0]["ten"], "Chị Mai")

    def test_nhap_het_han(self):
        self.m.tin("Anh Hùng 0912345678")
        self.m.dong.t += 31 * 60
        cau = self.m.tin(f"{VIN1} 2016")
        self.assertIn("tên khách", cau)
        self.assertEqual(self.kho.ds_ca(), [])

    def test_vin_khac_la_khach_khac(self):
        self.m.tin(f"Anh Hùng 0912345678 {VIN1}")
        cau = self.m.tin(f"{VIN2} 2018")
        self.assertIn("tên khách", cau)               # không ghép tên khách trước vào VIN mới

    def test_huy(self):
        self.m.tin("Anh Hùng 0912345678")
        self.assertIn("huỷ", self.m.tin("Huỷ").lower())
        self.assertEqual(self.kho.nhap("u1", 9999), {})

    def test_huong_dan_va_tin_khong_doc_duoc(self):
        self.assertIn("ví dụ", self.m.tin("/start"))
        self.assertIn("ví dụ", self.m.tin("alo"))
        self.assertIn("chữ", self.m.tin("", la_chu=False))

    def test_vin_da_cap_tra_lai_ma_cu_khong_tao_trung(self):
        self.m.tin(DU)
        cau = self.m.tin(f"Chị Lan 0987654321 {VIN1} 2016")
        self.assertIn("MA-234567-2016", cau)
        self.assertIn("đã cấp mã", cau)
        self.assertEqual(len(self.kho.ds_ca()), 1)

    def test_tin_trung_khong_xu_ly_lai(self):
        self.m.tin(DU, mid="x1")
        self.assertEqual(self.m.tin(f"Chị Lan 0987654321 {VIN2} 2018", mid="x1"), "")
        self.assertEqual(len(self.kho.ds_ca()), 1)

    def test_loi_ma(self):
        cau = self.m.tin(f"Anh Hùng 0912345678 {VIN_LOI} 2016")
        self.assertIn("Không tính được mã", cau)
        self.assertIn("VIN không có trong bảng", cau)
        ca = self.kho.ds_ca()[0]
        self.assertEqual(ca["ma_tt"], "loi")
        # gửi lại đúng VIN đó: dùng lại hồ sơ cũ, không tạo khách trùng
        self.m.tin(f"Anh Hùng 0912345678 {VIN_LOI} 2016")
        self.assertEqual(len(self.kho.ds_ca()), 1)

    def test_tran_moi_ngay(self):
        self.kho.luu_cai_dat({"tran_ma_moi_ngay": 1})
        self.m.tin(DU)
        cau = self.m.tin(f"Chị Lan 0987654321 {VIN2} 2018")
        self.assertIn("giới hạn", cau)
        self.assertEqual(len(self.kho.ds_ca()), 1)
        self.m.dong.t = ts(d=11)
        self.assertEqual(self.m.tin(f"Chị Lan 0987654321 {VIN2} 2018"), "")
        self.assertEqual(len(self.kho.ds_ca()), 2)

    def test_gui_hong_thi_gui_lai_toi_da_5_lan(self):
        self.m.tin(DU)
        self.m.gui.loi = "mạng lỗi"
        for _ in range(7):
            self.nv.bao_ma_cho_sales(self.m.gui)
        self.assertEqual(self.kho.ds_ca()[0]["so_lan_bao"], 5)
        self.m.gui.loi = ""
        self.assertEqual(self.nv.bao_ma_cho_sales(self.m.gui), 0)


class TestChuaCoChuongTrinh(CoMoiTruong):
    co_chuong_trinh = False

    def test_ghi_khach_cho_ma_roi_co_chuong_trinh_thi_tinh_va_gui(self):
        self.m.duyet()
        cau = self.m.tin(DU)
        self.assertIn("có mã bot sẽ nhắn lại", cau)
        ca = self.kho.ds_ca()[0]
        self.assertEqual(ca["ma_tt"], "cho")
        self.assertEqual(self.nv.vong_nen(self.m.gui), {"tinh_ma": 0, "da_gui": 0})
        self.m.cai_chuong_trinh()
        self.assertEqual(self.nv.vong_nen(self.m.gui), {"tinh_ma": 1, "da_gui": 1})
        self.assertIn("MA-234567-2016", self.m.gui.da_gui[0][1])

    def test_cap_ma_tay_bao_chua_cai(self):
        ca = self.nv.them_ca({"ten": "Anh Hùng", "vin": VIN1})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.cap_ma(ca["id"])


class TestTrangCrm(CoMoiTruong):
    def test_them_tay_va_tinh_ma(self):
        ca = self.nv.them_ca({"ten": "Anh Hùng", "sdt": "0912 345 678", "vin": VIN1.lower(), "nam_xe": "2016", "cap_ma": True})
        self.assertEqual((ca["sdt"], ca["vin"], ca["ma_tt"], ca["ma"]), ("0912345678", VIN1, "co", "MA-234567-2016"))
        self.assertEqual(ca["nguon"], "tay")
        # nhập tay thì không gửi cho sales nào
        self.assertEqual(self.nv.bao_ma_cho_sales(self.m.gui), 0)

    def test_them_tay_co_ma_san(self):
        ca = self.nv.them_ca({"ten": "Anh Hùng", "vin": VIN1, "ma": "ABC-123"})
        self.assertEqual((ca["ma"], ca["ma_tt"]), ("ABC-123", "co"))

    def test_kiem_o(self):
        for bad in ({"ten": ""}, {"ten": "A", "sdt": "123"}, {"ten": "A", "vin": "ABC"}, {"ten": "A", "nam_xe": "1990"},
                    {"ten": "A", "dong_xe": "Toyota"}, {"ten": "A", "so_tien": "nhiều"}):
            with self.assertRaises(kho_mod.LoiKho, msg=str(bad)):
                self.nv.them_ca(bad)

    def test_vin_trung_bi_tu_choi(self):
        self.nv.them_ca({"ten": "A", "vin": VIN1})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.them_ca({"ten": "B", "vin": VIN1})

    def test_da_cai_da_thu_tu_dien_ngay_va_gia(self):
        self.kho.luu_cai_dat({"gia_ban": 1500000})
        ca = self.nv.them_ca({"ten": "A", "vin": VIN1})
        ca = self.nv.luu_ca(ca["id"], {"ket_qua": "da_cai", "da_thu": True})
        self.assertEqual((ca["ngay_cai"], ca["ngay_thu"], ca["so_tien"]), ("2026-12-10", "2026-12-10", 1500000))

    def test_doi_vin_thi_ma_cu_luu_lai_va_tinh_lai(self):
        ca = self.nv.them_ca({"ten": "A", "vin": VIN1, "cap_ma": True})
        ca = self.nv.luu_ca(ca["id"], {"vin": VIN2})
        self.assertEqual(ca["ma_cu"], "MA-234567")
        self.assertEqual((ca["ma"], ca["ma_tt"]), ("MA-123456", "co"))

    def test_loc_va_tim(self):
        a = self.nv.them_ca({"ten": "Anh Hùng", "vin": VIN1, "cap_ma": True})
        b = self.nv.them_ca({"ten": "Chị Lan", "vin": VIN2})
        self.nv.luu_ca(a["id"], {"ket_qua": "da_cai"})
        d = self.nv.ds_ca()
        self.assertEqual(d["dem"]["tat_ca"], 2)
        self.assertEqual(d["dem"]["cho_ma"], 1)
        self.assertEqual(d["dem"]["chua_thu"], 1)
        self.assertEqual([c["id"] for c in self.nv.ds_ca("cho_ma")["ds"]], [b["id"]])
        self.assertEqual([c["ten"] for c in self.nv.ds_ca(q="lan")["ds"]], ["Chị Lan"])
        self.nv.an_ca(b["id"], True)
        self.assertEqual(self.nv.ds_ca()["dem"]["an"], 1)
        self.assertEqual(self.nv.ds_ca()["dem"]["tat_ca"], 1)

    def test_doanh_thu(self):
        self.m.duyet()
        self.m.tin(DU)
        a = self.kho.ds_ca()[0]
        b = self.nv.them_ca({"ten": "Chị Lan", "vin": VIN2, "cap_ma": True})
        self.nv.luu_ca(a["id"], {"ket_qua": "da_cai", "da_thu": True, "so_tien": "1.500.000"})
        self.nv.luu_ca(b["id"], {"ket_qua": "da_cai"})
        d = self.nv.doanh_thu("hom_nay")
        self.assertEqual((d["so_ma_cap"], d["so_ca_cai"], d["doanh_thu"], d["so_ca_chua_thu"]), (2, 2, 1500000, 1))
        self.assertIsNone(d["tien_chua_thu"])        # chưa đặt giá bán: không đoán
        self.assertEqual({s["ten"] for s in d["theo_sales"]}, {"Sales Một", "Nhập tay trên CRM"})
        self.kho.luu_cai_dat({"gia_ban": 1200000})
        self.assertEqual(self.nv.doanh_thu("hom_nay")["tien_chua_thu"], 1200000)
        self.m.dong.t = ts(d=11)
        self.assertEqual(self.nv.doanh_thu("hom_nay")["doanh_thu"], 0)
        self.assertEqual(self.nv.doanh_thu("thang")["doanh_thu"], 1500000)

    def test_dien_mau_khong_vo_vi_ngoac_la(self):
        s = nv_mod.dien_mau("{ma} {la} {{x}} {xe}", {"ma": "M1", "dong_xe": "CX-5", "nam_xe": 2017})
        self.assertEqual(s, "M1 {la} {{x}} CX-5 2017")

    def test_thu_tinh_ma(self):
        self.assertEqual(self.nv.thu_tinh_ma(VIN1, "", "2016")["ma"], "MA-234567-2016")
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.thu_tinh_ma(VIN_LOI)


class TestKhoCu(unittest.TestCase):
    def test_mo_duoc_kho_ban_1(self):
        import sqlite3
        import shutil
        import tempfile
        from pathlib import Path
        td = Path(tempfile.mkdtemp())
        try:
            db = sqlite3.connect(td / "crm.sqlite3")
            db.executescript("CREATE TABLE khach (id INTEGER PRIMARY KEY, ten TEXT);"
                             "INSERT INTO khach(ten) VALUES('khách cũ');"
                             "CREATE TABLE cai_dat (k TEXT PRIMARY KEY, v TEXT NOT NULL);"
                             "INSERT INTO cai_dat VALUES('conn_id', '\"abc\"'), ('gia_ban', '900000');")
            db.commit()
            db.close()
            kho = kho_mod.Kho(td / "crm.sqlite3")
            self.assertEqual(kho.ds_ca(), [])
            self.assertEqual(kho.cai_dat()["gia_ban"], 900000)
            self.assertNotIn("conn_id", kho.cai_dat())
            self.assertEqual(kho._q("SELECT ten FROM khach")[0]["ten"], "khách cũ")   # không xoá dữ liệu cũ
            kho.dong()
        finally:
            shutil.rmtree(td, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
