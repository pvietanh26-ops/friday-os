"""Trang duyệt `/ext/friday-noi-dung/` và các đường API của nó.

Mọi đường đều KHÔNG công khai: lõi Friday đòi phiên đăng nhập trình duyệt thật trước khi chuyển
request tới đây (server/main.py, plugin_http). Ghi (POST) đi qua hàng rào chống CSRF của lõi.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import fb, lich
from .kho import NHOM_LY_DO, TRANG_THAI, LoiKho

THU_MUC_TRANG = Path(__file__).parent / "trang"
_LOAI_TEP = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".css": "text/css; charset=utf-8"}


def dang_ky(ctx, tao_nghiep_vu) -> None:
    from starlette.responses import FileResponse, JSONResponse, Response

    def _tep(ten):
        def h(request, _ctx):
            p = THU_MUC_TRANG / ten
            return Response(p.read_bytes(), media_type=_LOAI_TEP[p.suffix],
                            headers={"Cache-Control": "no-store"})
        return h

    def _loi(e, code=400):
        return JSONResponse({"loi": str(e)}, status_code=code)

    def _nv():
        nv = tao_nghiep_vu()
        if nv is None:
            raise LoiKho("không xác định được não mặc định")
        return nv

    async def _than(request) -> dict:
        try:
            d = await request.json()
        except (ValueError, json.JSONDecodeError):
            return {}
        return d if isinstance(d, dict) else {}

    async def tong_quan(request, _ctx):
        try:
            nv = _nv()
        except LoiKho as e:
            return _loi(e)
        cfg = nv.dna()
        dem = {k: 0 for k in TRANG_THAI}
        for it in nv.kho.ds():
            dem[it.get("trang_thai", "cho_duyet")] = dem.get(it.get("trang_thai", "cho_duyet"), 0) + 1
        return {"cai_dat": nv.cai_dat(), "dem": dem, "nhan_trang_thai": TRANG_THAI,
                "nhom_ly_do": list(NHOM_LY_DO),
                "dna": {"loi": cfg.get("_loi", ""), "phien_ban": cfg.get("phien_ban"),
                        "trang": cfg.get("trang"), "san_pham": cfg.get("san_pham")},
                "facebook": fb.kiem_ket_noi(), "nao": str(nv.vault.name), "bay_gio": lich.iso(nv.now())}

    async def ds(request, _ctx):
        try:
            nv = _nv()
        except LoiKho as e:
            return _loi(e)
        tt = [x for x in str(request.query_params.get("trang_thai") or "").split(",") if x]
        trang = request.query_params.get("trang") or None
        return {"ds": nv.kho.ds(trang_thai=tt or None, trang=trang)}

    async def anh(request, _ctx):
        try:
            nv = _nv()
            it = nv.kho.doc(str(request.query_params.get("ma") or ""))
        except LoiKho as e:
            return _loi(e)
        if not it or not it.get("anh"):
            return _loi("bài không có ảnh", 404)
        p = nv.kho.trong_nao(it["anh"])
        if not p or not p.is_file() or p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            return _loi("không thấy ảnh", 404)
        return FileResponse(str(p), headers={"Cache-Control": "no-store"})

    async def goi_y_gio(request, _ctx):
        try:
            nv = _nv()
            ma = str(request.query_params.get("ma") or "")
            it = nv.kho.doc(ma)
            if not it:
                raise LoiKho("không có bài")
            cfg, cd = nv.dna(), nv.cai_dat()
            from .nghiep_vu import _ngay
            g = lich.goi_y_gio(cfg["trang"].get(it.get("trang", ""), {}).get("gio_dang", ""),
                               _ngay(it.get("ngay_dang_du_kien")),
                               lambda d: nv._dem_ngay(it.get("trang", ""), d, bo_qua=ma),
                               cd["toi_da_moi_ngay"], nv.now(), cd["gio_yen_lang"])
        except LoiKho as e:
            return _loi(e)
        return {"gio": lich.iso(g) if g else ""}

    def _hanh_dong(fn_ten):
        async def h(request, _ctx):
            d = await _than(request)
            try:
                nv = _nv()
                ma = str(d.get("ma") or "")
                if fn_ten == "duyet":
                    kq = await nv.duyet(ma, str(d.get("gio_dang") or ""), d.get("noi_dung"), d.get("san_pham"),
                                        bool(d.get("xac_nhan_loi_nang")))
                elif fn_ten == "sua":
                    kq = nv.sua(ma, d.get("noi_dung"))
                elif fn_ten == "tra_ve_sua":
                    kq = nv.tra_ve_sua(ma, d.get("nhom"), d.get("ly_do"))
                elif fn_ten == "loai":
                    kq = nv.loai(ma, d.get("nhom"), d.get("ly_do"))
                elif fn_ten == "bo_hen":
                    kq = await nv.bo_hen(ma)
                else:
                    return _loi("không rõ việc", 404)
            except LoiKho as e:
                return _loi(e)
            return {"ok": True, "bai": kq}
        return h

    async def duyet_nhieu(request, _ctx):
        d = await _than(request)
        ds_ma = [str(x) for x in (d.get("ds") or []) if str(x).strip()][:50]
        try:
            nv = _nv()
        except LoiKho as e:
            return _loi(e)
        kq = []
        for ma in ds_ma:
            try:
                r = await nv.duyet(ma)
                kq.append({"ma": ma, "ok": r.get("trang_thai") == "da_hen_gio", "trang_thai": r.get("trang_thai"),
                           "loi": r.get("loi_dang") or ""})
            except LoiKho as e:
                kq.append({"ma": ma, "ok": False, "loi": str(e)})
        return {"ok": True, "ket_qua": kq}

    async def cai_dat(request, _ctx):
        try:
            nv = _nv()
        except LoiKho as e:
            return _loi(e)
        if request.method == "POST":
            d = await _than(request)
            return {"ok": True, "cai_dat": nv.luu_cai_dat(d)}
        return {"cai_dat": nv.cai_dat()}

    async def trang_fb(request, _ctx):
        return await fb.FacebookThat().ds_trang()

    ctx.register_http("", _tep("index.html"))
    ctx.register_http("app.js", _tep("app.js"))
    ctx.register_http("style.css", _tep("style.css"))
    ctx.register_http("api/tong-quan", tong_quan)
    ctx.register_http("api/ds", ds)
    ctx.register_http("api/anh", anh)
    ctx.register_http("api/goi-y-gio", goi_y_gio)
    for duong, ten in (("api/duyet", "duyet"), ("api/sua", "sua"), ("api/tra-ve-sua", "tra_ve_sua"),
                       ("api/loai", "loai"), ("api/bo-hen", "bo_hen")):
        ctx.register_http(duong, _hanh_dong(ten), methods=("POST",))
    ctx.register_http("api/duyet-nhieu", duyet_nhieu, methods=("POST",))
    ctx.register_http("api/cai-dat", cai_dat, methods=("GET", "POST"))
    ctx.register_http("api/trang-fb", trang_fb)
