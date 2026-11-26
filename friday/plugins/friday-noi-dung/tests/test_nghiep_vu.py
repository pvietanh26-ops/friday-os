import asyncio
import json
import unittest
from datetime import timedelta

from tests._tai import BAI_DAT, Dong, FacebookGia, NaoTam, bay_gio, mod, tham

nv_mod = mod("nghiep_vu")
kho = mod("kho")
lich = mod("lich")

chay = asyncio.run
FILE = "noi-dung/2026-11-27/TM-20261127.md"


class Co(unittest.TestCase):
    def setUp(self):
        self.nao = NaoTam()
        self.fb = FacebookGia()
        self.dong = Dong(bay_gio(h=9))
        self.nv = nv_mod.NghiepVu(self.nao.goc, self.nao.du_lieu, fb=self.fb, now_fn=self.dong)

    def tearDown(self):
        self.nao.don()

    def them(self, **kw):
        a = {"file": FILE, "cham": tham()}
        a.update(kw)
        return self.nv.them(a)


class TestThem(Co):
    def test_them_tu_file(self):
        kq = self.them()
        self.assertEqual(kq["trang_thai"], "cho_duyet")
        self.assertEqual(kq["tu_duyet"], "tự duyệt đang tắt")
        it = self.nv.kho.doc("TM-20261127")
        self.assertEqual(it["trang"], "TM")
        self.assertEqual(it["tieu_de"], "Bán được chưa chắc đã thu được")
        self.assertEqual(it["anh"], "noi-dung/2026-11-27/TM-20261127.png")
        self.assertEqual(it["ngay_dang_du_kien"], "2026-11-27")
        self.assertTrue(it["noi_dung"].startswith("Cuối tháng"))
        self.assertNotIn("Không đăng phần này", it["noi_dung"])
        self.assertEqual(it["cham"]["diem"], 90.0)
        self.assertEqual(it["loi_ma"], [])
        self.assertEqual(it["het_han"], lich.iso(self.dong() + timedelta(hours=72)))
        self.assertEqual(self.fb.goi, [])                   # thêm bài KHÔNG đụng Facebook

    def test_them_tu_noi_dung(self):
        kq = self.nv.them({"ma": "GG-1", "noi_dung": BAI_DAT + "\nLàm giàu nhanh.", "cham": tham()})
        self.assertEqual(kq["loi_nang"], 1)
        self.assertEqual(self.nv.kho.doc("GG-1")["trang"], "GG")

    def test_them_sai(self):
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"ma": "../x", "noi_dung": "a"})
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"ma": "XX-1", "noi_dung": BAI_DAT})            # trang không có trong DNA
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"ma": "TM-2"})                                   # không nội dung
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"file": "../../etc/hosts"})                      # ngoài não
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"ma": "TM-3", "noi_dung": BAI_DAT, "san_pham": "khong-co"})
        with self.assertRaises(kho.LoiKho):
            self.nv.them({"ma": "TM-4", "noi_dung": BAI_DAT, "loai": "la"})

    def test_cham_sai_khuon_coi_nhu_chua_cham(self):
        self.them(cham="không phải json")
        self.assertEqual(self.nv.kho.doc("TM-20261127")["cham"], {})
        self.them(cham=json.dumps(tham(diem="x")))
        self.assertFalse(self.nv.kho.doc("TM-20261127")["cham"]["pass"])

    def test_nop_ban_moi(self):
        self.them()
        self.nv.tra_ve_sua("TM-20261127", "sai giọng", "mở bài sáo")
        kq = self.them()
        it = self.nv.kho.doc("TM-20261127")
        self.assertEqual(kq["trang_thai"], "cho_duyet")
        self.assertEqual(it["phien_ban"], 2)
        self.assertEqual(it["ly_do"], "")
        self.assertEqual([x["viec"] for x in it["lich_su"]], ["vao_hop", "tra_ve_sua", "nhan_ban_moi"])


class TestTuDuyet(Co):
    def test_tu_duyet_bat(self):
        self.nv.luu_cai_dat({"tu_duyet": True, "nguong": 85})
        kq = self.them()
        self.assertEqual(kq["trang_thai"], "da_duyet")
        it = self.nv.kho.doc("TM-20261127")
        self.assertEqual(it["duyet_boi"], "tu-dong")
        self.assertEqual(it["gio_dang"], "2026-11-27T20:15:00+07:00")      # giờ của trang TM, ngày dự kiến
        nk = (self.nao.du_lieu / "nhat-ky.jsonl").read_text(encoding="utf-8")
        self.assertIn("tu_dong_duyet", nk)
        self.assertIn("doi_cai_dat", nk)
        self.assertEqual(self.fb.goi, [])                                   # việc nền mới gửi Facebook

    def test_tu_duyet_toi_da_moi_ngay(self):
        self.nv.luu_cai_dat({"tu_duyet": True, "nguong": 85})
        self.them()
        self.nv.them({"ma": "TM-B", "noi_dung": BAI_DAT, "ngay_dang_du_kien": "2026-11-27", "cham": tham()})
        self.assertEqual(self.nv.kho.doc("TM-B")["gio_dang"], "2026-11-28T20:15:00+07:00")

    def test_tu_duyet_khong_ap_khi_co_loi(self):
        self.nv.luu_cai_dat({"tu_duyet": True, "nguong": 85})
        self.assertEqual(self.nv.them({"ma": "TM-C", "noi_dung": BAI_DAT + " 😀", "cham": tham()})["trang_thai"], "cho_duyet")
        self.assertEqual(self.nv.them({"ma": "TM-D", "noi_dung": BAI_DAT, "cham": tham(diem=80)})["trang_thai"], "cho_duyet")
        for loai in ("tin-khach", "quang-cao", "don-hang"):
            kq = self.nv.them({"ma": "TM-" + loai, "noi_dung": "Chào anh chị", "loai": loai, "cham": tham(diem=100)})
            self.assertEqual(kq["trang_thai"], "cho_duyet", loai)


class TestDuyet(Co):
    def test_duyet_va_hen_gio(self):
        self.them()
        kq = chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))
        self.assertEqual(kq["trang_thai"], "da_hen_gio")
        it = self.nv.kho.doc("TM-20261127")
        self.assertEqual((it["fb_photo_id"], it["fb_trang_id"], it["duyet_boi"]), ("p1", "111", "anh"))
        self.assertEqual(self.fb.goi[0][0], "hen_gio")
        self.assertTrue(self.fb.goi[0][3].endswith("TM-20261127.png"))

    def test_duyet_khong_gio_thi_goi_y(self):
        self.them()
        chay(self.nv.duyet("TM-20261127"))
        self.assertEqual(self.nv.kho.doc("TM-20261127")["gio_dang"], "2026-11-27T20:15:00+07:00")

    def test_chan_gio_sai(self):
        self.them()
        for gio, chu in (("2026-11-26T09:05:00+07:00", "10 phút"), ("2027-02-01T20:00:00+07:00", "30 ngày"),
                         ("2026-11-27T23:30:00+07:00", "yên lặng"), ("hôm qua", "không đọc")):
            with self.assertRaises(kho.LoiKho) as e:
                chay(self.nv.duyet("TM-20261127", gio))
            self.assertIn(chu, str(e.exception))
        self.assertEqual(self.fb.goi, [])

    def test_loi_nang_can_xac_nhan(self):
        self.nv.them({"ma": "TM-N", "noi_dung": BAI_DAT + "\nCam kết thu nhập.", "cham": tham()})
        with self.assertRaises(kho.LoiKho):
            chay(self.nv.duyet("TM-N", "2026-11-27T20:15:00+07:00"))
        kq = chay(self.nv.duyet("TM-N", "2026-11-27T20:15:00+07:00", xac_nhan_loi_nang=True))
        self.assertEqual(kq["trang_thai"], "da_hen_gio")
        self.assertIn("đã xác nhận lỗi nặng", self.nv.kho.doc("TM-N")["lich_su"][-2]["ghi_chu"])

    def test_facebook_loi(self):
        self.fb.loi_hen = "(#200) thiếu quyền pages_manage_posts"
        self.them()
        kq = chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))
        self.assertEqual(kq["trang_thai"], "loi_dang")
        self.assertIn("pages_manage_posts", kq["loi_dang"])
        self.fb.loi_hen = ""
        self.assertEqual(chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))["trang_thai"], "da_hen_gio")

    def test_duyet_kem_sua(self):
        self.them()
        chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00", noi_dung=BAI_DAT + "\nThêm một câu."))
        it = self.nv.kho.doc("TM-20261127")
        self.assertTrue(it["noi_dung"].endswith("Thêm một câu."))
        self.assertTrue((self.nao.goc / "noi-dung/hop-duyet/goc/TM-20261127.md").is_file())

    def test_bo_hen(self):
        self.them()
        chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))
        kq = chay(self.nv.bo_hen("TM-20261127"))
        self.assertEqual(kq["trang_thai"], "cho_duyet")
        self.assertIn(("xoa", "111", "p1"), self.fb.goi)
        with self.assertRaises(kho.LoiKho):
            chay(self.nv.bo_hen("TM-20261127"))

    def test_khong_sua_loai_khi_da_giao_facebook(self):
        self.them()
        chay(self.nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))
        for f in (lambda: self.nv.sua("TM-20261127", "khác"),
                  lambda: self.nv.loai("TM-20261127", "khác", "không muốn"),
                  lambda: self.nv.tra_ve_sua("TM-20261127", "khác", "không muốn"),
                  lambda: self.them()):
            with self.assertRaises(kho.LoiKho):
                f()


class TestSuaLoai(Co):
    def test_sua(self):
        self.them()
        self.nv.sua("TM-20261127", BAI_DAT + "\nHọc phí 990.000đ.")
        it = self.nv.kho.doc("TM-20261127")
        self.assertTrue(it["anh_da_sua"])
        self.assertEqual(it["loi_ma"][0]["ma_loi"], "so_tien")          # sửa xong lớp mã kiểm lại
        self.assertEqual(it["lich_su"][-1]["viec"], "anh_sua")
        goc = (self.nao.goc / "noi-dung/hop-duyet/goc/TM-20261127.md").read_text(encoding="utf-8")
        self.assertEqual(goc, BAI_DAT)
        with self.assertRaises(kho.LoiKho):
            self.nv.sua("TM-20261127", "  ")

    def test_loai_bat_buoc_ly_do(self):
        self.them()
        for nhom, ly in (("", "abc"), ("sai giọng", ""), ("nhóm lạ", "abcdef")):
            with self.assertRaises(kho.LoiKho):
                self.nv.loai("TM-20261127", nhom, ly)
        kq = self.nv.loai("TM-20261127", "sai giọng", "giọng giảng đạo, chưa đúng tôi - bạn")
        self.assertEqual(kq["trang_thai"], "da_loai")
        it = self.nv.kho.doc("TM-20261127")
        self.assertEqual((it["nhom_ly_do"], it["lich_su"][-1]["viec"]), ("sai giọng", "loai"))

    def test_het_han(self):
        self.them()
        self.dong.t = bay_gio(h=9) + timedelta(hours=73)
        self.assertEqual(self.nv.quet_het_han(), 1)
        self.assertEqual(self.nv.kho.doc("TM-20261127")["trang_thai"], "het_han")
        self.assertEqual(chay(self.nv.duyet("TM-20261127", "2026-11-30T20:15:00+07:00"))["trang_thai"], "da_hen_gio")


class TestNen(Co):
    def test_vong_nen_day_du(self):
        self.nv.them({"ma": "TM-X", "noi_dung": BAI_DAT, "san_pham": "ban-do-khoi-nghiep", "cham": tham()})
        chay(self.nv.duyet("TM-X", "2026-11-26T20:15:00+07:00"))
        self.dong.t = bay_gio(h=20, mi=10)                       # chưa tới giờ
        self.assertEqual(chay(self.nv.mot_vong_nen())["da_len"], 0)
        self.dong.t = bay_gio(h=20, mi=20)                       # đã lên
        kq = chay(self.nv.mot_vong_nen())
        self.assertEqual((kq["da_len"], kq["binh_luan"]), (1, 1))
        it = self.nv.kho.doc("TM-X")
        self.assertEqual(it["trang_thai"], "da_dang")
        bl = [g for g in self.fb.goi if g[0] == "binh_luan"]
        self.assertEqual(len(bl), 1)
        self.assertIn("utm_campaign=tm-x", bl[0][2])
        self.assertTrue(bl[0][2].startswith("Đăng ký tại đây: https://bando.vietanhmentor.com"))
        self.dong.t = bay_gio(h=21, mi=20)                       # mốc 1h
        kq = chay(self.nv.mot_vong_nen())
        self.assertEqual((kq["binh_luan"], kq["so_lieu"]), (0, 1))   # không bình luận lần hai
        self.assertEqual(self.nv.kho.doc("TM-X")["so_lieu"]["1h"]["cam_xuc"], 12)
        self.assertEqual(chay(self.nv.mot_vong_nen())["so_lieu"], 0)

    def test_khong_binh_luan_khi_tat_hoac_sai_trang(self):
        self.nv.them({"ma": "TM-Y", "noi_dung": BAI_DAT, "san_pham": "opc-chuyen-sau", "cham": tham()})
        chay(self.nv.duyet("TM-Y", "2026-11-26T20:15:00+07:00"))
        self.dong.t = bay_gio(h=20, mi=30)
        self.assertEqual(chay(self.nv.mot_vong_nen())["binh_luan"], 0)

    def test_binh_luan_loi_thu_toi_da_3_lan(self):
        self.fb.loi_binh_luan = "lỗi mạng"
        self.nv.them({"ma": "TM-Z", "noi_dung": BAI_DAT, "san_pham": "ban-do-khoi-nghiep", "cham": tham()})
        chay(self.nv.duyet("TM-Z", "2026-11-26T20:15:00+07:00"))
        self.dong.t = bay_gio(h=20, mi=30)
        for _ in range(5):
            chay(self.nv.mot_vong_nen())
        self.assertEqual(len([g for g in self.fb.goi if g[0] == "binh_luan"]), 3)

    def test_chua_len_thi_giu_nguyen(self):
        self.fb.da_len = False
        self.them()
        chay(self.nv.duyet("TM-20261127", "2026-11-26T20:15:00+07:00"))
        self.dong.t = bay_gio(h=21)
        chay(self.nv.mot_vong_nen())
        self.assertEqual(self.nv.kho.doc("TM-20261127")["trang_thai"], "da_hen_gio")

    def test_tu_duyet_qua_gio_khi_may_tat(self):
        self.nv.luu_cai_dat({"tu_duyet": True, "nguong": 85})
        self.nv.them({"ma": "TM-T", "noi_dung": BAI_DAT, "cham": tham()})
        self.dong.t = bay_gio(d=28, h=9)                          # máy tắt 2 ngày
        chay(self.nv.mot_vong_nen())
        it = self.nv.kho.doc("TM-T")
        self.assertEqual(it["trang_thai"], "da_hen_gio")
        self.assertEqual(it["gio_dang"], "2026-11-28T20:15:00+07:00")

    def test_khong_co_facebook(self):
        nv = nv_mod.NghiepVu(self.nao.goc, self.nao.du_lieu, fb=None, now_fn=self.dong)
        nv.them({"file": FILE, "cham": tham()})
        kq = chay(nv.duyet("TM-20261127", "2026-11-27T20:15:00+07:00"))
        self.assertEqual(kq["trang_thai"], "loi_dang")


if __name__ == "__main__":
    unittest.main()
