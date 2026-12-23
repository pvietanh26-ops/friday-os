"""API trên FRIDAY chủ: quản lý nhân viên (đòi đăng nhập) và một đường công khai cho FRIDAY nhân viên gửi số về.

Đường công khai `api/nv/dong-bo` tự xác thực bằng mã nối (Authorization: Bearer). Mã chỉ gửi được số của chính nó
và đọc được hạn mức của chính nó. Thân tối đa 16 KB, dữ liệu kiểm chặt, sai mã nhiều lần thì chặn một lúc.
"""
from __future__ import annotations

import json
import re
import threading
import time
from collections import defaultdict, deque

from . import so_hoc
from .kho_chu import KhongThay, LoiKho

TRAN_THAN = 16 * 1024
SAI_TOI_DA = 10
CUA_SO_SAI_GIAY = 600
NGAY_CU_NHAT = 60
TOKEN_TOI_DA = 10 ** 12
DAU_AN_TOAN = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
_NGAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class _QuaLon(Exception):
    pass


def ip_cua(request) -> str:
    cf = (request.headers.get("cf-connecting-ip") or "").strip()
    if cf:
        return cf
    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        return xff.split(",")[-1].strip()
    return request.client.host if request.client else "?"


async def _than(request) -> dict:
    b = await request.body()
    if len(b) > TRAN_THAN:
        raise _QuaLon()
    try:
        d = json.loads(b.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        raise LoiKho("Dữ liệu gửi lên không phải JSON.") from None
    if not isinstance(d, dict):
        raise LoiKho("Dữ liệu gửi lên phải là một đối tượng JSON.")
    return d


def _kiem_bao_cao(d: dict, luc: float) -> tuple:
    may_id, dia_chi, ngay, bi_chan = d.get("may_id"), d.get("dia_chi", ""), d.get("ngay"), d.get("bi_chan", False)
    if not isinstance(may_id, str) or not 1 <= len(may_id) <= 200:
        raise LoiKho("may_id không hợp lệ.")
    if not isinstance(dia_chi, str) or len(dia_chi) > 200:
        raise LoiKho("dia_chi không hợp lệ.")
    if not isinstance(bi_chan, bool):
        raise LoiKho("bi_chan phải là true hoặc false.")
    if not isinstance(ngay, dict) or len(ngay) > NGAY_CU_NHAT + 2:
        raise LoiKho("ngay phải là một bảng ngày → số token.")
    som, muon = so_hoc.ngay_cua(luc - NGAY_CU_NHAT * 86400), so_hoc.ngay_cua(luc + 86400)
    sach = {}
    for k, v in ngay.items():
        if not isinstance(k, str) or not _NGAY_RE.match(k) or not som <= k <= muon:
            raise LoiKho("Ngày không hợp lệ hoặc quá cũ.")
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= TOKEN_TOI_DA:
            raise LoiKho("Số token không hợp lệ.")
        sach[k] = v
    return may_id, dia_chi, sach, bi_chan


def dang_ky(ctx, lay_kho, bao, dong_ho=time.time) -> None:
    from starlette.responses import JSONResponse

    def _json(d, ma=200):
        return JSONResponse(d, status_code=ma, headers=DAU_AN_TOAN)

    def api(fn):
        async def h(request, _ctx):
            try:
                kq = await fn(request, lay_kho())
            except _QuaLon:
                return _json({"loi": "Yêu cầu quá lớn."}, 413)
            except KhongThay as e:
                return _json({"loi": str(e)}, 404)
            except LoiKho as e:
                return _json({"loi": str(e)}, 400)
            return kq if hasattr(kq, "status_code") else _json(kq)
        return h

    def _id(d) -> int:
        v = d.get("id")
        if isinstance(v, bool) or not isinstance(v, int):
            raise LoiKho("Thiếu id nhân viên.")
        return v

    # ---------- quản lý (đòi đăng nhập) ----------
    @api
    async def ds(request, kho):
        return {"nhan_vien": kho.danh_sach(dong_ho()), "lien_he": kho.cai_dat()["lien_he"],
                "tuan": so_hoc.tuan_cua(dong_ho()), "lam_moi_luc": so_hoc.het_tuan_luc(so_hoc.tuan_cua(dong_ho()))}

    @api
    async def nhan_vien(request, kho):
        d = await _than(request)
        tran = d.get("tran_tuan", so_hoc.TRAN_MAC_DINH)
        return {"id": kho.them_nhan_vien(d.get("ten", ""), tran)}

    @api
    async def ma_noi(request, kho):
        return {"ma_noi": kho.tao_ma(_id(await _than(request)))}

    @api
    async def thu_hoi(request, kho):
        kho.thu_hoi(_id(await _than(request)))
        return {"ok": True}

    @api
    async def tran(request, kho):
        d = await _than(request)
        kho.doi_tran(_id(d), d.get("tran_tuan"), dong_ho())
        return {"ok": True}

    @api
    async def cong_them(request, kho):
        d = await _than(request)
        kho.cong_them(_id(d), d.get("so_token"), d.get("ghi_chu", ""), dong_ho())
        return {"ok": True}

    @api
    async def xac_nhan_may(request, kho):
        kho.xac_nhan_may(_id(await _than(request)))
        return {"ok": True}

    @api
    async def chi_tiet(request, kho):
        try:
            nv_id = int(request.query_params.get("id", ""))
        except ValueError:
            raise LoiKho("Thiếu id nhân viên.") from None
        return kho.chi_tiet(nv_id, dong_ho())

    @api
    async def cai_dat(request, kho):
        kho.luu_cai_dat((await _than(request)).get("lien_he", ""))
        return {"ok": True, "lien_he": kho.cai_dat()["lien_he"]}

    # ---------- công khai: FRIDAY nhân viên gửi số ----------
    khoa = threading.Lock()
    sai: "defaultdict[str, deque]" = defaultdict(deque)

    def _qua_han_sai(ip: str, luc: float) -> bool:
        with khoa:
            q = sai[ip]
            while q and q[0] < luc - CUA_SO_SAI_GIAY:
                q.popleft()
            return len(q) >= SAI_TOI_DA

    def _ghi_sai(ip: str, luc: float) -> None:
        with khoa:
            sai[ip].append(luc)

    @api
    async def dong_bo(request, kho):
        luc, ip = dong_ho(), ip_cua(request)
        if _qua_han_sai(ip, luc):
            return _json({"loi": "Sai mã quá nhiều lần, thử lại sau."}, 429)
        d = await _than(request)
        auth = request.headers.get("authorization", "")
        ma = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        nv = kho.tim_theo_ma(ma)
        if nv is None:
            _ghi_sai(ip, luc)
            return _json({"loi": "Mã nối không đúng."}, 401)
        if nv["thu_hoi"]:
            return _json({"loi": "Mã nối đã bị thu hồi."}, 403)
        may_id, dia_chi, ngay, bi_chan = _kiem_bao_cao(d, luc)
        may = kho.kiem_may(nv["id"], may_id)
        if may != "ok":
            if may == "may_la_moi":
                bao(f"FRIDAY của {nv['ten']} vừa báo số từ một máy khác. Vào trang Hạn mức để xác nhận "
                    "nếu đúng là máy mới.")
            return _json({"loi": "may_la"}, 409)
        if kho.ghi_bao_cao(nv["id"], ngay, luc, dia_chi, bi_chan):
            bao(f"{nv['ten']} đã hết hạn mức token tuần này.")
        return kho.han_muc_cho(nv["id"], luc)

    ctx.register_http("api/ds", ds)
    ctx.register_http("api/nhan-vien", nhan_vien, methods=("POST",))
    ctx.register_http("api/ma-noi", ma_noi, methods=("POST",))
    ctx.register_http("api/thu-hoi", thu_hoi, methods=("POST",))
    ctx.register_http("api/tran", tran, methods=("POST",))
    ctx.register_http("api/cong-them", cong_them, methods=("POST",))
    ctx.register_http("api/xac-nhan-may", xac_nhan_may, methods=("POST",))
    ctx.register_http("api/chi-tiet", chi_tiet)
    ctx.register_http("api/cai-dat", cai_dat, methods=("POST",))
    ctx.register_http("api/nv/dong-bo", dong_bo, methods=("POST",), public=True, no_cookie=True)
