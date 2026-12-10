"""Đường HTTP của plugin, tất cả nằm dưới `/ext/friday-datcarplay/`.

Hai nhóm, tách bạch:
- TRANG CRM (`""`, `app.js`, `style.css`, `api/*`): `public=True, no_cookie=True`. KHÔNG đăng nhập (anh chốt 10/12/2026:
  ai có link đều xem được). Link mang một khoá dài ngẫu nhiên sau dấu "#" (không bao giờ tới máy chủ khi mở trang, nên
  không nằm trong nhật ký); trang gửi khoá trong header `Authorization: Bearer ...` với mỗi lần gọi API.
  Khoá sửa: xem và sửa (anh Đạt). Khoá xem: chỉ xem (gửi cho đội). Sai khoá thì 401.
- TRANG QUẢN TRỊ (`quan-tri`, `quan-tri.js`, `qt/*`): mặc định của lõi, tức đòi phiên đăng nhập FRIDAY thật và đi qua hàng
  rào CSRF của lõi. Chỉ anh Việt Anh vào được: nhóm Zalo nhận mã, token ZaloBot, link CRM, thử tính mã, sales.

Mọi phản hồi mang CSP chặt (chặn mã lạ chạy trên trang: tên Zalo của người nhắn bot do người ngoài đặt) và không lưu đệm.
"""
from __future__ import annotations

import hmac
import json
import re
import secrets
from pathlib import Path
from typing import Callable, Optional

from .kho import DONG_XE, KET_QUA, MA_TT, SALES_TT, KhongThay, LoiKho

THU_MUC_TRANG = Path(__file__).parent / "trang"
_LOAI_TEP = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'")
DAU_AN_TOAN = {"Content-Security-Policy": CSP, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
               "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}
TRAN_THAN = 64 * 1024

# Cài đặt đổi được bằng link sửa (anh Đạt). Token ZaloBot và khoá link: chỉ trang quản trị.
CAI_DAT_CRM = ("gia_ban", "doanh_thu_theo", "tran_ma_moi_ngay", "mau_tra_ma")
CAI_DAT_XEM = CAI_DAT_CRM + ("link_bot",)
CAI_DAT_QUAN_TRI = ("zalo_bot_token", "nhap_het_han_phut", "link_bot", "nhom_conv", "bot_ma_id") + CAI_DAT_CRM


def kiem_cai_dat(d: dict, cho_phep) -> dict:
    """Kiểm và chuẩn hoá các khoá cài đặt được phép; khoá lạ bị bỏ, giá trị sai thì LoiKho."""
    ra = {}
    for k in cho_phep:
        if k not in d:
            continue
        v = d[k]
        if k == "gia_ban":
            if v in (None, ""):
                v = None
            else:
                try:
                    v = int(str(v).replace(".", "").replace(",", "").strip())
                except ValueError:
                    raise LoiKho("Giá phải là số (đồng).")
                if not 0 <= v <= 1_000_000_000:
                    raise LoiKho("Giá không hợp lệ.")
        elif k in ("tran_ma_moi_ngay", "nhap_het_han_phut"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                raise LoiKho("Giá trị phải là số.")
            lo, hi = {"tran_ma_moi_ngay": (1, 500), "nhap_het_han_phut": (5, 240)}[k]
            v = max(lo, min(v, hi))
        elif k == "doanh_thu_theo":
            if v not in ("ngay_thu", "ngay_cai"):
                raise LoiKho("Cách tính doanh thu không hợp lệ.")
        elif k == "mau_tra_ma":
            v = str(v or "").strip()[:1000]
            if "{ma}" not in v:
                raise LoiKho("Mẫu tin trả mã phải có {ma}.")
        elif k == "link_bot":
            v = str(v or "").strip()[:200]
            if v and not re.fullmatch(r"https://zalo\.me/[A-Za-z0-9_\-./?=&]+", v):
                raise LoiKho("Link bot phải dạng https://zalo.me/...")
        elif k == "nhom_conv":
            try:
                v = int(v or 0)
            except (TypeError, ValueError):
                raise LoiKho("Nhóm không hợp lệ.")
            if v < 0:
                raise LoiKho("Nhóm không hợp lệ.")
        elif k == "bot_ma_id":
            v = str(v or "").strip()
            if v and (len(v) > 40 or not re.fullmatch(r"[A-Za-z0-9_\-]+", v)):
                raise LoiKho("Id bot không hợp lệ.")
        elif k == "zalo_bot_token":
            v = str(v or "").strip()
            if v and (len(v) > 300 or not re.fullmatch(r"[A-Za-z0-9:_\-.]+", v)):
                raise LoiKho("Token ZaloBot không đúng dạng (dán nguyên token từ Zalo Bot Creator).")
        ra[k] = v
    return ra


class KhongDuQuyen(Exception):
    """Link chỉ xem mà gọi việc sửa (403)."""


def khoa_moi() -> str:
    return secrets.token_urlsafe(24)


def dam_bao_khoa(nv) -> dict:
    """Khoá link sửa/xem, tạo lần đầu nếu chưa có."""
    cd = nv.cd()
    moi = {k: khoa_moi() for k in ("khoa_sua", "khoa_xem") if not cd.get(k)}
    if moi:
        cd = nv.kho.luu_cai_dat(moi)
    return {"khoa_sua": cd["khoa_sua"], "khoa_xem": cd["khoa_xem"]}


def quyen_cua(nv, khoa: str) -> Optional[str]:
    """"sua", "xem" hoặc None. So sánh hằng thời gian."""
    khoa = str(khoa or "")
    if len(khoa) < 20:
        return None
    cd = nv.cd()
    if cd.get("khoa_sua") and hmac.compare_digest(khoa, str(cd["khoa_sua"])):
        return "sua"
    if cd.get("khoa_xem") and hmac.compare_digest(khoa, str(cd["khoa_xem"])):
        return "xem"
    return None


def dang_ky(ctx, lay_nv: Callable, cong=None) -> None:
    """`cong`: cong_nhom.CongNhom (chỉ đọc Hộp thư FRIDAY), cho trang quản trị chọn nhóm nhận mã."""
    from starlette.responses import JSONResponse, Response

    def _json(d, code=200):
        return JSONResponse(d, status_code=code, headers=DAU_AN_TOAN)

    def _loi(e, code=400):
        return _json({"loi": str(e)}, code)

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

    def _khoa(request) -> str:
        h = request.headers.get("authorization", "")
        return h[7:].strip() if h[:7].lower() == "bearer " else ""

    def can_khoa(can: str):
        """Bọc một API trang CRM: thiếu/sai khoá thì 401; link chỉ xem mà gọi việc sửa thì 403."""
        def boc(fn):
            async def h(request, _ctx):
                nv = lay_nv()
                try:
                    q = quyen_cua(nv, _khoa(request))
                except Exception:      # noqa: BLE001
                    q = None
                if not q:
                    return _loi("Link không đúng hoặc đã được đổi. Xin anh Đạt link mới.", 401)
                try:
                    if can == "sua" and q != "sua":
                        raise KhongDuQuyen()
                    return _json(await fn(request, nv, q))
                except KhongDuQuyen:
                    return _loi("Link này chỉ để xem, không sửa được.", 403)
                except KhongThay as e:
                    return _loi(e, 404)
                except LoiKho as e:
                    return _loi(e, 400)
            return h
        return boc

    def quan_tri(fn):
        async def h(request, _ctx):
            try:
                kq = await fn(request, lay_nv())
            except KhongThay as e:
                return JSONResponse({"loi": str(e)}, status_code=404, headers=DAU_AN_TOAN)
            except LoiKho as e:
                return JSONResponse({"loi": str(e)}, status_code=400, headers=DAU_AN_TOAN)
            return JSONResponse(kq, headers=DAU_AN_TOAN)
        return h

    def _bot_cong_khai(nv) -> dict:
        tt = nv.trang_thai_bot()
        return {k: tt[k] for k in ("ten_bot", "dang_chay", "co_token", "co_chuong_trinh", "nhom_conv", "doc_nhom")}

    # ================= TRANG CRM (công khai, khoá trong link) =================
    @can_khoa("xem")
    async def toi(request, nv, q):
        cd = nv.cd()
        return {"quyen": q, "cai_dat": {k: cd.get(k) for k in CAI_DAT_XEM}, "bot": _bot_cong_khai(nv),
                "lua_chon": {"dong_xe": list(DONG_XE), "ket_qua": KET_QUA, "ma_tt": MA_TT, "sales_tt": SALES_TT},
                # Link sửa thấy được link chỉ xem để gửi cho đội; link xem không thấy gì thêm.
                "khoa_xem": dam_bao_khoa(nv)["khoa_xem"] if q == "sua" else ""}

    @can_khoa("xem")
    async def ds_ca(request, nv, q):
        return nv.ds_ca(str(request.query_params.get("loc") or "tat_ca"), str(request.query_params.get("q") or "")[:60])

    @can_khoa("sua")
    async def luu_ca(request, nv, q):
        d = await _than(request)
        return nv.luu_ca(d.get("id"), {k: v for k, v in d.items() if k != "id"}, ai="link sửa")

    @can_khoa("sua")
    async def them_ca(request, nv, q):
        return nv.them_ca(await _than(request), ai="Anh Đạt (CRM)")

    @can_khoa("sua")
    async def cap_ma(request, nv, q):
        return nv.cap_ma((await _than(request)).get("id"), ai="link sửa")

    @can_khoa("sua")
    async def an(request, nv, q):
        d = await _than(request)
        return nv.an_ca(d.get("id"), bool(d.get("an")))

    @can_khoa("xem")
    async def doanh_thu(request, nv, q):
        p = request.query_params
        return nv.doanh_thu(str(p.get("ky") or "hom_nay"), str(p.get("tu") or ""), str(p.get("den") or ""))

    @can_khoa("xem")
    async def sales(request, nv, q):
        return {"ds": nv.ds_sales()}

    @can_khoa("sua")
    async def sales_sua(request, nv, q):
        d = await _than(request)
        return {"ds": nv.sua_sales(d.get("user_id"), str(d.get("viec") or ""), str(d.get("ten") or ""), ai="link sửa")}

    @can_khoa("xem")
    async def cai_dat(request, nv, q):
        if request.method == "POST":
            if q != "sua":
                raise KhongDuQuyen()
            nv.kho.luu_cai_dat(kiem_cai_dat(await _than(request), CAI_DAT_CRM))
        cd = nv.cd()
        return {"cai_dat": {k: cd.get(k) for k in CAI_DAT_CRM}}

    cong_khai = {"public": True, "no_cookie": True}
    ctx.register_http("", _tep("index.html"), **cong_khai)
    ctx.register_http("app.js", _tep("app.js"), **cong_khai)
    ctx.register_http("style.css", _tep("style.css"), **cong_khai)
    for duong, fn, mt in (("api/toi", toi, ("GET",)), ("api/ca", ds_ca, ("GET",)),
                          ("api/luu-ca", luu_ca, ("POST",)), ("api/them-ca", them_ca, ("POST",)),
                          ("api/cap-ma", cap_ma, ("POST",)), ("api/an", an, ("POST",)),
                          ("api/doanh-thu", doanh_thu, ("GET",)), ("api/sales", sales, ("GET",)),
                          ("api/sales-sua", sales_sua, ("POST",)), ("api/cai-dat", cai_dat, ("GET", "POST"))):
        ctx.register_http(duong, fn, methods=mt, **cong_khai)

    # ================= TRANG QUẢN TRỊ (đòi đăng nhập FRIDAY) =================
    @quan_tri
    async def qt_tong_quan(request, nv):
        cd = nv.cd()
        khoa = dam_bao_khoa(nv)
        token = str(cd.get("zalo_bot_token") or "")
        return {"cai_dat": {k: cd.get(k) for k in CAI_DAT_QUAN_TRI if k != "zalo_bot_token"},
                "token_duoi": token[-4:] if token else "", "bot": nv.trang_thai_bot(), "khoa": khoa,
                "sales": nv.ds_sales(), "tep_chuong_trinh": str(nv.may.tep)}

    @quan_tri
    async def qt_cai_dat(request, nv):
        d = await _than(request)
        moi = kiem_cai_dat(d, CAI_DAT_QUAN_TRI)
        if moi.get("nhom_conv"):
            if cong is None or not cong.nhom(moi["nhom_conv"]):
                raise LoiKho("Không thấy nhóm Zalo này trong Hộp thư FRIDAY.")
        if "zalo_bot_token" in moi and not moi["zalo_bot_token"] and not d.get("xoa_token"):
            moi.pop("zalo_bot_token")       # ô token để trống: giữ token cũ (trang không bao giờ có token để điền lại)
        nv.kho.luu_cai_dat(moi)
        if "zalo_bot_token" in moi:
            nv.kho.dat_trang_thai(loi="", ten_bot="")
        return {"ok": True}

    _VIEC_NHOM = {"ghi_khach": "Ghi khách", "bo_sung": "Bổ sung khách", "nhap": "Giữ chờ VIN",
                  "ma": "Ghép mã", "ma_trung": "Mã đã có", "ma_chua_ghep": "Có mã, chưa ghép được khách",
                  "bot_dang_tao": "Bot đang tạo gói", "goi": "Nhận gói (mã) của bot",
                  "goi_chua_ghep": "Có gói, chưa ghép được khách",
                  "bot_khong_co_ma": "Tin bot, không thấy mã", "bot_bao_loi": "Bot báo lỗi",
                  "khong_doc_duoc": "Không phải thông tin khách", "sales_bi_chan": "Người đã chặn",
                  "bo_qua": "Bỏ qua (không phải chữ)", "bo_qua_ai": "Bỏ qua (bot tư vấn)"}

    @quan_tri
    async def qt_nhom(request, nv):
        if cong is None:
            raise LoiKho("Không đọc được Hộp thư FRIDAY.")
        conv = int(nv.cd().get("nhom_conv") or 0)
        try:
            ds = cong.ds_nhom()
            nguoi = cong.nguoi_gui(conv) if conv else []
        except Exception as e:      # noqa: BLE001
            raise LoiKho(f"Không đọc được Hộp thư FRIDAY ({type(e).__name__}).")
        gan = []
        for t in nv.kho.tin_gan_day("nhom:", 20):
            viec = str(t.get("ket_qua") or "")
            gan.append({"luc": t["luc"], "viec": _VIEC_NHOM.get(viec.split(":")[0], viec or "Đang xử lý"),
                        "text": str(t.get("text") or "")[:120]})
        return {"ds": ds, "dang_doc": conv, "nguoi_gui": nguoi, "gan_day": gan}

    @quan_tri
    async def qt_doc_lai_nhom(request, nv):
        """Đọc lại nhóm từ đầu (sau khi sửa cách đọc). Khách trùng VIN không bị tạo lại; ô anh Đạt đã sửa không bị ghi đè."""
        conv = int(nv.cd().get("nhom_conv") or 0)
        if not conv:
            raise LoiKho("Chưa chọn nhóm.")
        n = nv.kho.quen_tin("nhom:")
        nv.kho.quen_tin("zmsg:")
        nv.kho.dat_trang_thai(**{f"nhom_sau_{conv}": 0})
        nv.kho.ghi_viec("doc_lai_nhom", f"nhóm {conv}, {n} tin", ai="quản trị")
        return {"ok": True, "so_tin": n}

    @quan_tri
    async def qt_doi_link(request, nv):
        d = await _than(request)
        loai = str(d.get("loai") or "")
        if loai not in ("khoa_sua", "khoa_xem"):
            raise LoiKho("Không rõ link nào.")
        nv.kho.luu_cai_dat({loai: khoa_moi()})
        nv.kho.ghi_viec("doi_link", loai, ai="quản trị")
        return {"khoa": dam_bao_khoa(nv)}

    @quan_tri
    async def qt_thu_ma(request, nv):
        d = await _than(request)
        return nv.thu_tinh_ma(str(d.get("vin") or ""), str(d.get("dong_xe") or ""), d.get("nam_xe"))

    @quan_tri
    async def qt_sales(request, nv):
        d = await _than(request)
        return {"ds": nv.sua_sales(d.get("user_id"), str(d.get("viec") or ""), str(d.get("ten") or ""), ai="quản trị")}

    ctx.register_http("quan-tri", _tep("quan-tri.html"))
    ctx.register_http("quan-tri.js", _tep("quan-tri.js"))
    ctx.register_http("qt/tong-quan", qt_tong_quan)
    ctx.register_http("qt/nhom", qt_nhom)
    ctx.register_http("qt/doc-lai-nhom", qt_doc_lai_nhom, methods=("POST",))
    ctx.register_http("qt/cai-dat", qt_cai_dat, methods=("POST",))
    ctx.register_http("qt/doi-link", qt_doi_link, methods=("POST",))
    ctx.register_http("qt/thu-ma", qt_thu_ma, methods=("POST",))
    ctx.register_http("qt/sales", qt_sales, methods=("POST",))
