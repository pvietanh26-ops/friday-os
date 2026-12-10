"""Bản 2.1: CRM đọc nhóm Zalo nhận mã (tin Hộp thư FRIDAY), ghi khách từ tin sales, ghép mã bot trả. Không nhắn gì."""
import unittest

from tests._tai import VIN1, VIN2, MoiTruong, mod, ts

trich = mod("trich")
nen = mod("nen")

SALES = ("111", "Hùng Sales")
SALES2 = ("222", "Lan Sales")
BOT = ("999", "Bot DatCarplay")


class NhomGia:
    """Tin của một nhóm như Hộp thư FRIDAY trả (conversations.tin_nhan)."""

    def __init__(self, m: MoiTruong):
        self.m = m
        self.id = 100

    def tin(self, nguoi, text, ext=None, tra_loi=None, loai="text", kieu="customer", luc=None):
        self.id += 1
        meta = {}
        if tra_loi:
            meta["replyTo"] = {"msgId": tra_loi, "senderId": SALES[0], "senderName": SALES[1], "text": ""}
        return {"id": self.id, "sender_id": nguoi[0], "sender_name": nguoi[1], "sender_type": kieu, "message_type": loai,
                "text": text, "external_message_id": ext or f"z{self.id}", "metadata": meta,
                "created_at": luc or self.m.dong()}

    def gui(self, nguoi, text, **kw):
        t = self.tin(nguoi, text, **kw)
        return self.m.nv.xu_ly_tin_nhom(t), t


class TestTachMa(unittest.TestCase):
    def test_co_nhan(self):
        self.assertEqual(trich.tach_ma("Mã kích hoạt: AB12-CD34"), "AB12-CD34")
        self.assertEqual(trich.tach_ma(f"VIN {VIN1}\nMã: XYZ789", VIN1), "XYZ789")
        self.assertEqual(trich.tach_ma("Code = 12345678"), "12345678")
        self.assertEqual(trich.tach_ma("*Mã kích hoạt:*\n`QWE-123-RTY`"), "QWE-123-RTY")
        self.assertEqual(trich.tach_ma(f"VIN {VIN1} - Mã: M1 (dùng một lần)", VIN1), "M1")
        self.assertEqual(trich.tach_ma("Mazda: 3"), "")

    def test_khong_nhan_mot_dong_ma(self):
        self.assertEqual(trich.tach_ma(f"Xe {VIN1}\nA1B2C3D4E5", VIN1), "A1B2C3D4E5")

    def test_khong_phai_ma(self):
        self.assertEqual(trich.tach_ma("Mã: không tìm thấy VIN này, kiểm tra lại"), "")
        self.assertEqual(trich.tach_ma(f"VIN {VIN1}", VIN1), "")
        self.assertEqual(trich.tach_ma(VIN1, VIN1), "")
        self.assertEqual(trich.tach_ma("0912345678"), "")
        self.assertEqual(trich.tach_ma("Đang xử lý, chờ chút"), "")
        self.assertEqual(trich.tach_ma("ABC123\nDEF456"), "")          # hai ứng viên: không đoán
        self.assertEqual(trich.tach_ma("Mã VIN: " + VIN1, VIN1), "")


class TestDocNhom(unittest.TestCase):
    def setUp(self):
        self.m = MoiTruong(co_chuong_trinh=False)
        self.n = NhomGia(self.m)

    def tearDown(self):
        self.m.don()

    def ca(self, vin=VIN1):
        ds = self.m.kho.ca_theo_vin(vin)
        return ds[0] if ds else None

    def test_mot_tin_du_thong_tin(self):
        kq, _ = self.n.gui(SALES, f"Anh Hùng 0912345678\nVIN {VIN1}\nMazda 3 2016")
        self.assertTrue(kq.startswith("ghi_khach:"))
        c = self.ca()
        self.assertEqual((c["ten"], c["sdt"], c["dong_xe"], c["nam_xe"]), ("Anh Hùng", "0912345678", "Mazda 3", 2016))
        self.assertEqual((c["nguon"], c["ma_tt"], c["sales_id"], c["sales_ten"]), ("nhom", "cho", SALES[0], SALES[1]))
        self.assertEqual(self.m.kho.sales(SALES[0])["trang_thai"], "duyet")     # người trong nhóm: không cần duyệt

    def test_bot_tra_ma_co_vin(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} đời 2016")
        self.m.dong.t += 20
        kq, t = self.n.gui(BOT, f"VIN {VIN1}\nMã kích hoạt: MA-777")
        c = self.ca()
        self.assertEqual(kq, f"ma:{c['id']}")
        self.assertEqual((c["ma"], c["ma_tt"], c["ma_luc"]), ("MA-777", "co", t["created_at"]))
        self.assertTrue(c["da_bao_sales"])
        self.assertEqual(self.m.kho.ds_sales()[0]["user_id"], SALES[0])        # bot không thành sales

    def test_bot_tra_ma_bang_trich_dan(self):
        _, t = self.n.gui(SALES, f"Chị Lan 0987654321 VIN {VIN1} Mazda 6 2015", ext="zm-1")
        kq, _ = self.n.gui(BOT, "Mã: ZZ-1", tra_loi="zm-1")
        self.assertEqual(self.ca()["ma"], "ZZ-1")
        self.assertTrue(kq.startswith("ma:"))

    def test_bot_tra_ma_khong_vin_mot_khach_dang_cho(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.n.gui(BOT, "Mã: K-1")
        self.assertEqual(self.ca()["ma"], "K-1")

    def test_hai_khach_dang_cho_khong_doan(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.n.gui(SALES2, f"Chị Lan 0987654321 VIN {VIN2} 2018")
        kq, _ = self.n.gui(BOT, "Mã: K-1")
        self.assertEqual(kq, "ma_chua_ghep")
        self.assertEqual((self.ca(VIN1)["ma"], self.ca(VIN2)["ma"]), ("", ""))

    def test_bot_tra_ma_cho_vin_chua_co(self):
        kq, _ = self.n.gui(BOT, f"VIN {VIN2}\nMã: NEW-1", tra_loi="khong-co")
        c = self.ca(VIN2)
        self.assertTrue(kq.startswith("ma:"))
        self.assertEqual((c["ma"], c["nguon"], c["sales_id"]), ("NEW-1", "nhom", SALES[0]))

    def test_bot_bao_loi(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        kq, _ = self.n.gui(BOT, f"VIN {VIN1} không có trong hệ thống, kiểm tra lại")
        self.assertTrue(kq.startswith("bot_bao_loi:"))
        self.assertEqual(self.ca()["ma_tt"], "loi")

    def test_thong_tin_truoc_vin_sau(self):
        self.assertEqual(self.n.gui(SALES, "Anh Hùng 0912345678")[0], "nhap")
        self.n.gui(SALES, f"VIN {VIN1} Mazda 3 2016")
        c = self.ca()
        self.assertEqual((c["ten"], c["sdt"], c["nam_xe"]), ("Anh Hùng", "0912345678", 2016))

    def test_vin_truoc_thong_tin_sau(self):
        self.n.gui(SALES, f"VIN {VIN1} Mazda 3 2016")
        self.m.dong.t += 60
        kq, _ = self.n.gui(SALES, "Anh Hùng 0912345678")
        self.assertTrue(kq.startswith("bo_sung:"))
        self.assertEqual((self.ca()["ten"], self.ca()["sdt"]), ("Anh Hùng", "0912345678"))

    def test_khach_ke_tiep_khong_tron_vao_khach_truoc(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        kq, _ = self.n.gui(SALES, "Chị Lan 0987654321")
        self.assertEqual(kq, "nhap")
        self.assertEqual(self.ca()["sdt"], "0912345678")
        self.n.gui(SALES, f"VIN {VIN2} Mazda 6 2018")
        self.assertEqual((self.ca(VIN2)["ten"], self.ca(VIN2)["sdt"]), ("Chị Lan", "0987654321"))

    def test_gui_lai_vin_khong_trung_khong_ghi_de(self):
        _, t = self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.m.nv.luu_ca(self.ca()["id"], {"ten": "Anh Hùng Mazda"})
        self.n.gui(SALES, f"Hùng 0912345678 VIN {VIN1} Mazda 3 2016")
        self.assertEqual(len(self.m.kho.ca_theo_vin(VIN1)), 1)
        c = self.ca()
        self.assertEqual((c["ten"], c["dong_xe"]), ("Anh Hùng Mazda", "Mazda 3"))

    def test_tin_trung_va_tin_bo_qua(self):
        t = self.n.tin(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.assertTrue(self.m.nv.xu_ly_tin_nhom(t).startswith("ghi_khach"))
        self.assertEqual(self.m.nv.xu_ly_tin_nhom(t), "trung")
        self.assertEqual(self.n.gui(SALES, "[ảnh]", loai="image")[0], "bo_qua")
        self.assertEqual(self.n.gui(("1", "Đạt Carplay"), f"VIN {VIN2} 2018", kieu="ai")[0], "bo_qua_ai")
        self.assertEqual(self.n.gui(SALES, "ok anh")[0], "khong_doc_duoc")
        self.assertIsNone(self.ca(VIN2))

    def test_sales_bi_chan(self):
        self.n.gui(SALES, "ok")
        self.m.nv.sua_sales(SALES[0], "chan")
        self.assertEqual(self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")[0], "sales_bi_chan")
        self.assertIsNone(self.ca())

    def test_bot_chon_theo_id(self):
        self.m.kho.luu_cai_dat({"bot_ma_id": "555"})
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.assertEqual(self.n.gui(BOT, "Mã: KHONG-PHAI")[0], "khong_doc_duoc")   # tên Bot nhưng không phải id đã chọn
        self.n.gui(("555", "Trợ lý mã"), "Mã: DUNG-1")
        self.assertEqual(self.ca()["ma"], "DUNG-1")

    def test_khach_nhom_khong_bi_friday_tu_tinh(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.m.cai_chuong_trinh()
        self.assertEqual(self.m.nv.tinh_ma_cho(), 0)
        self.assertEqual(self.ca()["ma_tt"], "cho")
        self.assertEqual(self.m.nv.bao_ma_cho_sales(self.m.gui), 0)
        self.assertEqual(self.m.gui.da_gui, [])

    def test_doanh_thu_tinh_sales_nhom(self):
        self.n.gui(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016")
        self.n.gui(BOT, f"VIN {VIN1} Mã: M1")
        dt = self.m.nv.doanh_thu("hom_nay")
        self.assertEqual(dt["so_ma_cap"], 1)
        self.assertEqual(dt["theo_sales"], [{"ten": SALES[1], "so": 1}])


ODIN = ("2132", "Bot Quản lí Odin")
YEU_CAU = "@Bot Quản lí Odin anh Đạt - 0541234325- Hanoi - mazda 3 - lm123432"


class TestCachNhomLamThat(unittest.TestCase):
    """Đúng chuỗi tin anh em test 10/12/2026 tối (số điện thoại đổi thành số giả)."""

    def setUp(self):
        self.m = MoiTruong(co_chuong_trinh=False)
        self.n = NhomGia(self.m)

    def tearDown(self):
        self.m.don()

    def ca(self, vin="LM123432"):
        ds = self.m.kho.ca_theo_vin(vin)
        return ds[0] if ds else None

    def test_doc_tin_tag_bot(self):
        d = trich.doc_tin_yeu_cau(YEU_CAU, "Bot Quản lí Odin")
        self.assertEqual(d, {"ten": "anh Đạt", "sdt": "0541234325", "khac": "Hanoi", "dong_xe": "Mazda 3",
                             "vin": "LM123432"})
        self.assertEqual(trich.doc_tin_bot_tao_goi(
            "⏳ Đang tạo gói cho VIN: LM123432 (Bản: AUTO) \u2014 yêu cầu bởi Hùngnq Agc..."),
            {"vin": "LM123432", "ban": "AUTO", "nguoi": "Hùngnq Agc"})
        self.assertEqual(trich.doc_ten_tep_goi("dist_hub_LM123432_AUTO.zip")["vin"], "LM123432")
        self.assertEqual(trich.chuan_vin("km001399"), "KM001399")
        self.assertEqual(trich.chuan_vin("0912345678"), "")
        self.assertEqual(trich.chuan_vin("V4.13"), "")

    def test_ca_chuoi_tin(self):
        self.n.gui(ODIN, "[Bot Quản lí Odin vừa vào nhóm]", loai="other")
        kq, _ = self.n.gui(SALES, YEU_CAU)
        self.assertTrue(kq.startswith("ghi_khach:"))
        c = self.ca()
        self.assertEqual((c["ten"], c["sdt"], c["dong_xe"], c["ma_tt"], c["sales_ten"]),
                         ("anh Đạt", "0541234325", "Mazda 3", "cho", SALES[1]))
        self.assertEqual(c["ghi_chu"], "Sales ghi: Hanoi")
        kq, _ = self.n.gui(ODIN, "⏳ Đang tạo gói cho VIN: LM123432 (Bản: AUTO) \u2014 yêu cầu bởi Hùng Sales...")
        self.assertTrue(kq.startswith("bot_dang_tao:"))
        kq, t = self.n.gui(ODIN, "dist_hub_LM123432_AUTO.zip", loai="file")
        self.assertTrue(kq.startswith("goi:"))
        c = self.ca()
        self.assertEqual((c["ma"], c["ma_tt"], c["ma_luc"]), ("dist_hub_LM123432_AUTO.zip", "co", t["created_at"]))
        self.assertEqual(len(self.m.kho.ds_ca()), 1)

    def test_chua_biet_ten_bot_thi_bot_nhac_lai_van_ghi_dung(self):
        self.n.gui(SALES, YEU_CAU)                  # CRM chưa biết tên bot: tên khách lẫn tên bot
        self.n.gui(ODIN, "⏳ Đang tạo gói cho VIN: LM123432 (Bản: AUTO) \u2014 yêu cầu bởi Hùng Sales...")
        self.n.gui(ODIN, "dist_hub_LM123432_AUTO.zip", loai="file")
        self.assertEqual(self.ca()["ma_tt"], "co")

    def test_bot_nhac_vin_chua_co_tin_sales(self):
        self.n.gui(SALES, "ok")
        self.n.gui(ODIN, "⏳ Đang tạo gói cho VIN: AB123456 (Bản: AUTO) \u2014 yêu cầu bởi Hùng Sales...")
        c = self.ca("AB123456")
        self.assertEqual((c["sales_id"], c["ma_tt"]), (SALES[0], "cho"))

    def test_file_goi_vin_chua_co(self):
        kq, _ = self.n.gui(ODIN, "dist_hub_ZX998877_AUTO.zip", loai="file")
        self.assertTrue(kq.startswith("goi:"))
        self.assertEqual(self.ca("ZX998877")["ma"], "dist_hub_ZX998877_AUTO.zip")

    def test_tin_gioi_thieu_dai_khong_thanh_khach(self):
        dai = "MAZDA SMART PLUS TWEAK_ALL V4.13 (KM001399). Liên hệ Em Tiến Đạt SĐT/Zalo 0931234655. " + "Tính năng. " * 40
        self.assertEqual(self.n.gui(("4408", "Tien Dat"), dai)[0], "khong_doc_duoc")
        self.assertEqual(self.m.kho.nhap("nhom:4408", 3600), {})

    def test_sua_khach_vin_ngan(self):
        self.n.gui(ODIN, "x", loai="other")
        self.n.gui(SALES, YEU_CAU)
        self.m.nv.luu_ca(self.ca()["id"], {"vin": "lm123432", "ten": "Anh Đạt"})
        self.assertEqual(self.ca()["ten"], "Anh Đạt")


class CongGia:
    def __init__(self):
        self.tin = []
        self.goi = []

    def tin_moi(self, conv, sau, gioi_han):
        self.goi.append((conv, sau))
        moi = [t for t in self.tin if t["id"] > sau]
        return moi[-gioi_han:] if not sau else moi[:gioi_han]


class TestVongDocNhom(unittest.TestCase):
    def setUp(self):
        self.m = MoiTruong(co_chuong_trinh=False)
        self.n = NhomGia(self.m)
        self.cong = CongGia()
        self.doc = nen.DocNhom(lambda: self.m.nv, self.cong)

    def tearDown(self):
        self.m.don()

    def test_chua_chon_nhom(self):
        self.assertEqual(self.doc.nhip(), nen.NGHI_KHONG_NHOM)
        self.assertEqual(self.cong.goi, [])

    def test_doc_tin_moi_mot_lan(self):
        self.m.kho.luu_cai_dat({"nhom_conv": 12067})
        self.cong.tin = [self.n.tin(SALES, f"Anh Hùng 0912345678 VIN {VIN1} 2016"), self.n.tin(BOT, "Mã: X-1")]
        self.assertEqual(self.doc.nhip(), nen.NGHI_NHOM)
        self.assertEqual(self.m.kho.ca_theo_vin(VIN1)[0]["ma"], "X-1")
        self.cong.tin.append(self.n.tin(SALES2, f"Chị Lan 0987654321 VIN {VIN2} 2018"))
        self.doc.nhip()
        self.assertEqual(self.cong.goi, [(12067, 0), (12067, self.cong.tin[1]["id"])])
        self.assertEqual(len(self.m.kho.ds_ca()), 2)
        tt = self.m.nv.trang_thai_bot()
        self.assertTrue(tt["doc_nhom"])
        self.assertEqual(tt["bot_ma_tu_nhan"], BOT[1])

    def test_loi_hop_thu(self):
        self.m.kho.luu_cai_dat({"nhom_conv": 5})

        def hong(*a):
            raise RuntimeError("x")
        self.cong.tin_moi = hong
        self.assertEqual(self.doc.nhip(), 30)
        self.assertIn("Không đọc được", self.m.nv.trang_thai_bot()["nhom_loi"])


if __name__ == "__main__":
    unittest.main()
