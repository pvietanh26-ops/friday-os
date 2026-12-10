import asyncio
import unittest
from pathlib import Path

from tests._tai import CONN, LUYEN, TK, MoiTruong, mod, ts

kho_mod = mod("kho")


def chay(coro):
    return asyncio.run(coro)


class TestNghiepVu(unittest.TestCase):
    def setUp(self):
        self.mt = MoiTruong(now=ts(2026, 11, 26, 10))
        self.nv, self.cong = self.mt.nv, self.mt.cong
        now = self.mt.dong.t
        self.cong.them_chat(1, "c1", "Anh Hùng", last_at=now - 3600)
        self.cong.them_chat(2, "c2", "Chị Lan", last_at=now - 30 * 3600, last_sender_type="human")
        self.cong.them_chat(3, LUYEN, "Anh Luyện")                                  # chat anh Luyện
        self.cong.them_chat(4, "g1", "Nhóm Mazda", chat_type="group")              # nhóm
        self.cong.them_chat(5, "x1", "Nick khác", tk="zalo_personal:nick-khac")     # nick khác

    def tearDown(self):
        self.mt.don()

    # ---- phạm vi ----
    def test_danh_sach_chi_gom_chat_rieng_cua_nick_dat_tru_anh_luyen(self):
        ds = self.nv.ds_khach()
        self.assertEqual(sorted(x["id"] for x in ds["ds"]), [1, 2])
        for cid in (3, 4, 5, 999, "abc", None):
            with self.assertRaises(kho_mod.KhongThay):
                self.nv.chat(cid)

    def test_khach_an_khong_xem_khong_gui(self):
        self.nv.an_khach(1, True)
        self.assertEqual([x["id"] for x in self.nv.ds_khach()["ds"]], [2])
        self.assertEqual([x["id"] for x in self.nv.ds_khach("an")["ds"]], [1])
        with self.assertRaises(kho_mod.KhongThay):
            chay(self.nv.gui(1, "req-0000001", "chào", "tay"))
        self.nv.an_khach(1, False)
        self.assertEqual(len(self.nv.ds_khach()["ds"]), 2)

    # ---- hồ sơ ----
    def test_luu_khach_kiem_gia_tri_va_dien_san(self):
        self.mt.kho.luu_cai_dat({"gia_ban": 800000})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.luu_khach(1, {"vin": "ABC"})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.luu_khach(1, {"dong_xe": "Toyota"})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.luu_khach(1, {"nam_xe": 1990})
        kq = self.nv.luu_khach(1, {"dong_xe": "CX-5", "nam_xe": "2018", "vin": "jm7 bn327101234567"})
        self.assertEqual(kq["khach"]["vin"], "JM7BN327101234567")
        self.assertEqual(kq["giai_doan"], "cho_usb")
        kq = self.nv.luu_khach(1, {"ket_qua": "da_cai"})
        self.assertEqual(kq["khach"]["ngay_cai"], "2026-11-26")
        self.assertEqual(kq["khach"]["so_tien"], 800000)
        kq = self.nv.luu_khach(1, {"da_thu": True})
        self.assertEqual(kq["khach"]["ngay_thu"], "2026-11-26")
        self.assertEqual(kq["giai_doan"], "da_thu")

    def test_tu_dien_khong_ghi_de_o_sua_tay(self):
        now = self.mt.dong.t
        self.nv.luu_khach(1, {"dong_xe": "Mazda 3"})          # anh Đạt sửa tay
        self.cong.them_tin(1, "xe em cx5 2018, VIN JM7BN327101234567 ạ", luc=now - 3000)
        chay(self.nv.vong_nen())
        k = self.mt.kho.khach_theo_chat(TK, "c1")
        self.assertEqual(k["dong_xe"], "Mazda 3", "ô sửa tay không bị máy ghi đè")
        self.assertEqual(k["nam_xe"], 2018)
        self.assertEqual(k["vin"], "JM7BN327101234567")
        self.assertIn("vin", k["tu_dong"])
        # Tin cũ đã quét: vòng sau không đọc lại.
        self.assertGreater(k["quet_den"], 0)

    def test_usb_chi_tien_khong_lui(self):
        now = self.mt.dong.t
        self.cong.them_tin(1, "em có usb rồi ạ", luc=now - 3000)
        chay(self.nv.vong_nen())
        self.cong.them_tin(1, "mai em đi mua usb", luc=now - 2000)
        chay(self.nv.vong_nen())
        self.assertEqual(self.mt.kho.khach_theo_chat(TK, "c1")["usb"], "san_sang")

    # ---- chế độ nháp, tự soạn ----
    def test_vong_nen_chuyen_chat_ai_sang_nhap_va_soan_mot_nhap(self):
        self.mt.kho.luu_cai_dat({"ai_tu_tra_loi": False})
        now = self.mt.dong.t
        self.cong.conv[1]["mode"] = "ai"
        self.cong.conv[3]["mode"] = "ai"                     # chat anh Luyện: không đụng
        self.cong.them_tin(1, "bác ơi cài cho cx5 được không", luc=now - 120)
        self.cong.conv[1]["last_message_at"] = now - 120
        kq = chay(self.nv.vong_nen())
        self.assertIn(("dat_che_do", 1, "draft"), self.cong.goi)
        self.assertNotIn(("dat_che_do", 3, "draft"), self.cong.goi)
        self.assertEqual(kq["tu_soan"], 1)
        self.assertIn(("ai_soan", 1, ""), self.cong.goi)
        # Vòng sau: đã soạn cho tin này rồi, không soạn lại.
        chay(self.nv.vong_nen())
        self.assertEqual(sum(1 for g in self.cong.goi if g[0] == "ai_soan"), 1)

    def test_khong_soan_khi_khach_vua_nhan_hoac_tin_qua_cu_hoac_tat(self):
        self.mt.kho.luu_cai_dat({"ai_tu_tra_loi": False})
        now = self.mt.dong.t
        self.cong.them_tin(1, "alo", luc=now - 5)
        self.cong.conv[1]["last_message_at"] = now - 5        # khách đang gõ tiếp
        chay(self.nv.vong_nen())
        self.cong.conv[1]["last_message_at"] = now - 7 * 3600  # tin quá cũ
        chay(self.nv.vong_nen())
        self.mt.kho.luu_cai_dat({"tu_soan": False})
        self.cong.conv[1]["last_message_at"] = now - 120
        chay(self.nv.vong_nen())
        self.assertFalse(any(g[0] == "ai_soan" for g in self.cong.goi))

    def test_tran_nhap_moi_gio(self):
        now = self.mt.dong.t
        self.mt.kho.luu_cai_dat({"tran_nhap_moi_gio": 1, "ai_tu_tra_loi": False})
        for cid in (1, 6):
            if cid == 6:
                self.cong.them_chat(6, "c6", "Anh Nam", last_at=now - 100)
            self.cong.them_tin(cid, "alo bác", luc=now - 100)
            self.cong.conv[cid]["last_message_at"] = now - 100
        chay(self.nv.vong_nen())
        chay(self.nv.vong_nen())
        self.assertEqual(sum(1 for g in self.cong.goi if g[0] == "ai_soan"), 1)

    # ---- chế độ bot tự trả lời (mặc định, anh chốt 27/11/2026) ----
    def test_mac_dinh_bot_tu_tra_loi(self):
        self.assertTrue(self.mt.kho.cai_dat()["ai_tu_tra_loi"])

    def test_bot_tu_tra_loi_khong_doi_che_do_khong_tu_soan(self):
        now = self.mt.dong.t
        self.cong.conv[1]["mode"] = "ai"
        self.cong.them_tin(1, "bác ơi cx5 2018 cài được không", luc=now - 120)
        self.cong.conv[1]["last_message_at"] = now - 120
        kq = asyncio.run(self.nv.vong_nen())
        self.assertEqual(self.cong.conv[1]["mode"], "ai", "không được chuyển chat sang nháp: bot đang tự trả lời")
        self.assertFalse(any(g[0] in ("dat_che_do", "ai_soan") for g in self.cong.goi))
        self.assertEqual((kq["chuyen_nhap"], kq["tu_soan"]), (0, 0))
        self.assertEqual(self.mt.kho.khach_theo_chat(TK, "c1")["dong_xe"], "CX-5", "vẫn tự điền hồ sơ")

    def test_bot_tu_tra_loi_hook_van_goi_y_khong_doi_che_do(self):
        self.nv.luu_khach(1, {"dong_xe": "CX-5", "nam_xe": 2018})
        self.cong.conv[1]["mode"] = "ai"
        s = self.nv.goi_y("zalo_personal", CONN, "c1", "private", False)
        self.assertIn("xin khách mã VIN", s)
        self.assertEqual(self.cong.conv[1]["mode"], "ai")

    def test_doi_che_do_mot_chat(self):
        self.assertEqual(self.nv.dat_che_do(1, "human")["che_do"], "human")
        self.assertEqual(self.cong.conv[1]["mode"], "human")
        self.nv.dat_che_do(1, "ai")
        self.assertEqual(self.cong.conv[1]["mode"], "ai")
        self.assertTrue(self.nv.chat(1)["tu_tra_loi"])
        for sai in ("draft", "closed", ""):
            with self.assertRaises(kho_mod.LoiKho):
                self.nv.dat_che_do(1, sai)
        for cid in (3, 5):          # chat anh Luyện, nick khác
            with self.assertRaises(kho_mod.KhongThay):
                self.nv.dat_che_do(cid, "human")

    # ---- gửi ----
    def test_gui_bam_dup_khong_gui_hai_lan(self):
        kq1 = chay(self.nv.gui(1, "req-aaaaaaaa", "Dạ em chào anh", "nhap"))
        kq2 = chay(self.nv.gui(1, "req-aaaaaaaa", "Dạ em chào anh", "nhap"))
        self.assertTrue(kq1["ok"])
        self.assertTrue(kq2.get("trung"))
        self.assertEqual(sum(1 for g in self.cong.goi if g[0] == "gui_nhap"), 1)

    def test_gui_kiem_dau_vao(self):
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.gui(1, "req-bbbbbbbb", "  ", "tay"))
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.gui(1, "req-bbbbbbbc", "x" * 2001, "tay"))
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.gui(1, "req-bbbbbbbd", "hi", "tu_dong"))
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.gui(1, "ngan", "hi", "tay"))
        self.cong.loi_gui = "mất kết nối"
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.gui(1, "req-bbbbbbbe", "hi", "tay"))
        self.assertTrue(self.mt.kho.ket_qua_req("req-bbbbbbbe").startswith("loi"))

    def test_gui_nhac_usb_ghi_lan_nhac(self):
        chay(self.nv.gui(1, "req-cccccccc", "Anh nhớ chuẩn bị USB nhé", "nhap", nhac_usb=True))
        k = self.mt.kho.khach_theo_chat(TK, "c1")
        self.assertEqual(k["so_lan_nhac"], 1)
        self.assertEqual(k["lan_nhac_cuoi"], self.mt.dong.t)

    def test_soan_nhac_usb_dung_chi_dan(self):
        chay(self.nv.soan(1, "nhac_usb"))
        g = [x for x in self.cong.goi if x[0] == "ai_soan"][-1]
        self.assertIn("USB", g[2])
        self.cong.conv[2]["bot_id"] = ""
        with self.assertRaises(kho_mod.LoiKho):
            chay(self.nv.soan(2))

    def test_media_chi_trong_thu_muc_va_gui_dung_kieu(self):
        tam = self.mt.goc / "video.mp4"
        tam.write_bytes(b"0" * 1000)
        m = self.nv.them_media("Feedback CX5.mp4", tam)
        self.assertEqual(m["loai"], "video")
        chay(self.nv.gui_media(1, "req-dddddddd", m["id"]))
        g = [x for x in self.cong.goi if x[0] == "gui_tep"][-1]
        self.assertEqual((g[1], g[3]), ("c1", False))
        # Bản ghi trỏ ra ngoài thư mục media: từ chối.
        mid = self.mt.kho.them_media("anh", "x", "../crm.sqlite3")
        with self.assertRaises(kho_mod.KhongThay):
            chay(self.nv.gui_media(1, "req-eeeeeeee", mid))
        bad = self.mt.goc / "a.exe"
        bad.write_bytes(b"0")
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.them_media("a.exe", bad)

    def test_nhap_cu_khi_da_co_tra_loi_moi_hon(self):
        now = self.mt.dong.t
        self.cong.them_tin(1, "alo", luc=now - 300)
        self.cong.conv[1]["metadata"] = {"draft": {"text": "Dạ", "ts": now - 200, "for_message_id": 1}}
        self.assertFalse(self.nv.chat(1)["nhap"]["cu"])
        self.cong.them_tin(1, "anh đợi em chút", ai="human", luc=now - 100)
        self.assertTrue(self.nv.chat(1)["nhap"]["cu"])

    def test_tin_ra_khong_lo_duong_dan_may_chu(self):
        self.cong.them_tin(1, "file ở /opt/friday-os/server/plugin-data/x.mp4 nhé", luc=1)
        tin = self.nv.chat(1)["tin"]
        self.assertNotIn("/opt/", tin[-1]["chu"])

    # ---- hook ----
    def test_goi_y_chi_cho_chat_khach_cua_nick_dat(self):
        self.mt.kho.luu_cai_dat({"ai_tu_tra_loi": False})
        self.nv.luu_khach(1, {"dong_xe": "CX-5", "nam_xe": 2018})
        self.cong.conv[1]["mode"] = "ai"
        s = self.nv.goi_y("zalo_personal", CONN, "c1", "private", False)
        self.assertIn("xin khách mã VIN", s)
        self.assertEqual(self.cong.conv[1]["mode"], "draft", "hook chuyển sang chế độ nháp trước")
        self.assertIsNone(self.nv.goi_y("zalo_personal", CONN, LUYEN, "private", False))
        self.assertIsNone(self.nv.goi_y("zalo_personal", "nick-khac", "x1", "private", False))
        self.assertIsNone(self.nv.goi_y("zalo_personal", CONN, "c1", "private", True))
        self.assertIsNone(self.nv.goi_y("telegram", CONN, "c1", "private", False))


class TestKhachThemTay(unittest.TestCase):
    """Khách đã chốt ghi tay (trước khi nối Zalo), anh chốt 27/11/2026."""

    def setUp(self):
        self.mt = MoiTruong(now=ts(2026, 11, 27, 10))
        self.nv, self.cong = self.mt.nv, self.mt.cong
        self.cong.them_chat(1, "c1", "Anh Hùng")

    def tearDown(self):
        self.mt.don()

    def test_them_hien_trong_danh_sach_va_tinh_doanh_thu(self):
        d = self.nv.them_khach({"ten": "Anh Minh CX-5", "sdt": "0912 345 678", "dong_xe": "CX-5", "nam_xe": "2018",
                                "ket_qua": "da_cai", "ngay_cai": "2026-11-10", "so_tien": "800.000", "da_thu": True,
                                "ngay_thu": "2026-11-10"})
        self.assertTrue(d["tay"])
        self.assertTrue(str(d["id"]).startswith("t-"))
        self.assertEqual(d["khach"]["sdt"], "0912345678")
        ds = self.nv.ds_khach()
        self.assertIn(d["id"], [x["id"] for x in ds["ds"]])
        self.assertEqual(self.nv.ds_khach("da_thu")["ds"][0]["ten"], "Anh Minh CX-5")
        self.assertEqual(self.nv.ds_khach(q="0912345")["ds"][0]["id"], d["id"])
        dt = self.nv.doanh_thu("tu_chon", "2026-11-01", "2026-11-30")
        self.assertEqual((dt["doanh_thu"], dt["so_ca_thanh_cong"]), (800000, 1))
        self.assertEqual(dt["doi_chieu"]["ca_khong_ma"], [], "khách cũ không có mã thì không báo thiếu mã")
        self.assertEqual(self.nv.doanh_thu("hom_nay")["doanh_thu"], 0, "tính theo ngày thu thật, không phải ngày nhập")

    def test_sua_ho_so_va_ten(self):
        d = self.nv.them_khach({"ten": "Anh A"})
        kq = self.nv.luu_khach(d["id"], {"ten": "Anh An", "vin": "JM7BN327101234567"})
        self.assertEqual((kq["khach"]["ten"], kq["khach"]["vin"]), ("Anh An", "JM7BN327101234567"))
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.luu_khach(d["id"], {"ten": "  "})

    def test_khong_gui_khong_soan_khong_doi_che_do(self):
        d = self.nv.them_khach({"ten": "Anh B"})
        for coro in (self.nv.gui(d["id"], "req-tay00001", "hi", "tay"), self.nv.soan(d["id"]),
                     self.nv.bo_nhap(d["id"]), self.nv.gui_media(d["id"], "req-tay00002", 1)):
            with self.assertRaises(kho_mod.LoiKho):
                asyncio.run(coro)
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.dat_che_do(d["id"], "human")
        self.assertFalse(any(g[0] in ("gui_tay", "gui_nhap", "ai_soan", "gui_tep") for g in self.cong.goi))

    def test_du_lieu_sai_khong_de_lai_ho_so_rong(self):
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.them_khach({"ten": ""})
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.them_khach({"ten": "Anh C", "sdt": "abc"})
        self.assertEqual([k for k in self.mt.kho.ds_khach(TK) if k["chat"].startswith("tay:")], [])

    def test_khong_xem_duoc_khach_tay_cua_nick_khac(self):
        k = self.mt.kho.them_khach_tay("zalo_personal:nick-khac", "Khách nick khác")
        for cid in (f"t-{k['id']}", "t-999", "t-abc", "t-"):
            with self.assertRaises(kho_mod.KhongThay):
                self.nv.chat(cid)

    def test_an_khach_tay(self):
        d = self.nv.them_khach({"ten": "Anh D"})
        self.nv.an_khach(d["id"], True)
        self.assertNotIn(d["id"], [x["id"] for x in self.nv.ds_khach()["ds"]])
        self.assertIn(d["id"], [x["id"] for x in self.nv.ds_khach("an")["ds"]])

    def test_nang_cap_kho_cu_them_cot_sdt(self):
        import sqlite3
        duong = self.mt.goc / "cu.sqlite3"
        db = sqlite3.connect(str(duong))
        db.execute("CREATE TABLE khach (id INTEGER PRIMARY KEY AUTOINCREMENT, tk TEXT NOT NULL, chat TEXT NOT NULL,"
                   " conv_id INTEGER NOT NULL DEFAULT 0, ten TEXT NOT NULL DEFAULT '', dong_xe TEXT NOT NULL DEFAULT '',"
                   " nam_xe INTEGER, vin TEXT NOT NULL DEFAULT '', usb TEXT NOT NULL DEFAULT 'chua',"
                   " ket_qua TEXT NOT NULL DEFAULT 'dang_lam', so_tien INTEGER, da_thu INTEGER NOT NULL DEFAULT 0,"
                   " ngay_thu TEXT NOT NULL DEFAULT '', ngay_cai TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '',"
                   " an INTEGER NOT NULL DEFAULT 0, lan_nhac_cuoi REAL, so_lan_nhac INTEGER NOT NULL DEFAULT 0,"
                   " tay TEXT NOT NULL DEFAULT '[]', tu_dong TEXT NOT NULL DEFAULT '[]', quet_den INTEGER NOT NULL DEFAULT 0,"
                   " ai_da_soan_cho INTEGER NOT NULL DEFAULT 0, tao_luc REAL NOT NULL, cap_nhat_luc REAL NOT NULL, UNIQUE(tk, chat))")
        db.execute("INSERT INTO khach(tk, chat, tao_luc, cap_nhat_luc) VALUES('x', 'y', 1, 1)")
        db.commit(); db.close()
        k2 = kho_mod.Kho(duong)
        self.assertEqual(k2.khach_theo_chat("x", "y")["sdt"], "")
        k2.dong()


class TestXinMa(unittest.TestCase):
    """Đủ tên, SĐT, VIN, đời xe thì nick nhắn bot mã, nhận mã, nhắn nhóm (anh chốt 10/12/2026)."""

    VIN1, VIN2 = "JM7BN327101234567", "JM7KF4W7A00123456"

    def setUp(self):
        self.mt = MoiTruong(now=ts(2026, 12, 10, 10))
        self.nv, self.cong, self.kho = self.mt.nv, self.mt.cong, self.mt.kho
        self.kho.luu_cai_dat({"bot_ma_chat": "botma", "nhom_nhan_ma": "nhom1", "mau_xin_ma": "VIN {vin}"})
        self.cong.them_chat(50, "botma", "Bot mã", last_sender_type="human")
        self.cong.them_chat(51, "nhom1", "Nhóm mã", chat_type="group")
        self.cong.them_chat(1, "c1", "Anh Hùng")
        self.cong.them_chat(2, "c2", "Chị Lan")

    def tearDown(self):
        self.mt.don()

    def chay(self):
        return asyncio.run(self.nv.vong_nen())

    def gui(self, chat=None):
        return [g for g in self.cong.goi if g[0] == "gui_zalo" and (chat is None or g[1] == chat)]

    def khach(self, chat):
        return self.kho.khach_theo_chat(TK, chat)

    def du(self, cid, vin, sdt="0912 345 678"):
        self.cong.them_tin(cid, f"Xe em CX5 2018, VIN {vin}, sđt {sdt}", luc=self.mt.dong.t - 100)

    def tra(self, text):
        self.cong.them_tin(50, text, ai="customer", luc=self.mt.dong.t)

    def test_thieu_sdt_khong_xin(self):
        self.cong.them_tin(1, f"Xe em CX5 2018, VIN {self.VIN1}", luc=self.mt.dong.t - 100)
        self.chay()
        self.assertEqual(self.gui(), [])
        self.assertIn("xin số điện thoại", self.nv.goi_y("zalo_personal", CONN, "c1", "private", False))

    def test_du_thong_tin_xin_roi_nhan_ma_nhan_nhom(self):
        self.du(1, self.VIN1)
        self.chay()
        self.assertEqual(self.khach("c1")["sdt"], "0912345678")
        self.assertEqual(self.gui("botma"), [("gui_zalo", "botma", "VIN " + self.VIN1, False)])
        self.assertEqual(self.khach("c1")["ma_tt"], "dang_xin")
        self.tra("Mã: ABC-123-XYZ")
        self.chay()
        k = self.khach("c1")
        self.assertEqual((k["ma_tt"], k["ma"], k["ma_nhom"]), ("co_ma", "Mã: ABC-123-XYZ", 1))
        tin_nhom = self.gui("nhom1")
        self.assertEqual(len(tin_nhom), 1)
        self.assertIn("Anh Hùng", tin_nhom[0][2])
        self.assertIn("Mã: ABC-123-XYZ", tin_nhom[0][2])
        self.assertTrue(tin_nhom[0][3], "nhắn nhóm")
        self.assertNotIn("botma", [x["id"] for x in self.nv.ds_khach()["ds"]], "chat bot mã không phải khách")
        self.assertNotIn(50, [x["id"] for x in self.nv.ds_khach()["ds"]])

    def test_moi_lan_mot_vin(self):
        self.du(1, self.VIN1)
        self.du(2, self.VIN2, "0987654321")
        self.chay()
        self.chay()
        self.assertEqual(len(self.gui("botma")), 1, "chưa có trả lời thì không gửi VIN thứ hai")
        self.tra("MA1")
        self.chay()
        self.chay()
        self.assertEqual(len(self.gui("botma")), 2)
        self.tra("MA2")
        self.chay()
        self.assertEqual((self.khach("c1")["ma"], self.khach("c2")["ma"]), ("MA1", "MA2"), "mã gắn đúng khách")

    def test_trung_vin_dung_lai_ma(self):
        self.du(1, self.VIN1)
        self.chay()
        self.tra("MA1")
        self.chay()
        self.du(2, self.VIN1, "0987654321")
        self.chay()
        self.assertEqual(len(self.gui("botma")), 1, "VIN trùng: không xin lại")
        self.assertEqual((self.khach("c2")["ma"], self.khach("c2")["ma_tt"]), ("MA1", "co_ma"))

    def test_het_gio_khong_tu_gui_lai_va_xin_lai(self):
        self.du(1, self.VIN1)
        self.chay()
        self.mt.dong.t += 200
        self.chay()
        self.assertEqual(self.khach("c1")["ma_tt"], "het_gio")
        self.chay()
        self.assertEqual(len(self.gui("botma")), 1, "hết giờ: không tự gửi lại")
        self.nv.xin_lai(1)
        self.chay()
        self.assertEqual(len(self.gui("botma")), 2)
        with self.assertRaises(kho_mod.LoiKho):
            self.nv.xin_lai(1)          # đang xin

    def test_gui_loi_khong_thu_lai(self):
        self.cong.loi_gui = "mất kết nối"
        self.du(1, self.VIN1)
        self.chay()
        self.chay()
        self.assertEqual(self.khach("c1")["ma_tt"], "loi")
        self.assertIn("mất kết nối", self.khach("c1")["ma_loi"])
        self.assertEqual(len(self.gui("botma")), 1)

    def test_tran_moi_ngay(self):
        self.kho.luu_cai_dat({"tran_ma_moi_ngay": 1})
        self.du(1, self.VIN1)
        self.du(2, self.VIN2, "0987654321")
        self.chay()
        self.tra("MA1")
        self.chay()
        self.chay()
        self.assertEqual(len(self.gui("botma")), 1, "quá trần mỗi ngày thì chờ hôm sau")
        self.mt.dong.t += 86400
        self.chay()
        self.assertEqual(len(self.gui("botma")), 2)

    def test_chua_chon_bot_ma_hoac_tat_tu_dong(self):
        self.kho.luu_cai_dat({"xin_ma_tu_dong": False})
        self.du(1, self.VIN1)
        self.chay()
        self.kho.luu_cai_dat({"xin_ma_tu_dong": True, "bot_ma_chat": ""})
        self.chay()
        self.assertEqual(self.gui(), [])

    def test_khach_them_tay_cung_duoc_xin_ma(self):
        d = self.nv.them_khach({"ten": "Anh Minh", "sdt": "0901234567", "vin": self.VIN2, "dong_xe": "Mazda 3",
                                "nam_xe": "2016", "ket_qua": "dang_lam"})
        self.chay()
        self.assertEqual(self.gui("botma")[0][2], "VIN " + self.VIN2)
        self.tra("MA9")
        self.chay()
        self.assertEqual(self.nv.chat(d["id"])["khach"]["ma"], "MA9")

    def test_moi_bat_bot_ma_khong_xin_cho_khach_cu(self):
        self.kho.luu_cai_dat({"xin_ma_tu_luc": self.mt.dong.t + 10})     # bật bot mã SAU khi khách đã đủ thông tin
        self.du(1, self.VIN1)
        self.chay()
        self.assertEqual(self.gui("botma"), [], "khách cũ không bị xin hàng loạt")
        self.nv.xin_lai(1)                                                # anh Đạt bấm "Xin mã"
        self.mt.dong.t += 20
        self.nv.xin_lai(1)
        self.chay()
        self.assertEqual(len(self.gui("botma")), 1)

    def test_chan_bot_o_chat_noi_bo(self):
        self.assertEqual(self.nv.chan_bot_noi_bo(), ["bot_x", "bot_x"])
        self.assertIn(("chan_bot", "botma", False), self.cong.goi)
        self.assertIn(("chan_bot", "nhom1", True), self.cong.goi)


class TestDoiSoatDoanhThu(unittest.TestCase):
    def setUp(self):
        self.mt = MoiTruong(now=ts(2026, 11, 26, 23))
        self.nv, self.cong = self.mt.nv, self.mt.cong
        self.cong.them_chat(1, "c1", "Anh Hùng")
        self.cong.them_chat(2, "c2", "Chị Lan")
        self.cong.them_chat(3, LUYEN, "Anh Luyện", last_sender_type="human")
        self.nv.luu_khach(1, {"vin": "JM7BN327101234567"})
        self.nv.luu_khach(2, {"vin": "JM7KF4W7A00123456"})

    def tearDown(self):
        self.mt.don()

    def test_doi_soat_theo_gio_vn_chi_tin_anh_dat_bo_trung(self):
        c = self.cong
        # 23:59 ngày 25 (giờ VN) thuộc ngày 25; 00:30 ngày 26 thuộc ngày 26 dù UTC vẫn là ngày 25.
        c.them_tin(3, "JM7BN327101234567", ai="human", luc=ts(2026, 11, 25, 23, 59), ext="m0")
        c.them_tin(3, "anh làm giúp em JM7BN327101234567", ai="human", luc=ts(2026, 11, 26, 0, 30), ext="m1")
        c.them_tin(3, "mã đây em JM7XX327101299999", ai="customer", luc=ts(2026, 11, 26, 0, 40), ext="m2")  # của anh Luyện
        c.them_tin(3, "[Zalo: gửi image]", ai="human", luc=ts(2026, 11, 26, 9), loai="image", ext="m3")
        # Lịch sử Zalo có lại tin m1 (trùng) và một tin kho bị sót (m4).
        c.lich_su_zalo = [
            {"sender_type": "human", "text": "anh làm giúp em JM7BN327101234567", "created_at": ts(2026, 11, 26, 0, 30),
             "external_message_id": "m1", "message_type": "text"},
            {"sender_type": "human", "text": "JM7KF4W7A00123456", "created_at": ts(2026, 11, 26, 15),
             "external_message_id": "m4", "message_type": "text"},
        ]
        kq = asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        self.assertEqual(kq["so_ma_moi"], 2)
        self.assertEqual(kq["so_anh"], 1)
        self.assertFalse(kq["co_the_thieu"])
        ma = {m["ma"]: m for m in self.mt.kho.ds_ma("2026-11-26", "2026-11-26")}
        self.assertEqual(set(ma), {"JM7BN327101234567", "JM7KF4W7A00123456"})
        self.assertTrue(all(m["khach_id"] for m in ma.values()), "mã trùng VIN khách thì tự ghép")
        # Chạy lại: không đếm trùng.
        kq2 = asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        self.assertEqual(kq2["so_ma_moi"], 0)

    def test_zalo_bao_thieu_tin_thi_danh_dau(self):
        self.cong.lich_su_du = False
        kq = asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        self.assertTrue(kq["co_the_thieu"])
        dt = self.nv.doanh_thu("hom_nay")
        self.assertEqual(dt["ngay_co_the_thieu"], ["2026-11-26"])

    def test_khoa_chay_doi_soat(self):
        self.assertTrue(self.mt.kho.nhan_doi_soat("2026-11-26"))
        kq = asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        self.assertTrue(kq.get("dang_chay"))
        with self.assertRaises(kho_mod.LoiKho):
            asyncio.run(self.nv.doi_soat_ngay("2026-12-01"))       # ngày tương lai

    def test_khong_con_tu_doi_soat_anh_luyen(self):
        # Anh tự tạo mã từ 10/12/2026: vòng nền không đối soát chat anh Luyện nữa.
        self.cong.them_tin(3, "JM7BN327101234567", ai="human", luc=ts(2026, 11, 26, 10), ext="a1")
        asyncio.run(self.nv.vong_nen())
        self.assertFalse(any(g[0] == "lich_su" for g in self.cong.goi))

    def test_doanh_thu_loi_nhuan(self):
        c = self.cong
        c.them_tin(3, "JM7BN327101234567", ai="human", luc=ts(2026, 11, 26, 10), ext="a1")
        c.them_tin(3, "JM7BN327101234567 gửi lại", ai="human", luc=ts(2026, 11, 26, 11), ext="a2")
        c.them_tin(3, "JM7KF4W7A00123456", ai="human", luc=ts(2026, 11, 26, 12), ext="a3")
        asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        self.nv.luu_khach(1, {"ket_qua": "da_cai", "so_tien": 800000, "da_thu": True})
        d = self.nv.doanh_thu("hom_nay")
        self.assertEqual((d["so_ca_thanh_cong"], d["doanh_thu"], d["so_ma"]), (1, 800000, 2))
        self.assertIsNone(d["chi_phi"], "chưa có giá mã thì không đoán chi phí")
        self.assertIsNone(d["loi_nhuan"])
        self.mt.kho.luu_cai_dat({"gia_moi_ma": 300000})
        d = self.nv.doanh_thu("hom_nay")
        self.assertEqual((d["chi_phi"], d["loi_nhuan"]), (600000, 200000))
        self.mt.kho.luu_cai_dat({"tinh_phi_theo": "moi_lan_gui"})
        self.assertEqual(self.nv.doanh_thu("hom_nay")["so_ma"], 3)
        # Đối chiếu: ca của chị Lan có mã nhưng chưa cài; không có mã lạ.
        dc = d["doi_chieu"]
        self.assertEqual(len(dc["khop"]), 2)
        self.assertEqual(dc["chua_khop"], [])
        self.assertEqual(dc["ca_khong_ma"], [])

    def test_ghep_ma_tay(self):
        self.cong.them_tin(3, "JM7ZZ327101200000", ai="human", luc=ts(2026, 11, 26, 10), ext="a1")
        asyncio.run(self.nv.doi_soat_ngay("2026-11-26"))
        ma = self.mt.kho.ds_ma()[0]
        self.assertIsNone(ma["khach_id"])
        self.nv.ghep_ma(ma["id"], 2)
        self.assertEqual(self.mt.kho.ds_ma()[0]["ghep_tay"], 1)
        with self.assertRaises(kho_mod.KhongThay):
            self.nv.ghep_ma(ma["id"], 3)         # chat anh Luyện không phải khách


if __name__ == "__main__":
    unittest.main()
