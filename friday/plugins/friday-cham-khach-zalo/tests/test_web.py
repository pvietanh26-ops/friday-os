"""Kiểm thử trang (API) bằng ctx giả và Zalo giả: nạp plugin như FRIDAY nạp, gọi từng đường qua TestClient.
Cần starlette và httpx (có trong .venv của FRIDAY): .venv/bin/python friday/plugins/friday-cham-khach-zalo/tests/chay.py
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import sys
import tempfile
import zipfile
import io
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
TEN = "fckz_web_kiem_thu"


def _co_starlette():
    try:
        import starlette  # noqa: F401
        import httpx  # noqa: F401
        return True
    except ImportError:
        return False


class CtxGia:
    def __init__(self, thu_muc: Path, nao: Path):
        self.slug = "friday-cham-khach-zalo"
        self.dir = GOC
        self.vault_root = str(nao)
        self._data = thu_muc / "data"
        self.http = []
        self.unload = []

    @property
    def data_dir(self):
        self._data.mkdir(parents=True, exist_ok=True)
        return self._data

    def register_tool(self, name, description, handler, schema=None, min_mode="readonly", **kw):
        self.tools = getattr(self, "tools", [])
        self.tools.append((name, min_mode))

    def register_http(self, path, handler, methods=("GET",), public=False, no_cookie=False):
        assert not public, "trang này không được có đường công khai"
        self.http.append((path, handler, methods))

    def on_unload(self, fn):
        self.unload.append(fn)


def _xlsx(hang):
    """Một tệp .xlsx tối giản (chuỗi nội tuyến), đủ để đọc thử."""
    def o(c, r, v):
        ref = chr(65 + c) + str(r)
        return f'<c r="{ref}" t="inlineStr"><is><t>{v}</t></is></c>'
    dong = "".join(f'<row r="{r}">' + "".join(o(c, r, v) for c, v in enumerate(h)) + "</row>"
                   for r, h in enumerate(hang, start=1))
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rns = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns} {rns}><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="x" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{dong}</sheetData></worksheet>")
    return b.getvalue()


def _nap(tmp: Path):
    import yaml  # noqa: F401  (nen.py cần)
    for m in [m for m in sys.modules if m == TEN or m.startswith(TEN + ".")]:
        sys.modules.pop(m)
    spec = importlib.util.spec_from_file_location(TEN, str(GOC / "plugin.py"), submodule_search_locations=[str(GOC)])
    m = importlib.util.module_from_spec(spec)
    sys.modules[TEN] = m
    spec.loader.exec_module(m)
    # Plugin tìm não ở BRAINS_DIR/"Brain Default" (không theo não của bản nạp), như trên máy FRIDAY.
    nao = tmp / "brains" / "Brain Default"
    os.environ["BRAINS_DIR"] = str(tmp / "brains")
    (nao / "anh").mkdir(parents=True)
    (nao / "anh" / "a.jpg").write_bytes(b"\xff\xd8")
    (nao / "Thiên Phúc - PTM" / "chien-dich-cu").mkdir(parents=True)
    (nao / "Thiên Phúc - PTM" / "chien-dich-cu" / "hang-doi.json").write_text(
        json.dumps([{"sdt": "0912000009", "trang_thai": "da_gui"}]), encoding="utf-8")
    ctx = CtxGia(tmp, nao)
    sys.modules[TEN + ".cong_zalo"].CongZalo.ket_noi = lambda self: [{"id": "tk1", "label": "Tâm An", "home": "/x"}]
    m.register(ctx)
    return m, ctx


def _client(ctx):
    from starlette.applications import Starlette
    from starlette.routing import Route
    from starlette.testclient import TestClient

    def boc(h):
        async def ep(request):
            r = h(request, ctx)
            if hasattr(r, "__await__"):
                r = await r
            return r
        return ep
    app = Starlette(routes=[Route("/" + p, boc(h), methods=list(mt)) for p, h, mt in ctx.http])
    return TestClient(app)


def test_luong_trang_tu_tep_toi_duyet():
    if not _co_starlette():
        print("  (bỏ qua: máy này không có starlette)")
        return
    tmp = Path(tempfile.mkdtemp())
    m, ctx = _nap(tmp)
    c = _client(ctx)
    assert c.get("/").status_code == 200 and "Zalo <b>Auto</b>" in c.get("/").text and "Friday Zalo" not in c.get("/").text
    lg = c.get("/logo.svg")
    assert lg.status_code == 200 and lg.headers["content-type"].startswith("image/svg+xml") and b"#190E2C" in lg.content
    assert c.get("/logo-180.png").headers["content-type"] == "image/png"
    tq = c.get("/api/tong-quan").json()
    assert tq["tai_khoan"][0]["conn_id"] == "tk1" and tq["chien_dich"] == []

    tep = _xlsx([["Họ và tên", "Số điện thoại", "Xưng hô"], ["Nguyễn Thị Lan", "912000001", ""],
                 ["Trần Văn Nam", "0912 000 002", "anh"], ["Khách cũ", "0912000009", ""], ["Lỗi", "#ERROR!", ""]])
    r = c.post("/api/xem-truoc-tep", json={"ten": "ds.xlsx", "du_lieu": base64.b64encode(tep).decode()})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["so_moi"] == 2 and d["so_bo"] == 1 and d["so_sai"] == 1, d
    assert "hàng đợi cũ" in d["mau_bo"][0]["ly_do"]

    buoc = [{"noi_dung": "Chào {xung_ho} {ten} ạ."}, {"sau_ngay": 1, "gio": "19:00", "noi_dung": "Ảnh ạ", "anh": ["anh/a.jpg"]}]
    r = c.post("/api/xem-tin", json={"buoc": buoc, "khach": d["mau_moi"][0]})
    assert r.json()["tin"][0] == "Chào chị Lan ạ."
    r = c.post("/api/tao", json={"ma": d["ma"], "ten": "Thử", "tai_khoan": ["tk1"], "ket_ban": True,
                                "loi_moi": "Em là Tâm An", "kiem_cu": True,
                                "buoc": [{"noi_dung": "x"}, {"sau_ngay": 1, "noi_dung": "y", "anh": ["anh/khong.jpg"]}]})
    assert r.status_code == 400 and "Không thấy ảnh" in r.json()["loi"]
    r = c.post("/api/tao", json={"ma": d["ma"], "ten": "Thử", "tai_khoan": ["tk1"], "ket_ban": True,
                                "loi_moi": "Em là Tâm An", "kiem_cu": True, "buoc": buoc})
    assert r.status_code == 200, r.text
    cd = r.json()["id"]
    ct = c.get(f"/api/chien-dich?id={cd}").json()
    assert ct["trang_thai"] == "nhap" and ct["tong"] == 2 and ct["dem"] == {"cho_tra": 2}
    r = c.post("/api/trang-thai", json={"id": cd, "viec": "huy"})
    assert r.status_code == 200
    assert c.post("/api/trang-thai", json={"id": cd, "viec": "duyet_chay"}).status_code == 400   # đã dừng hẳn

    # nhập lại cùng tệp: chiến dịch cũ đã huỷ nên không bỏ ai (chiến dịch huỷ không tính)
    d2 = c.post("/api/xem-truoc-tep", json={"ten": "ds.xlsx", "du_lieu": base64.b64encode(tep).decode()}).json()
    cd2 = c.post("/api/tao", json={"ma": d2["ma"], "ten": "Thử 2", "tai_khoan": ["tk1"], "buoc": buoc}).json()["id"]
    assert c.post("/api/trang-thai", json={"id": cd2, "viec": "duyet_chay"}).json()["trang_thai"] == "chay"
    assert c.post("/api/sua-chien-dich", json={"id": cd2, "ten": "z"}).status_code == 400            # đang chạy
    assert c.post("/api/trang-thai", json={"id": cd2, "viec": "tam_dung"}).json()["trang_thai"] == "tam_dung"
    r = c.get(f"/api/xuat?id={cd2}")
    assert r.status_code == 200 and "Nguyễn Thị Lan" in r.content.decode("utf-8-sig")
    assert c.post("/api/cai-dat", json={"lo_tra": 50}).status_code == 400
    assert c.post("/api/cai-dat", json={"lo_tra": 4, "gio_bat_dau": "08:30"}).json()["cai_dat"]["lo_tra"] == 4
    assert c.post("/api/tai-khoan", json={"conn_id": "tk1", "dung": 1}).json()["tai_khoan"]["dung"] == 1

    # Tiến độ có trong tổng quan và trang chiến dịch; lưu lời tin làm mẫu đã duyệt, xoá mẫu.
    tq = c.get("/api/tong-quan").json()
    hang = [x for x in tq["chien_dich"] if x["id"] == cd2][0]
    assert hang["tien_do"]["phan_tram"] == 0 and hang["tien_do"]["tong"] == 2 and tq["mau"] == []
    ct = c.get(f"/api/chien-dich?id={cd2}").json()
    assert ct["mau_khop"] is None and ct["tien_do"]["cho_tra"] == 2
    r = c.post("/api/luu-mau", json={"id": cd2, "ten": "Mẫu thử"})
    assert r.status_code == 200 and r.json()["mau"]["ten"] == "Mẫu thử", r.text
    assert c.post("/api/luu-mau", json={"id": cd2, "ten": "Mẫu thử"}).status_code == 400          # trùng tên
    assert c.get(f"/api/chien-dich?id={cd2}").json()["mau_khop"]["ten"] == "Mẫu thử"
    mid = r.json()["mau"]["id"]
    assert c.post("/api/xoa-mau", json={"id": mid}).json()["mau"] == []

    # Công cụ cho trợ lý: đủ 5, đọc là readonly, việc làm thay đổi là safe; ngoài lượt của anh thì từ chối.
    assert sorted(ctx.tools) == sorted([("zalo_auto_tinh_hinh", "readonly"), ("zalo_auto_xem_truoc_tep", "readonly"),
                                        ("zalo_auto_tao_chien_dich", "safe"), ("zalo_auto_dieu_khien", "safe"),
                                        ("zalo_auto_luu_mau", "safe")]), ctx.tools
    assert m._la_chu() is False                                       # không có ngữ cảnh lượt: không phải anh
    for fn in ctx.unload:
        fn()


def test_bao_cao_csv_khong_chay_cong_thuc_va_cai_dat_gop_gia_tri_cu():
    if not _co_starlette():
        print("  (bỏ qua: máy này không có starlette)")
        return
    m, ctx = _nap(Path(tempfile.mkdtemp()))
    w = sys.modules[TEN + ".web"]
    kho_m = sys.modules[TEN + ".kho"]
    assert w.o_csv('=HYPERLINK("http://x","Bấm")') == '\'=HYPERLINK("http://x","Bấm")'
    assert w.o_csv("+84912") == "'+84912" and w.o_csv("@a") == "'@a" and w.o_csv(5) == 5 and w.o_csv("Lan") == "Lan"
    try:
        w.kiem_cai_dat({"cach_tin_min": 600}, {"cach_tin_min": 90, "cach_tin_max": 180})
        raise AssertionError("phải báo tối thiểu lớn hơn tối đa đã lưu")
    except kho_m.LoiKho:
        pass
    assert w.kiem_cai_dat({"cach_tin_min": 120}, {"cach_tin_min": 90, "cach_tin_max": 180}) == {"cach_tin_min": 120}


# Cho `python -m unittest discover` (friday/plugins/cai-dat.sh chạy kiểu này trước khi cài).
import unittest as _unittest  # noqa: E402


class KiemThu(_unittest.TestCase):
    pass


for _n, _f in list(globals().items()):
    if _n.startswith("test_") and callable(_f):
        setattr(KiemThu, _n, (lambda f: lambda self: f())(_f))
