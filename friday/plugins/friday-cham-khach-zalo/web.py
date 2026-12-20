"""Trang Zalo Auto: `/ext/friday-cham-khach-zalo/` (chỉ chủ FRIDAY đã đăng nhập; lõi FRIDAY lo đăng nhập và CSRF).

Không có đường nào công khai. Trang không bao giờ nhận hay trả mật khẩu, mã phiên Zalo.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import time
from pathlib import Path
from typing import Callable

from .kho import CAI_DAT_MAC_DINH, KET_THUC, TRANG_THAI, TT_CHIEN_DICH, KhongThay, LoiKho
from . import nguon, tien_do
from .nen import doc_trang_thai

THU_MUC_TRANG = Path(__file__).parent / "trang"
_LOAI_TEP = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
DAU_AN_TOAN = {"Content-Security-Policy": CSP, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
               "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}
TRAN_THAN = 22 * 1024 * 1024          # tệp 15 MB thành base64


def _so(v, nho, lon, ten):
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise LoiKho(f"{ten} phải là số.")
    if n < nho or n > lon:
        raise LoiKho(f"{ten} phải trong khoảng {nho} đến {lon}.")
    return n


def kiem_cai_dat(d: dict, hien_tai: dict = None) -> dict:
    import re
    ra = {}
    if "goc_nao" in d:
        g = str(d["goc_nao"] or "").strip()
        if g and not (Path(g).is_absolute() and Path(g).is_dir()):
            raise LoiKho("Thư mục não không có trên máy FRIDAY.")
        ra["goc_nao"] = g
    if "dung_tat_ca" in d:
        ra["dung_tat_ca"] = 1 if d["dung_tat_ca"] else 0
    if "nghi_chu_nhat" in d:
        ra["nghi_chu_nhat"] = 1 if d["nghi_chu_nhat"] else 0
    for k in ("gio_bat_dau", "gio_ket_thuc"):
        if k in d:
            v = str(d[k] or "").strip()
            if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
                raise LoiKho("Giờ viết dạng 08:00.")
            ra[k] = v
    if "cach_tin_min" in d:
        ra["cach_tin_min"] = _so(d["cach_tin_min"], 45, 3600, "Khoảng cách tối thiểu giữa hai tin (giây)")
    if "cach_tin_max" in d:
        ra["cach_tin_max"] = _so(d["cach_tin_max"], 45, 7200, "Khoảng cách tối đa giữa hai tin (giây)")
    if "lo_tra" in d:
        ra["lo_tra"] = _so(d["lo_tra"], 1, 20, "Số điện thoại tra một lần")
    if "cach_tra_phut" in d:
        ra["cach_tra_phut"] = _so(d["cach_tra_phut"], 15, 1440, "Khoảng cách giữa hai lần tra (phút)")
    gop = {**(hien_tai or {}), **ra}
    if gop.get("cach_tin_min") and gop.get("cach_tin_max") and float(gop["cach_tin_min"]) > float(gop["cach_tin_max"]):
        raise LoiKho("Khoảng cách tối thiểu lớn hơn tối đa.")
    return ra


def dang_ky(ctx, lay_kho: Callable, cong, hop_thu, lay_may: Callable, goc_nao: Callable) -> None:
    from starlette.responses import JSONResponse, Response

    def _tep(ten):
        def h(request, _ctx):
            p = THU_MUC_TRANG / ten
            return Response(p.read_bytes(), media_type=_LOAI_TEP[p.suffix], headers=dict(DAU_AN_TOAN))
        return h

    async def _than(request) -> dict:
        b = await request.body()
        if len(b) > TRAN_THAN:
            raise LoiKho("Yêu cầu quá lớn.")
        try:
            d = json.loads(b.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
        return d if isinstance(d, dict) else {}

    def api(fn):
        async def h(request, _ctx):
            try:
                kq = await fn(request, lay_kho())
            except KhongThay as e:
                return JSONResponse({"loi": str(e)}, status_code=404, headers=DAU_AN_TOAN)
            except LoiKho as e:
                return JSONResponse({"loi": str(e)}, status_code=400, headers=DAU_AN_TOAN)
            if isinstance(kq, Response):
                return kq
            return JSONResponse(kq, headers=DAU_AN_TOAN)
        return h

    def _ket_noi():
        try:
            return cong.ket_noi()
        except Exception:  # noqa: BLE001
            return []

    def _conn(conn_id: str) -> dict:
        for c in _ket_noi():
            if c["id"] == conn_id:
                return c
        raise LoiKho("Không thấy tài khoản Zalo này (chưa kết nối hoặc đang tắt).")

    def _tom_tat_cd(kho, c: dict) -> dict:
        dem = kho.dem_khach(c["id"])
        return {"id": c["id"], "ten": c["ten"], "trang_thai": c["trang_thai"],
                "trang_thai_chu": TT_CHIEN_DICH.get(c["trang_thai"], c["trang_thai"]),
                "tai_khoan": c["tai_khoan"], "so_buoc": len(c["buoc"]), "dem": dem, "tong": sum(dem.values()),
                "tao_luc": c["tao_luc"], "duyet_luc": c["duyet_luc"], "ghi_chu": c["ghi_chu"],
                "tien_do": tien_do.tong_hop(kho, c)}

    # ---------------- tổng quan, cài đặt ----------------
    @api
    async def tong_quan(request, kho):
        from .may_gui import dau_ngay
        hom_nay = dau_ngay(time.time())
        tk = []
        for c in _ket_noi():
            r = kho.dam_bao_tai_khoan(c["id"], c.get("label") or c["id"])
            tk.append({**r, "gui_hom_nay": kho.dem_trong_ngay(c["id"], "gui", hom_nay),
                       "tra_hom_nay": kho.dem_trong_ngay(c["id"], "tra", hom_nay)})
        return {"cai_dat": kho.cai_dat(), "mac_dinh": CAI_DAT_MAC_DINH, "tai_khoan": tk,
                "chien_dich": [_tom_tat_cd(kho, c) for c in kho.ds_chien_dich()],
                "trang_thai_khach": TRANG_THAI, "ket_thuc": list(KET_THUC), "may": doc_trang_thai(ctx.data_dir),
                "mau": kho.ds_mau(), "bat": True}

    @api
    async def cai_dat(request, kho):
        return {"cai_dat": kho.luu_cai_dat(kiem_cai_dat(await _than(request), kho.cai_dat()))}

    @api
    async def tai_khoan(request, kho):
        d = await _than(request)
        cid = str(d.get("conn_id") or "")
        if not kho.tai_khoan(cid):
            raise KhongThay("Không có tài khoản này.")
        moi = {}
        if "dung" in d:
            moi["dung"] = 1 if d["dung"] else 0
            if not moi["dung"]:
                moi.update(ly_do="", loi_lien_tiep=0)
        if "tran_gui" in d:
            moi["tran_gui"] = _so(d["tran_gui"], 0, 200, "Trần tin mỗi ngày")
        if "tran_tra" in d:
            moi["tran_tra"] = _so(d["tran_tra"], 0, 100, "Trần số tra mỗi ngày")
        if d.get("het_nghi"):
            moi.update(nghi_gui_den=0, nghi_tra_den=0, nghi_kb_den=0, ly_do="")
        return {"tai_khoan": kho.sua_tai_khoan(cid, **moi)}

    # ---------------- nhập danh sách ----------------
    @api
    async def xem_truoc_tep(request, kho):
        d = await _than(request)
        try:
            du_lieu = base64.b64decode(str(d.get("du_lieu") or ""), validate=True)
        except ValueError:
            raise LoiKho("Tệp gửi lên bị hỏng, chọn lại tệp.")
        from .doc_tep import LoiTep
        try:
            ban = nguon.xem_truoc_tep(kho, goc_nao(), str(d.get("ten") or "danh-sach.xlsx")[:120], du_lieu)
        except LoiTep as e:
            raise LoiKho(str(e))
        return {"ma": nguon.cat_nhap(ctx.data_dir, ban), **_gon(ban)}

    @api
    async def nhom(request, kho):
        cid = str(request.query_params.get("conn_id") or "")
        _conn(cid)
        return {"nhom": hop_thu.nhom(cid)}

    @api
    async def xem_truoc_nguon(request, kho):
        d = await _than(request)
        cid, loai = str(d.get("conn_id") or ""), str(d.get("loai") or "")
        conn = _conn(cid)
        if loai == "nhom":
            nhom_id = str(d.get("nhom_id") or "").strip()
            if not nhom_id.isdigit():
                raise LoiKho("Chọn nhóm Zalo.")
            ds, loi = await cong.thanh_vien_nhom(conn, nhom_id)
            if loi:
                raise LoiKho(f"Không đọc được thành viên nhóm: {loi}")
            minh = cong.uid_minh(cid) if hasattr(cong, "uid_minh") else ""
            ds = [x for x in ds if not minh or x["uid"] != minh]
            ban = nguon.xem_truoc_uid(kho, cid, "nhom", str(d.get("ten_nhom") or nhom_id), ds, bo_kiem_cu=False)
        elif loai == "hop_thu":
            ngay = _so(d.get("ngay") or 30, 1, 365, "Số ngày")
            ds = hop_thu.khach_da_nhan(cid, time.time() - ngay * 86400)
            ban = nguon.xem_truoc_uid(kho, cid, "hop_thu", f"khách nhắn riêng {ngay} ngày qua", ds, bo_kiem_cu=True)
        elif loai == "loi_moi":
            ds, loi = await cong.loi_moi_ket_ban(conn)
            if loi:
                raise LoiKho(f"Không đọc được lời mời kết bạn: {loi}")
            ban = nguon.xem_truoc_uid(kho, cid, "loi_moi", "người đang gửi lời mời kết bạn", ds, bo_kiem_cu=True)
        else:
            raise LoiKho("Nguồn không hợp lệ.")
        return {"ma": nguon.cat_nhap(ctx.data_dir, ban), **_gon(ban)}

    @api
    async def tao(request, kho):
        d = await _than(request)
        ban = nguon.lay_nhap(ctx.data_dir, str(d.get("ma") or ""))
        buoc = nguon.kiem_buoc(d.get("buoc"))
        thieu = nguon.kiem_anh_ton_tai(goc_nao(), buoc)
        if thieu:
            raise LoiKho("Không thấy ảnh trong não: " + ", ".join(thieu[:3]))
        tk = [str(x) for x in (d.get("tai_khoan") or []) if str(x)]
        co = {c["id"] for c in _ket_noi()}
        if any(t not in co for t in tk):
            raise LoiKho("Có tài khoản Zalo không còn kết nối.")
        cd_id = nguon.tao_tu_nhap(kho, ban, d.get("ten"), tk, bool(d.get("ket_ban")), str(d.get("loi_moi") or ""),
                                  bool(d.get("kiem_cu", True)), buoc)
        nguon.bo_nhap(ctx.data_dir, str(d.get("ma")))
        return {"id": cd_id}

    # ---------------- chiến dịch ----------------
    @api
    async def chien_dich(request, kho):
        p = request.query_params
        c = kho.chien_dich(int(p.get("id") or 0))
        tt = str(p.get("loc") or "")
        if tt and tt not in TRANG_THAI:
            tt = ""
        mk = kho.mau_khop(c)
        return {**_tom_tat_cd(kho, c), "buoc": c["buoc"], "ket_ban": c["ket_ban"], "loi_moi": c["loi_moi"],
                "kiem_cu": c["kiem_cu"], "mau_khop": {"id": mk["id"], "ten": mk["ten"]} if mk else None,
                "khach": kho.ds_khach(c["id"], tt, str(p.get("q") or "")[:60], gioi_han=500),
                "su_kien": kho.su_kien(60, cd_id=c["id"])}

    @api
    async def sua_chien_dich(request, kho):
        d = await _than(request)
        c = kho.chien_dich(int(d.get("id") or 0))
        if c["trang_thai"] not in ("nhap", "tam_dung"):
            raise LoiKho("Tạm dừng chiến dịch trước khi sửa.")
        moi = {}
        if "ten" in d:
            moi["ten"] = str(d["ten"] or "").strip()[:120] or c["ten"]
        if "buoc" in d:
            moi["buoc"] = nguon.kiem_buoc(d["buoc"])
            thieu = nguon.kiem_anh_ton_tai(goc_nao(), moi["buoc"])
            if thieu:
                raise LoiKho("Không thấy ảnh trong não: " + ", ".join(thieu[:3]))
            if len(moi["buoc"]) < max([int(k["da_gui"]) for k in kho.ds_khach(c["id"], gioi_han=100000)] or [0]):
                raise LoiKho("Có khách đã nhận nhiều bước hơn số bước mới. Không bớt bước được.")
        if "ket_ban" in d:
            moi["ket_ban"] = 1 if d["ket_ban"] else 0
        if "loi_moi" in d:
            moi["loi_moi"] = str(d["loi_moi"] or "").strip()[:150]
        if "kiem_cu" in d:
            moi["kiem_cu"] = 1 if d["kiem_cu"] else 0
        if moi:
            moi["duyet_luc"] = 0          # sửa nội dung thì phải duyệt lại
            if c["trang_thai"] == "tam_dung":
                moi["trang_thai"] = "nhap"
        return _tom_tat_cd(kho, kho.sua_chien_dich(c["id"], **moi))

    @api
    async def trang_thai_cd(request, kho):
        d = await _than(request)
        c = kho.chien_dich(int(d.get("id") or 0))
        viec = str(d.get("viec") or "")
        if viec == "duyet_chay":
            if c["trang_thai"] not in ("nhap", "tam_dung"):
                raise LoiKho("Chiến dịch không ở trạng thái chờ duyệt.")
            if not c["buoc"]:
                raise LoiKho("Chiến dịch chưa có bước tin.")
            thieu = nguon.kiem_anh_ton_tai(goc_nao(), c["buoc"])
            if thieu:
                raise LoiKho("Không thấy ảnh trong não: " + ", ".join(thieu[:3]))
            c = kho.sua_chien_dich(c["id"], trang_thai="chay", duyet_luc=c["duyet_luc"] or time.time())
        elif viec == "tam_dung":
            if c["trang_thai"] != "chay":
                raise LoiKho("Chiến dịch không chạy.")
            c = kho.sua_chien_dich(c["id"], trang_thai="tam_dung")
        elif viec == "huy":
            if c["trang_thai"] == "chay":
                raise LoiKho("Tạm dừng trước rồi mới dừng hẳn.")
            c = kho.sua_chien_dich(c["id"], trang_thai="huy")
        else:
            raise LoiKho("Việc không hợp lệ.")
        return _tom_tat_cd(kho, c)

    # ---------------- mẫu tin đã duyệt (trợ lý chỉ chạy theo các mẫu này) ----------------
    @api
    async def luu_mau(request, kho):
        """Anh lưu lời tin của một chiến dịch thành mẫu đã duyệt (bấm trên trang = anh duyệt)."""
        d = await _than(request)
        c = kho.chien_dich(int(d.get("id") or 0))
        if not c["buoc"]:
            raise LoiKho("Chiến dịch chưa có bước tin.")
        mau_id = kho.luu_mau(d.get("ten") or c["ten"], c["tai_khoan"], c["ket_ban"], c["loi_moi"], c["kiem_cu"],
                             c["buoc"], f"trang (chiến dịch {c['id']})")
        return {"mau": kho.mau_duyet(mau_id)}

    @api
    async def xoa_mau(request, kho):
        d = await _than(request)
        kho.xoa_mau(int(d.get("id") or 0))
        return {"mau": kho.ds_mau()}

    @api
    async def sua_khach(request, kho):
        d = await _than(request)
        k = kho.khach(int(d.get("id") or 0))
        viec = str(d.get("viec") or "")
        if viec == "bo":
            if k["trang_thai"] in ("xong", "tra_loi"):
                raise LoiKho("Khách này đã xong.")
            return kho.sua_khach(k["id"], trang_thai="bo", ly_do="Anh bỏ khách này")
        if viec == "cho_gui":
            return nguon.mo_lai_khach(kho, k["id"], bool(d.get("da_kiem_zalo")))
        if viec == "xung_ho":
            from .doc_tep import XUNG_HO, chuan_ten
            xh = str(d.get("xung_ho") or "").strip().lower()
            if xh not in XUNG_HO:
                raise LoiKho("Xưng hô không hợp lệ.")
            if int(k["da_gui"] or 0) > 0:
                raise LoiKho("Khách đã nhận tin, không đổi xưng hô giữa chừng.")
            return kho.sua_khach(k["id"], xung_ho=xh, ten_goi="" if xh == "anh chị" else chuan_ten(d.get("ten_goi")))
        raise LoiKho("Việc không hợp lệ.")

    @api
    async def xem_tin(request, kho):
        """Xem trước lời tin đã điền cho một khách (để anh duyệt)."""
        from .mau import dien
        d = await _than(request)
        buoc = nguon.kiem_buoc(d.get("buoc"))
        k = d.get("khach") if isinstance(d.get("khach"), dict) else {}
        return {"tin": [dien(b["noi_dung"], k) for b in buoc]}

    @api
    async def xuat(request, kho):
        c = kho.chien_dich(int(request.query_params.get("id") or 0))
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["STT", "Họ tên", "Số điện thoại", "Tên Zalo", "Xưng hô", "Nguồn", "Trạng thái", "Số bước đã gửi",
                    "Gửi lần đầu", "Gửi lần cuối", "Kết bạn", "Ghi chú"])
        from .may_gui import _dt
        fmt = lambda t: _dt(float(t)).strftime("%d/%m/%Y %H:%M") if t else ""  # noqa: E731
        for k in kho.ds_khach(c["id"], gioi_han=100000):
            w.writerow([o_csv(x) for x in (
                k["thu_tu"], k["ten"], k["sdt"], k["zalo_ten"], k["xung_ho"], k["nguon"],
                TRANG_THAI.get(k["trang_thai"], k["trang_thai"]), k["da_gui"], fmt(k["gui_dau"]),
                fmt(k["gui_cuoi"]), k["ket_ban"], k["ly_do"])])
        ten = f"cham-khach-zalo-{c['id']}.csv"
        return Response(("﻿" + buf.getvalue()).encode("utf-8"), media_type="text/csv; charset=utf-8",
                        headers={**DAU_AN_TOAN, "Content-Disposition": f'attachment; filename="{ten}"'})

    ctx.register_http("", _tep("index.html"))
    ctx.register_http("app.js", _tep("app.js"))
    ctx.register_http("style.css", _tep("style.css"))
    ctx.register_http("logo.svg", _tep("logo.svg"))
    ctx.register_http("logo-180.png", _tep("logo-180.png"))
    for duong, fn, mt in (("api/tong-quan", tong_quan, ("GET",)), ("api/cai-dat", cai_dat, ("POST",)),
                          ("api/tai-khoan", tai_khoan, ("POST",)), ("api/xem-truoc-tep", xem_truoc_tep, ("POST",)),
                          ("api/nhom", nhom, ("GET",)), ("api/xem-truoc-nguon", xem_truoc_nguon, ("POST",)),
                          ("api/tao", tao, ("POST",)), ("api/chien-dich", chien_dich, ("GET",)),
                          ("api/sua-chien-dich", sua_chien_dich, ("POST",)),
                          ("api/trang-thai", trang_thai_cd, ("POST",)), ("api/sua-khach", sua_khach, ("POST",)),
                          ("api/xem-tin", xem_tin, ("POST",)), ("api/xuat", xuat, ("GET",)),
                          ("api/luu-mau", luu_mau, ("POST",)), ("api/xoa-mau", xoa_mau, ("POST",))):
        ctx.register_http(duong, fn, methods=mt)


def o_csv(v):
    """Ô báo cáo CSV: chữ bắt đầu bằng = + - @ (tên Zalo người lạ, lỗi Zalo) thêm dấu nháy đơn để Excel, Sheets
    không chạy như công thức. Số giữ nguyên."""
    if isinstance(v, (int, float)):
        return v
    s = str(v or "")
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def _gon(ban: dict) -> dict:
    """Bản xem trước gửi về trang: đủ để anh xem, không gửi cả nghìn dòng."""
    return {"nguon": ban["nguon"], "ten_nguon": ban.get("ten_nguon"), "so_moi": len(ban["khach"]),
            "so_bo": len(ban["bo"]), "so_sai": len(ban["sai"]), "trung_trong_tep": ban.get("trung_trong_tep", 0),
            "tong_dong": ban.get("tong_dong", 0), "cot": ban.get("cot", {}),
            "mau_moi": ban["khach"][:30], "mau_bo": ban["bo"][:30], "mau_sai": ban["sai"][:30],
            "dem_xung_ho": _dem(ban["khach"], "xung_ho")}


def _dem(ds, k):
    ra = {}
    for x in ds:
        ra[x.get(k) or ""] = ra.get(x.get(k) or "", 0) + 1
    return ra
