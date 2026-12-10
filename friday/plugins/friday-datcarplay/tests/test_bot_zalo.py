import json
import unittest

import httpx

from tests._tai import VIN1, MoiTruong, mod

bz = mod("bot_zalo")
nen = mod("nen")
TOKEN = "1234567890:abcDEFghiJKLmno"
DU = f"Anh Hùng 0912345678\nVIN {VIN1}\nMazda 3 2016"


def api_gia(handler):
    return bz.ApiZaloBot(TOKEN, client=httpx.Client(transport=httpx.MockTransport(handler)))


def su_kien(text, uid="u1", mid="a1", loai="PRIVATE", ev="message.text.received"):
    return {"event_name": ev, "message": {"message_id": mid, "chat": {"id": "c-" + uid, "chat_type": loai},
                                          "from": {"id": uid, "display_name": "Sales Một"}, "text": text}}


class TestApi(unittest.TestCase):
    def test_gui_chia_nho_chu_tron(self):
        goi = []

        def h(req):
            goi.append((req.url.path, json.loads(req.content)))
            return httpx.Response(200, json={"ok": True, "result": {}})
        ok, loi = api_gia(h).gui("c1", "x" * 4000)
        self.assertTrue(ok)
        self.assertEqual([len(b["text"]) for _p, b in goi], [1900, 1900, 200])
        self.assertTrue(all(p.endswith("/sendMessage") and "parse_mode" not in b for p, b in goi))

    def test_loi_mang_che_token(self):
        def h(req):
            raise httpx.ConnectError(f"không tới được {req.url}")
        d = api_gia(h).lay_tin(1)
        self.assertTrue(d["loi_mang"])
        self.assertNotIn(TOKEN, d["description"])
        self.assertFalse(bz.la_het_gio_cho(d))

    def test_gui_loi_che_token(self):
        def h(req):
            return httpx.Response(400, json={"ok": False, "description": f"bad {TOKEN}"})
        ok, loi = api_gia(h).gui("c1", "hi")
        self.assertFalse(ok)
        self.assertNotIn(TOKEN, loi)

    def test_het_gio_cho_va_401(self):
        self.assertTrue(bz.la_het_gio_cho({"ok": False, "description": "Request timeout"}))
        d = api_gia(lambda r: httpx.Response(401, json={"ok": False, "description": "Unauthorized"})).lay_tin(1)
        self.assertEqual(d["error_code"], 401)
        self.assertFalse(bz.la_het_gio_cho(d))

    def test_boc_su_kien_ba_khuon(self):
        e = su_kien("hi")
        self.assertEqual(len(bz.boc_su_kien({"ok": True, "result": e})), 1)
        self.assertEqual(len(bz.boc_su_kien({"ok": True, "result": [e, e]})), 2)
        self.assertEqual(len(bz.boc_su_kien({"ok": True, "result": {"updates": [e]}})), 1)
        self.assertEqual(bz.boc_su_kien({"ok": True, "result": {}}), [])

    def test_thong_tin_tin(self):
        t = bz.thong_tin_tin(*bz.boc_su_kien({"result": su_kien("hi")})[0])
        self.assertEqual((t["user_id"], t["chat_id"], t["nhom"], t["la_chu"], t["text"]), ("u1", "c-u1", False, True, "hi"))
        t = bz.thong_tin_tin(*bz.boc_su_kien({"result": su_kien("hi", loai="GROUP")})[0])
        self.assertTrue(t["nhom"])
        t = bz.thong_tin_tin(*bz.boc_su_kien({"result": su_kien("", ev="message.image.received")})[0])
        self.assertFalse(t["la_chu"])


class ApiGia:
    def __init__(self, token):
        self.token = token
        self.hang = []
        self.da_gui = []
        self.webhook = 0
        self.me = {"ok": True, "result": {"account_name": "DatCarPlay Bot"}}

    def xoa_webhook(self):
        self.webhook += 1
        return {"ok": True}

    def danh_tinh(self):
        return self.me

    def lay_tin(self, cho):
        return self.hang.pop(0) if self.hang else {"ok": False, "description": "Request timeout"}

    def gui(self, chat, text):
        self.da_gui.append((chat, text))
        return True, ""

    def dong(self):
        pass


class TestNgheBot(unittest.TestCase):
    def setUp(self):
        self.m = MoiTruong()
        self.apis = []

        def tao(token):
            a = ApiGia(token)
            self.apis.append(a)
            return a
        self.nghe = nen.NgheBot(lambda: self.m.nv, tao_api=tao, cho_tin_giay=1)

    def tearDown(self):
        self.m.don()

    def test_khong_token_thi_cho(self):
        self.assertEqual(self.nghe.nhip(), nen.NGHI_KHONG_TOKEN)
        self.assertEqual(self.apis, [])

    def test_luong_day_du(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        self.m.duyet()
        self.nghe.nhip()                    # nối bot: xoá webhook, hỏi tên
        api = self.apis[0]
        self.assertEqual(api.webhook, 1)
        self.assertEqual(self.m.kho.trang_thai()["ten_bot"], "DatCarPlay Bot")
        api.hang.append({"ok": True, "result": su_kien(DU)})
        self.assertEqual(self.nghe.nhip(), 0)
        self.assertEqual(len(self.m.kho.ds_ca()), 1)
        self.assertEqual(len(api.da_gui), 1)
        self.assertEqual(api.da_gui[0][0], "c-u1")
        self.assertIn("MA-234567-2016", api.da_gui[0][1])
        # Zalo gửi lại đúng tin đó: không xử lý lại
        api.hang.append({"ok": True, "result": su_kien(DU)})
        self.nghe.nhip()
        self.assertEqual(len(api.da_gui), 1)

    def test_nguoi_la_nhan_cau_cho_duyet(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        self.nghe.nhip()
        self.apis[0].hang.append({"ok": True, "result": su_kien("alo", uid="la")})
        self.nghe.nhip()
        self.assertIn("chưa được cấp quyền", self.apis[0].da_gui[0][1])

    def test_rong_tra_ngay_thi_ghim(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        self.nghe.nhip()
        self.assertEqual(self.nghe.nhip(), 2.0)

    def test_token_sai_nghi_lau_roi_thu_lai(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        self.nghe.nhip()
        self.apis[0].hang.append({"ok": False, "error_code": 401, "description": "Unauthorized"})
        self.assertEqual(self.nghe.nhip(), 60.0)
        self.assertIn("Unauthorized", self.m.kho.trang_thai()["loi"])
        self.nghe.nhip()
        self.assertEqual(len(self.apis), 2)          # nối lại từ đầu

    def test_doi_token_noi_lai(self):
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN})
        self.nghe.nhip()
        self.m.kho.luu_cai_dat({"zalo_bot_token": TOKEN + "x"})
        self.nghe.nhip()
        self.assertEqual([a.token for a in self.apis], [TOKEN, TOKEN + "x"])
        self.m.kho.luu_cai_dat({"zalo_bot_token": ""})
        self.assertEqual(self.nghe.nhip(), nen.NGHI_KHONG_TOKEN)
        self.assertEqual(self.m.kho.trang_thai()["ten_bot"], "")


if __name__ == "__main__":
    unittest.main()
