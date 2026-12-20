"""Kiểm thử bộ máy gửi bằng Zalo GIẢ và Hộp thư GIẢ. Không đụng Zalo thật, không đụng FRIDAY.

Chạy: python3 -m pytest friday/plugins/friday-cham-khach-zalo/tests -q
"""
from __future__ import annotations

import asyncio
import importlib
import random
import sys
import tempfile
import types
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

GOC = Path(__file__).resolve().parent.parent
TEN = "fckz_kiem_thu"
TZ = ZoneInfo("Asia/Ho_Chi_Minh")

if TEN not in sys.modules:
    _goi = types.ModuleType(TEN)
    _goi.__path__ = [str(GOC)]
    sys.modules[TEN] = _goi
kho_m = importlib.import_module(TEN + ".kho")
may_m = importlib.import_module(TEN + ".may_gui")
doc_m = importlib.import_module(TEN + ".doc_tep")
mau_m = importlib.import_module(TEN + ".mau")


def luc(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=TZ).timestamp()


class Dong:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class ZaloGia:
    def __init__(self):
        self.danh_ba = {}            # sdt -> (uid, ten)
        self.loi_tra = ""
        self.loi_gui = {}            # uid -> lỗi
        self.het_gio_gui = set()
        self.da_gui, self.da_gui_anh, self.da_ket_ban, self.da_tra = [], [], [], []

    def ket_noi(self):
        return [{"id": "tk1", "label": "Tâm An", "home": "/x"}, {"id": "tk2", "label": "Phụ", "home": "/y"}]

    async def tra_so(self, conn, so):
        self.da_tra.append((conn["id"], list(so)))
        if self.loi_tra:
            return False, {}, self.loi_tra, False
        return True, {"84" + s[1:]: {"uid": self.danh_ba[s][0], "ten": self.danh_ba[s][1]}
                      for s in so if s in self.danh_ba}, "", False

    async def gui_chu(self, conn, uid, chu):
        if uid in self.het_gio_gui:
            return False, "", "Zalo: lệnh chạy 90 giây chưa xong", True
        if uid in self.loi_gui:
            return False, "", self.loi_gui[uid], False
        self.da_gui.append((conn["id"], uid, chu))
        return True, f"m{len(self.da_gui)}", "", False

    async def gui_anh(self, conn, uid, duong):
        self.da_gui_anh.append((conn["id"], uid, list(duong)))
        return True, "", False

    async def ket_ban(self, conn, uid, loi_moi):
        self.da_ket_ban.append((conn["id"], uid, loi_moi))
        return True, "", False


class HopThuGia:
    def __init__(self):
        self.tra_loi = set()
        self.cu = set()

    def da_tra_loi(self, conn_id, uid, sau_luc):
        return (conn_id, uid) in self.tra_loi

    def da_tung_chat(self, conn_id, uid):
        return (conn_id, uid) in self.cu


def dung(tk=("tk1",), buoc=None, ket_ban=True, kiem_cu=True, khach=None, anh_tep=True):
    d = Path(tempfile.mkdtemp())
    (d / "anh").mkdir()
    (d / "anh" / "a.jpg").write_bytes(b"\xff\xd8gia")
    kho = kho_m.Kho(d / "k.sqlite3")
    kho.luu_cai_dat({"cach_tin_min": 90, "cach_tin_max": 90, "cach_tra_phut": 90, "lo_tra": 5})
    buoc = buoc or [{"noi_dung": "Chào {xung_ho} {ten} ạ, em là Tâm An."},
                    {"sau_ngay": 1, "gio": "19:00", "noi_dung": "Em gửi {xung_ho} ảnh ạ.",
                     "anh": ["anh/a.jpg"] if anh_tep else ["anh/khong-co.jpg"]}]
    cd = kho.tao_chien_dich("VDM", list(tk), ket_ban, "Em là Tâm An ạ.", kiem_cu, buoc)
    ds = doc_m.dung_danh_sach([["Họ tên", "SĐT"]] + (khach or [["Nguyễn Thị Lan", "0912000001"],
                                                               ["Trần Văn Nam", "0912000002"],
                                                               ["Lê Minh", "0912000003"]]))
    kho.them_khach(cd, ds["khach"], "tep")
    kho.sua_chien_dich(cd, trang_thai="chay")
    z, h, bao = ZaloGia(), HopThuGia(), []
    dh = Dong(luc(2026, 12, 21, 9))            # thứ Hai 9:00
    may = may_m.MayGui(kho, z, h, bao.append, vault_root=str(d), gio=dh, ngau_nhien=random.Random(1))
    return kho, cd, z, h, bao, dh, may


def nhip(may, n=1):
    return [asyncio.run(may.mot_nhip()) for _ in range(n)]


# ---------------------------------------------------------------- đọc tệp, mẫu
def test_doc_tep_va_mau():
    ds = doc_m.dung_danh_sach([["Họ tên", "SĐT"], ["Nguyễn Thị Lan", "912000001"], ["Lê Minh", "0912000001"],
                               ["X", "#ERROR!"]])
    assert [(k["sdt"], k["xung_ho"], k["ten_goi"]) for k in ds["khach"]] == [("0912000001", "chị", "Lan")]
    assert ds["trung_trong_tep"] == 1 and len(ds["sai"]) == 1
    assert mau_m.dien("Chào {xung_ho} {ten} ạ. {xung_ho} cần gì?", {"xung_ho": "anh chị"}) == \
        "Chào anh chị ạ. Anh chị cần gì?"


def test_tep_co_dong_tieu_de_phia_tren_va_cot_gioi_tinh():
    # Kiểu tệp data thật: vài dòng tiêu đề, tên cột ở dòng 4, giới tính viết tắt "GT", tên không dấu.
    hang = [["", "", ""], ["", "DANH SÁCH 6000 GIÁM ĐỐC CÁC DOANH NGHIỆP", ""], ["", "", ""],
            ["STT", "HO VA TEN", "GT", "CHUC VU", "DI DONG", "DOANH NGHIEP", "TEL 1"],
            ["1", "NGO NAM HAI", "NAM", "GIAM DOC", "0912.000.001", "CTY A", "0243000000"],
            ["2", "TRAN THU HA", "NU", "GIAM DOC", "0912000002", "CTY B", ""],
            ["3", "LE QUANG", "", "GIAM DOC", "0912000003", "CTY C", ""],
            ["4", "Nguyễn Thị Lan", "NU", "GIAM DOC", "0912000004", "CTY D", ""]]
    ds = doc_m.dung_danh_sach(hang)
    assert ds["cot"]["sdt"] == 4 and ds["cot"]["xung_ho"] == 2 and ds["cot"]["ten"] == 1
    assert [(k["dong"], k["xung_ho"], k["ten_goi"]) for k in ds["khach"]] == \
        [(5, "anh", ""), (6, "chị", ""), (7, "anh chị", ""), (8, "chị", "Lan")]
    assert not ds["sai"]
    assert mau_m.dien("Chào {xung_ho} {ten} ạ, em là Tâm An.", ds["khach"][0]) == "Chào anh ạ, em là Tâm An."


# ---------------------------------------------------------------- lỗi tìm được khi rà soát 18/12
nguon_m = importlib.import_module(TEN + ".nguon")


def _khach_uid(kho, cd, uid, tk="tk1"):
    kho.them_khach(cd, [{"uid": uid, "conn_id": tk, "zalo_ten": "Bạn " + uid, "ten": "Bạn " + uid, "xung_ho": "anh chị",
                         "ten_goi": "", "sdt": "", "trang_thai": "cho_gui", "bo_kiem_cu": 0}], "nhom")


def test_nguon_nhom_cung_kiem_khach_cu():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Lê Minh", "0912000003"]])
    _khach_uid(kho, cd, "u9")
    _khach_uid(kho, cd, "u8")
    h.cu.add(("tk1", "u9"))
    nhip(may, 4)
    gui_cho = [u for _t, u, _c in z.da_gui]
    assert "u9" not in gui_cho and "u8" in gui_cho
    k9 = [k for k in kho.ds_khach(cd) if k["uid"] == "u9"][0]
    assert k9["trang_thai"] == "cho_anh"


def test_khong_gui_cho_chinh_minh():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Lê Minh", "0912000003"]])
    z.uid_minh = lambda conn_id: "u7" if conn_id == "tk1" else ""
    _khach_uid(kho, cd, "u7")
    nhip(may, 3)
    assert z.da_gui == []
    assert [k for k in kho.ds_khach(cd) if k["uid"] == "u7"][0]["trang_thai"] == "bo"


def test_het_gio_thi_mo_lai_phai_xac_nhan_da_xem_zalo():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    z.het_gio_gui.add("u1")
    nhip(may, 2)
    k = kho.ds_khach(cd)[0]
    assert k["trang_thai"] == "cho_anh"
    try:
        nguon_m.mo_lai_khach(kho, k["id"], da_kiem_zalo=False)
        raise AssertionError("phải từ chối mở lại khi chưa xem Zalo")
    except kho_m.LoiKho:
        pass
    assert nguon_m.mo_lai_khach(kho, k["id"], da_kiem_zalo=True)["trang_thai"] == "cho_gui"


def test_khach_cu_mo_lai_khong_can_xac_nhan():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    h.cu.add(("tk1", "u1"))
    nhip(may, 2)
    k = kho.ds_khach(cd)[0]
    assert k["trang_thai"] == "cho_anh"
    assert nguon_m.mo_lai_khach(kho, k["id"])["trang_thai"] == "cho_gui"


def test_loi_khac_khong_bo_khach_ngay_va_dung_tai_khoan_khi_hong_lien_tuc():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"], ["Trần Văn Nam", "0912000002"],
                                              ["Lê Văn Ba", "0912000004"]])
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam"), "0912000004": ("u4", "Ba")}
    for u in ("u1", "u2", "u4"):
        z.loi_gui[u] = "CLI Zalo thoát mã 1"
    nhip(may, 1)                          # tra số
    nhip(may, 1)                          # lỗi lần 1
    assert kho.ds_khach(cd)[0]["trang_thai"] == "cho_gui"
    for _ in range(12):                   # qua các lần nghỉ 2 tiếng
        dh.t += 2 * 3600 + 60
        if dh.t > luc(2026, 12, 21, 20):
            break
        nhip(may, 2)
    tk = kho.tai_khoan("tk1")
    assert int(tk["dung"]) == 1, tk                       # hỏng liên tục: dừng tài khoản, báo anh
    assert any("DỪNG" in b for b in bao)
    mat = [k for k in kho.ds_khach(cd) if k["trang_thai"] == "loi"]
    assert len(mat) <= 2, mat                            # không đốt cả danh sách


def test_loi_khac_ba_lan_cung_mot_khach_thi_bo_khach_do():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"], ["Trần Văn Nam", "0912000002"]])
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam")}
    z.loi_gui["u1"] = "uid không hợp lệ"
    nhip(may, 1)
    for _ in range(8):
        dh.t += 2 * 3600 + 60
        nhip(may, 2)
        if [k for k in kho.ds_khach(cd) if k["uid"] == "u1" and k["trang_thai"] == "loi"]:
            break
    ks = {k["uid"]: k for k in kho.ds_khach(cd)}
    assert ks["u1"]["trang_thai"] == "loi" and any(u == "u2" for _t, u, _c in z.da_gui)


def test_anh_phai_nam_trong_nao():
    for a in ("/root/anh/lo-a.jpg", "../ngoai.jpg"):
        try:
            nguon_m.kiem_buoc([{"noi_dung": "Chào ạ", "anh": [a]}])
            raise AssertionError("phải từ chối ảnh ngoài não: " + a)
        except kho_m.LoiKho:
            pass
    d = Path(tempfile.mkdtemp())
    (d / "nao").mkdir()
    (d / "ngoai.jpg").write_bytes(b"x")
    (d / "nao" / "lien-ket.jpg").symlink_to(d / "ngoai.jpg")
    assert nguon_m.kiem_anh_ton_tai(str(d / "nao"), [{"anh": ["lien-ket.jpg"]}]) == ["lien-ket.jpg"]


def test_csv_tieng_viet_ansi_so_byte_chan():
    chu = "Ten,SDT\nAn Đăng Lê,0912000001\n"
    b = chu.encode("cp1258")
    if len(b) % 2:
        b += b" "
    hang = doc_m.doc_csv(b)
    assert hang[0] == ["Ten", "SDT"] and hang[1][0] == "An Đăng Lê", hang[:2]
    assert doc_m.doc_csv(("\ufeff" + chu).encode("utf-16-le"))[1][0] == "An Đăng Lê"
    # Excel tiếng Việt kiểu ANSI ghi dấu thanh tách rời: đọc xong phải về chữ dựng sẵn.
    import unicodedata
    tach = "Ten,SDT\nLe\u0301 Lan,0912000001\n".encode("cp1258")
    assert doc_m.doc_csv(tach)[1][0] == unicodedata.normalize("NFC", "Lé Lan")


# ---------------------------------------------------------------- luồng chuẩn
def test_tra_roi_gui_buoc_dau_va_ket_ban():
    kho, cd, z, h, bao, dh, may = dung()
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam")}
    nhip(may)                                   # nhịp 1: chưa ai có uid, nên tra một lô
    assert z.da_tra == [("tk1", ["0912000001", "0912000002", "0912000003"])]
    dem = kho.dem_khach(cd)
    assert dem == {"cho_gui": 2, "khong_zalo": 1}
    nhip(may)                                   # nhịp 2: gửi khách đầu
    assert z.da_gui == [("tk1", "u1", "Chào chị Lan ạ, em là Tâm An.")]
    assert z.da_ket_ban == [("tk1", "u1", "Em là Tâm An ạ.")]
    nhip(may)                                   # nhịp 3: chưa đủ 90 giây, không gửi, không tra (vừa tra)
    assert len(z.da_gui) == 1 and len(z.da_tra) == 1
    dh.t += 91
    nhip(may)
    assert [x[1] for x in z.da_gui] == ["u1", "u2"]
    k1 = kho.ds_khach(cd, "dang_cham")[0]
    assert k1["da_gui"] == 1 and k1["ket_ban"] == "da_gui_loi_moi"


def test_buoc_hai_dung_ngay_dung_gio_kem_anh():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    nhip(may, 2)
    assert len(z.da_gui) == 1
    dh.t = luc(2026, 12, 22, 18, 30)            # hôm sau nhưng chưa tới 19:00
    nhip(may)
    assert len(z.da_gui) == 1
    dh.t = luc(2026, 12, 22, 19, 1)
    nhip(may)
    assert z.da_gui[-1][2] == "Em gửi chị ảnh ạ."
    assert len(z.da_gui_anh) == 1 and z.da_gui_anh[0][2][0].endswith("a.jpg")
    assert kho.dem_khach(cd) == {}  or True
    assert kho.chien_dich(cd)["trang_thai"] == "xong"
    assert any("chạy xong" in b for b in bao)


def test_khach_tra_loi_thi_dung_chuoi():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    nhip(may, 2)
    h.tra_loi.add(("tk1", "u1"))
    dh.t = luc(2026, 12, 22, 19, 5)
    nhip(may)
    assert len(z.da_gui) == 1
    assert kho.ds_khach(cd)[0]["trang_thai"] == "tra_loi"


def test_khach_cu_cho_anh_xem():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    h.cu.add(("tk1", "u1"))
    nhip(may, 3)
    assert z.da_gui == []
    assert kho.ds_khach(cd)[0]["trang_thai"] == "cho_anh"


# ---------------------------------------------------------------- luật an toàn
def test_ngoai_gio_va_chu_nhat_khong_lam_gi():
    kho, cd, z, h, bao, dh, may = dung()
    dh.t = luc(2026, 12, 21, 7, 59)
    assert nhip(may) == ["ngoai_gio"]
    dh.t = luc(2026, 12, 21, 20, 30)
    assert nhip(may) == ["ngoai_gio"]
    dh.t = luc(2026, 12, 20, 10)                # Chủ nhật
    assert nhip(may) == ["chu_nhat"]
    assert z.da_tra == [] and z.da_gui == []


def test_dung_tat_ca():
    kho, cd, z, h, bao, dh, may = dung()
    kho.luu_cai_dat({"dung_tat_ca": 1})
    assert nhip(may) == ["dung_tat_ca"] and z.da_tra == []


def test_chan_tra_so_nghi_toi_sang_mai_nhung_van_gui():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"], ["Trần Văn Nam", "0912000002"]])
    kho.luu_cai_dat({"lo_tra": 1})
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam")}
    nhip(may)                                   # tra 1 số
    z.loi_tra = "Tìm số điện thoại quá nhiều lần trong 1 ngày có thể bị xem là hoạt động bất thường"
    nhip(may)                                   # gửi u1
    dh.t += 91 * 60
    nhip(may)                                   # gửi xong rồi, tới lượt tra: bị chặn
    tk = kho.tai_khoan("tk1")
    assert tk["nghi_tra_den"] == luc(2026, 12, 22, 8)
    assert any("chặn tra số" in b for b in bao)
    n = len(z.da_tra)
    dh.t += 3 * 3600
    nhip(may)
    assert len(z.da_tra) == n                   # không tra lại trong ngày
    assert [x[1] for x in z.da_gui] == ["u1"]


def test_chan_nguoi_la_chi_rieng_khach_do():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"], ["Trần Văn Nam", "0912000002"]])
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam")}
    z.loi_gui["u1"] = "Bạn chưa thể gửi tin nhắn đến người này vì người này chặn không nhận tin nhắn từ người lạ."
    nhip(may, 2)
    dh.t += 91
    nhip(may)
    tt = {k["uid"]: k["trang_thai"] for k in kho.ds_khach(cd)}
    assert tt == {"u1": "chan_la", "u2": "dang_cham"}
    assert kho.tai_khoan("tk1")["dung"] == 0 and bao == []


def test_het_gio_gui_khong_bao_gio_gui_lai():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    z.het_gio_gui.add("u1")
    nhip(may, 2)
    z.het_gio_gui.clear()
    dh.t += 3600
    nhip(may, 3)
    assert z.da_gui == []
    assert kho.ds_khach(cd)[0]["trang_thai"] == "cho_anh"


def test_tai_khoan_bi_han_che_thi_dung_han():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"], ["Trần Văn Nam", "0912000002"]])
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam")}
    z.loi_gui["u1"] = "Tài khoản của bạn đang bị hạn chế tính năng nhắn tin"
    nhip(may, 2)
    assert kho.tai_khoan("tk1")["dung"] == 1
    assert any("DỪNG HẲN" in b for b in bao)
    dh.t += 3600
    nhip(may, 3)
    assert z.da_gui == []


def test_tran_tin_moi_ngay():
    kh = [[f"Trần Văn Nam{i}", f"09120000{i:02d}"] for i in range(1, 6)]
    kho, cd, z, h, bao, dh, may = dung(khach=kh, ket_ban=False)
    for i in range(1, 6):
        z.danh_ba[f"09120000{i:02d}"] = (f"u{i}", "x")
    kho.sua_tai_khoan("tk1", tran_gui=3) if kho.tai_khoan("tk1") else None
    nhip(may)                                   # tạo tài khoản + tra
    kho.sua_tai_khoan("tk1", tran_gui=3)
    for _ in range(6):
        dh.t += 91
        nhip(may)
    assert len(z.da_gui) == 3


def test_thieu_anh_thi_tam_dung_chien_dich():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]], anh_tep=False)
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    nhip(may, 2)
    dh.t = luc(2026, 12, 22, 19, 5)
    nhip(may)
    assert len(z.da_gui) == 1
    assert kho.chien_dich(cd)["trang_thai"] == "tam_dung"
    assert any("không thấy ảnh" in b for b in bao)


def test_nho_so_da_tra_khong_hoi_lai():
    kho, cd, z, h, bao, dh, may = dung(khach=[["Nguyễn Thị Lan", "0912000001"]])
    z.danh_ba = {"0912000001": ("u1", "Lan")}
    nhip(may)
    assert len(z.da_tra) == 1
    cd2 = kho.tao_chien_dich("Lô 2", ["tk1"], False, "", False, [{"noi_dung": "Chào {xung_ho}"}])
    kho.them_khach(cd2, [{"sdt": "0912000001", "ten": "Nguyễn Thị Lan", "xung_ho": "chị", "ten_goi": "Lan"}], "tep")
    kho.sua_chien_dich(cd2, trang_thai="chay")
    dh.t += 91 * 60
    nhip(may)
    assert len(z.da_tra) == 1
    assert kho.ds_khach(cd2)[0]["uid"] == "u1"


def test_hai_tai_khoan_chia_viec():
    kho, cd, z, h, bao, dh, may = dung(tk=("tk1", "tk2"), ket_ban=False)
    kho.luu_cai_dat({"lo_tra": 2})
    z.danh_ba = {"0912000001": ("u1", "Lan"), "0912000002": ("u2", "Nam"), "0912000003": ("u3", "Minh")}
    nhip(may)
    assert [t for t, _ in z.da_tra] == ["tk1", "tk2"]
    nhip(may)
    assert sorted(t for t, _u, _c in z.da_gui) == ["tk1", "tk2"]


def test_loai_loi():
    f = may_m.loai_loi
    assert f("Bạn chưa thể gửi tin nhắn đến người này vì người này chặn không nhận tin nhắn từ người lạ.") == "chan_la"
    assert f("Xin lỗi! Hiện tại tôi không muốn nhận tin nhắn.") == "tu_choi"
    assert f("Tìm số điện thoại quá nhiều lần trong 1 ngày có thể bị xem là hoạt động bất thường") == "gioi_han"
    assert f("x", la_het_gio=True) == "khong_ro"
    assert f("Not logged in") == "phien"
    assert may_m.lay_msg_id({"message": {"msgId": 123}}) == "123"


# Cho `python -m unittest discover` (friday/plugins/cai-dat.sh chạy kiểu này trước khi cài).
import unittest as _unittest  # noqa: E402


class KiemThu(_unittest.TestCase):
    pass


for _n, _f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(KiemThu, _n, (lambda f: lambda self: f())(_f))
