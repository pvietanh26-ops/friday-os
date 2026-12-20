"""Kiểm thử công cụ cho trợ lý FRIDAY (tro_ly.py) và phần tính tiến độ (tien_do.py). Không đụng Zalo, không đụng FRIDAY.

Chạy: .venv/bin/python friday/plugins/friday-cham-khach-zalo/tests/chay.py
"""
from __future__ import annotations

import importlib
import io
import sys
import tempfile
import types
import zipfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
TEN = "fckz_kiem_thu"
if TEN not in sys.modules:
    _goi = types.ModuleType(TEN)
    _goi.__path__ = [str(GOC)]
    sys.modules[TEN] = _goi
kho_m = importlib.import_module(TEN + ".kho")
tl_m = importlib.import_module(TEN + ".tro_ly")
td_m = importlib.import_module(TEN + ".tien_do")

CSV = ("Họ và tên,Số điện thoại,Giới tính\n"
       "Nguyễn Văn Hùng,0912000001,Nam\n"
       "Trần Thị Lan,0912000002,Nữ\n"
       "Số Hỏng,12,Nam\n").encode("utf-8")
BUOC = [{"sau_ngay": 0, "gio": "", "noi_dung": "Chào {xung_ho} {ten} ạ, em là Tâm An.", "anh": []},
        {"sau_ngay": 1, "gio": "19:00", "noi_dung": "Em gửi {xung_ho} ảnh phối cảnh ạ.", "anh": ["anh/a.jpg"]}]


class MoiTruong:
    """Một bộ TroLy với kho tạm, thư mục tệp đính kèm tạm, não tạm, chuông giả."""

    def __init__(self, la_chu=True):
        self.tmp = Path(tempfile.mkdtemp())
        self.staging = self.tmp / "server" / ".staging"
        self.staging.mkdir(parents=True)
        self.nao = self.tmp / "brains" / "Brain Default"
        (self.nao / "anh").mkdir(parents=True)
        (self.nao / "anh" / "a.jpg").write_bytes(b"\xff\xd8")
        self.kho = kho_m.Kho(self.tmp / "data" / "k.sqlite3")
        self.chuong = []
        self.chu = la_chu
        self.tl = tl_m.TroLy(lambda: self.kho, lambda: [{"id": "tk1", "label": "A Tâm An - Thiên Phúc"},
                                                         {"id": "tk2", "label": "Viana Golden Goose"}],
                             lambda: str(self.nao), self.tmp / "data", lambda: [self.staging, self.tmp / "brains"],
                             self.chuong.append, lambda: self.chu)

    def tep(self, ten, du_lieu):
        p = self.staging / ten
        p.write_bytes(du_lieu)
        return str(p)

    def goi(self, cong_cu, **a):
        return self.tl.chay(tl_m.TEN_HAM[cong_cu], a)


def test_khong_phai_anh_thi_khong_lam_gi():
    m = MoiTruong(la_chu=False)
    m.kho.luu_mau("Thiên Phúc", ["tk1"], True, "Em là Tâm An ạ.", True, BUOC, "trang")
    for cc, a in (("zalo_auto_tinh_hinh", {}), ("zalo_auto_xem_truoc_tep", {"tep": m.tep("a.csv", CSV)}),
                  ("zalo_auto_tao_chien_dich", {"tep": str(m.staging / "a.csv"), "mau": "Thiên Phúc", "chay": True}),
                  ("zalo_auto_dieu_khien", {"viec": "dung_tat_ca"}),
                  ("zalo_auto_luu_mau", {"ten": "x", "cac_buoc": BUOC, "anh_da_duyet": True})):
        r = m.goi(cc, **a)
        assert r.startswith("ERROR:") and "Chỉ anh Việt Anh" in r, (cc, r)
    assert m.kho.ds_chien_dich() == [] and len(m.kho.ds_mau()) == 1 and not m.kho.cai_dat()["dung_tat_ca"]
    # Không xác định được ai (hàm kiểm lỗi) cũng từ chối.
    m.tl.la_chu = lambda: (_ for _ in ()).throw(RuntimeError("x"))
    assert m.goi("zalo_auto_tinh_hinh").startswith("ERROR:")


def test_chi_doc_tep_trong_thu_muc_duoc_phep():
    m = MoiTruong()
    ngoai = m.tmp / "ngoai.csv"
    ngoai.write_bytes(CSV)
    r = m.goi("zalo_auto_xem_truoc_tep", tep=str(ngoai))
    assert "KHÔNG LÀM ĐƯỢC" in r and "Chỉ đọc tệp" in r, r
    r = m.goi("zalo_auto_xem_truoc_tep", tep=str(m.staging / ".." / ".." / "ngoai.csv"))
    assert "Chỉ đọc tệp" in r, r
    (m.staging / "lien-ket.csv").symlink_to(ngoai)
    assert "Chỉ đọc tệp" in m.goi("zalo_auto_xem_truoc_tep", tep=str(m.staging / "lien-ket.csv"))
    assert ".xlsx" in m.goi("zalo_auto_xem_truoc_tep", tep=m.tep("cu.xls", b"x"))
    assert "đường dẫn đầy đủ" in m.goi("zalo_auto_xem_truoc_tep", tep="a.csv")


def test_luong_gui_tep_theo_mau_roi_chay_luon():
    m = MoiTruong()
    duong = m.tep("ds.csv", CSV)
    r = m.goi("zalo_auto_xem_truoc_tep", tep=duong)
    assert "Khách mới sẽ nhắn: 2" in r and "Số điện thoại sai: 1" in r and "Chưa có mẫu tin" in r, r
    ma = r.split("Mã xem trước: ")[1].split(" ")[0]
    # Chưa có mẫu: không tạo được.
    r = m.goi("zalo_auto_tao_chien_dich", ma=ma, mau="Thiên Phúc", chay=True)
    assert "Chưa có mẫu" in r and m.kho.ds_chien_dich() == [], r
    # Lưu mẫu khi anh chưa duyệt: từ chối.
    r = m.goi("zalo_auto_luu_mau", ten="Thiên Phúc – chào + ảnh", cac_buoc=BUOC, ket_ban=True,
              loi_moi="Em là Tâm An ạ.", tai_khoan=["Tâm An"], anh_da_duyet=False)
    assert "anh_da_duyet" in r and not m.kho.ds_mau(), r
    r = m.goi("zalo_auto_luu_mau", ten="Thiên Phúc – chào + ảnh", cac_buoc=BUOC, ket_ban=True,
              loi_moi="Em là Tâm An ạ.", tai_khoan=["Tâm An"], anh_da_duyet=True)
    assert "Đã lưu mẫu 1" in r and "Chào anh Hùng ạ" in r, r
    assert any("lưu mẫu" in c for c in m.chuong)
    # Tạo và chạy luôn theo mẫu (tên gõ một phần, không phân biệt hoa thường).
    r = m.goi("zalo_auto_tao_chien_dich", ma=ma, mau="thiên phúc", chay=True)
    assert "Đã tạo chiến dịch 1" in r and "ĐANG CHẠY" in r and "Tiến độ:" in r and "0%" in r, r
    c = m.kho.chien_dich(1)
    assert c["trang_thai"] == "chay" and c["tai_khoan"] == ["tk1"] and c["ket_ban"] == 1 and c["duyet_luc"] > 0
    assert len(m.kho.ds_khach(1)) == 2
    assert any("ĐÃ CHO CHẠY" in x for x in m.chuong), m.chuong
    # Gửi lại cùng tệp: khách đang chờ ở chiến dịch 1 nên không ai bị nhắn hai lần.
    r = m.goi("zalo_auto_xem_truoc_tep", tep=duong)
    assert "Khách mới sẽ nhắn: 0" in r and "Đã có trong chiến dịch" in r, r
    r = m.goi("zalo_auto_tao_chien_dich", tep=duong, mau="1", chay=False)
    assert "không có khách mới" in r and len(m.kho.ds_chien_dich()) == 1, r
    # Tình hình chung có thanh tiến độ và mẫu.
    r = m.goi("zalo_auto_tinh_hinh")
    assert "Chiến dịch 1." in r and "░" in r and "Mẫu tin đã duyệt: 1." in r and "Zalo A Tâm An" in r, r
    r = m.goi("zalo_auto_tinh_hinh", chien_dich="1")
    assert "Chờ tra Zalo: 2" in r and "ngày" in r, r


def test_chi_chay_chien_dich_trung_mau_da_duyet():
    m = MoiTruong()
    m.kho.luu_mau("Thiên Phúc", ["tk1"], True, "Em là Tâm An ạ.", True, BUOC, "trang")
    khac = [dict(BUOC[0], noi_dung="Chào {xung_ho}, lời tin chưa duyệt.")]
    cd = m.kho.tao_chien_dich("Lạ", ["tk1"], True, "Em là Tâm An ạ.", True, khac)
    r = m.goi("zalo_auto_dieu_khien", viec="chay", chien_dich=str(cd))
    assert "không trùng mẫu" in r and m.kho.chien_dich(cd)["trang_thai"] == "nhap", r
    # Sửa lời mời kết bạn cũng tính là khác mẫu.
    cd2 = m.kho.tao_chien_dich("Gần giống", ["tk1"], True, "Lời mời khác.", True, BUOC)
    assert "không trùng mẫu" in m.goi("zalo_auto_dieu_khien", viec="chay", chien_dich=str(cd2))
    cd3 = m.kho.tao_chien_dich("Đúng mẫu", ["tk1"], True, "Em là Tâm An ạ.", True, BUOC)
    r = m.goi("zalo_auto_dieu_khien", viec="chay", chien_dich=str(cd3))
    assert "Đã cho chạy" in r and m.kho.chien_dich(cd3)["trang_thai"] == "chay", r
    assert "Đã tạm dừng" in m.goi("zalo_auto_dieu_khien", viec="tam_dung", chien_dich="Đúng mẫu")
    assert "Đã cho chạy" in m.goi("zalo_auto_dieu_khien", viec="chay_tiep", chien_dich=str(cd3))
    assert "DỪNG TẤT CẢ" in m.goi("zalo_auto_dieu_khien", viec="dung_tat_ca") and m.kho.cai_dat()["dung_tat_ca"] == 1
    m.goi("zalo_auto_dieu_khien", viec="bat_lai_tat_ca")
    assert m.kho.cai_dat()["dung_tat_ca"] == 0
    # Anh duyệt lời tin chiến dịch "Lạ" thành mẫu thì trợ lý chạy được.
    assert "Đã lưu mẫu" in m.goi("zalo_auto_luu_mau", ten="Mẫu mới", tu_chien_dich=str(cd), anh_da_duyet=True)
    assert "Đã cho chạy" in m.goi("zalo_auto_dieu_khien", viec="chay", chien_dich=str(cd))
    assert len(m.chuong) >= 6


def test_tep_nen_nhieu_danh_sach_phai_chon():
    m = MoiTruong()
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("HA NOI/6000-giam-doc.csv", CSV)
        z.writestr("HA NOI/nu-doanh-nhan.csv", CSV)
        z.writestr("__MACOSX/HA NOI/._6000-giam-doc.csv", b"x")
        z.writestr("HA NOI/cu.xls", b"x")
    duong = m.tep("HA NOI.zip", b.getvalue())
    r = m.goi("zalo_auto_xem_truoc_tep", tep=duong)
    assert "nhiều danh sách" in r and "6000-giam-doc.csv" in r and "__MACOSX" not in r, r
    r = m.goi("zalo_auto_xem_truoc_tep", tep=duong, trong_zip="6000")
    assert "Khách mới sẽ nhắn: 2" in r and "6000-giam-doc.csv" in r, r
    assert "Không xác định" in m.goi("zalo_auto_xem_truoc_tep", tep=duong, trong_zip="khong-co")


def test_phan_tram_tien_do_theo_tin():
    # 4 khách, 2 bước: 1 gửi đủ (2 phần), 1 đang chăm đã gửi 1 bước (1 phần), 1 chờ tra (0), 1 không có Zalo (2 phần).
    tom = {"xong": {"n": 1, "tin": 2}, "dang_cham": {"n": 1, "tin": 1}, "cho_tra": {"n": 1, "tin": 0},
           "khong_zalo": {"n": 1, "tin": 0}}
    td = td_m.tinh(tom, 2)
    assert td["phan_tram"] == 62 and td["tong"] == 4 and td["da_nhan_tin_dau"] == 2 and td["khong_toi"] == 1, td
    assert td_m.tinh({}, 2)["phan_tram"] == 0
    assert td_m.tinh({"xong": {"n": 3, "tin": 6}}, 2)["phan_tram"] == 100
    # Ước tính: 545 số chờ tra, trần 10 số/ngày -> 55 ngày làm + 1 ngày bước sau = 56 ngày làm, nghỉ Chủ nhật ≈ 66 ngày.
    td = td_m.tinh({"cho_tra": {"n": 545, "tin": 0}}, 2)
    u = td_m.uoc_tinh_ngay(td, BUOC, [{"tran_tra": 10, "tran_gui": 40, "dung": 0}])
    assert u["ngay"] == 66 and u["nut_that"] == "tra số", u
    assert td_m.uoc_tinh_ngay(td, BUOC, [{"tran_tra": 10, "tran_gui": 40, "dung": 1}])["ngay"] is None
    assert td_m.thanh_chu(50, 10) == "▓▓▓▓▓░░░░░ 50%"
