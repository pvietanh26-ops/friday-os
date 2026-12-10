"""Đường HTTP của plugin, tất cả nằm dưới `/ext/friday-datcarplay/`.

Hai nhóm, tách bạch:
- TRANG ANH ĐẠT (`""`, `app.js`, `style.css`, `api/*`): `public=True, no_cookie=True`. Lõi không đòi đăng nhập FRIDAY và
  GỠ cookie trước khi chuyển tới đây; plugin tự xác thực bằng mã phiên trong header `Authorization: Bearer ...`.
  Trình duyệt không tự gửi header này, nên trang lạ không mượn được phiên (không cần chống CSRF).
- TRANG QUẢN TRỊ (`quan-tri`, `quan-tri.js`, `qt/*`): mặc định của lõi, tức đòi phiên đăng nhập FRIDAY thật
  và đi qua hàng rào CSRF của lõi. Chỉ anh Việt Anh vào được.

Mọi phản hồi của trang anh Đạt mang CSP chặt (chặn mã lạ chạy trên trang) và không cho lưu đệm.
"""
from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path
from typing import Callable

from .kho import CAI_DAT_MAC_DINH, DONG_XE, KET_QUA, USB, KhongThay, LoiKho
from .trich import KIEU_MA
from .xac_thuc import LoiDangNhap

THU_MUC_TRANG = Path(__file__).parent / "trang"
_LOAI_TEP = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' https: data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'; require-trusted-types-for 'script'")
DAU_AN_TOAN = {"Content-Security-Policy": CSP, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
               "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}
TRAN_THAN = 64 * 1024
TRAN_TAI_LEN = 101 * 1024 * 1024

# Cài đặt anh Đạt tự đổi được trên trang của mình (nick Zalo, chat anh Luyện, chat bỏ qua: chỉ trang quản trị).
# Anh tự tạo mã từ 10/12/2026: bỏ các ô về anh Luyện (chat, giá mỗi mã, cách tính phí, kiểu mã, giờ đối chiếu).
CAI_DAT_DAT = ("link_nhom", "gia_ban", "doanh_thu_theo", "nhac_sau_gio", "nhac_cach_ngay", "tu_soan",
               "tran_nhap_moi_gio", "loi_nhac_usb")
CAI_DAT_QUAN_TRI = ("conn_id", "bo_qua_chat", "ai_tu_tra_loi", "bot_ma_chat", "bot_ma_nhom", "mau_xin_ma",
                    "nhom_nhan_ma", "mau_tra_ma", "xin_ma_tu_dong", "tran_ma_moi_ngay", "cho_ma_giay") + CAI_DAT_DAT


def kiem_cai_dat(d: dict, cho_phep) -> dict:
    """Kiểm và chuẩn hoá các khoá cài đặt được phép; khoá lạ bị bỏ, giá trị sai thì LoiKho."""
    ra = {}
    for k in cho_phep:
        if k not in d:
            continue
        v = d[k]
        if k in ("gia_moi_ma", "gia_ban"):
            if v in (None, ""):
                v = None
            else:
                try:
                    v = int(str(v).replace(".", "").replace(",", "").strip())
                except ValueError:
                    raise LoiKho("Giá phải là số (đồng).")
                if not 0 <= v <= 1_000_000_000:
                    raise LoiKho("Giá không hợp lệ.")
        elif k in ("nhac_sau_gio", "nhac_cach_ngay", "tran_nhap_moi_gio", "tran_ma_moi_ngay", "cho_ma_giay"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                raise LoiKho("Giá trị phải là số.")
            tran = {"nhac_sau_gio": (1, 720), "nhac_cach_ngay": (1, 60), "tran_nhap_moi_gio": (1, 200),
                    "tran_ma_moi_ngay": (1, 500), "cho_ma_giay": (30, 1800)}[k]
            v = max(tran[0], min(v, tran[1]))
        elif k in ("tu_soan", "ai_tu_tra_loi", "bot_ma_nhom", "xin_ma_tu_dong"):
            v = bool(v)
        elif k == "kieu_ma":
            if v not in KIEU_MA:
                raise LoiKho("Kiểu mã không hợp lệ.")
        elif k == "tinh_phi_theo":
            if v not in ("ma_khac_nhau", "moi_lan_gui"):
                raise LoiKho("Cách tính phí không hợp lệ.")
        elif k == "doanh_thu_theo":
            if v not in ("ngay_thu", "ngay_cai"):
                raise LoiKho("Cách tính doanh thu không hợp lệ.")
        elif k == "gio_doi_soat":
            v = str(v or "")
            try:
                h, m = (int(x) for x in v.split(":", 1))
                if not (0 <= h <= 23 and 0 <= m <= 59):
                    raise ValueError
            except ValueError:
                raise LoiKho("Giờ đối soát dạng HH:MM.")
            v = f"{h:02d}:{m:02d}"
        elif k == "link_nhom":
            v = str(v or "").strip()
            if v and not (v.startswith("https://zalo.me/") and len(v) <= 200):
                raise LoiKho("Link nhóm phải bắt đầu bằng https://zalo.me/")
        elif k == "loi_nhac_usb":
            v = str(v or "").strip()[:500] or CAI_DAT_MAC_DINH["loi_nhac_usb"]
        elif k == "mau_xin_ma":
            v = str(v or "").strip()[:500]
            if "{vin}" not in v:
                raise LoiKho("Mẫu tin xin mã phải có {vin}.")
        elif k == "mau_tra_ma":
            v = str(v or "").strip()[:1000]
            if "{ma}" not in v:
                raise LoiKho("Mẫu tin trả mã phải có {ma}.")
        elif k in ("conn_id", "luyen_chat", "bot_ma_chat", "nhom_nhan_ma"):
            v = str(v or "").strip()[:80]
        elif k == "bo_qua_chat":
            v = [str(x).strip()[:80] for x in (v or []) if str(x).strip()][:100]
        ra[k] = v
    return ra


def dang_ky(ctx, lay_nv: Callable, lay_xt: Callable) -> None:
    from starlette.responses import JSONResponse, Response

    def _json(d, code=200):
        return JSONResponse(d, status_code=code, headers=DAU_AN_TOAN)

    def _loi(e, code=400):
        return _json({"loi": str(e)}, code)

    def _tep(ten, an_toan=True):
        def h(request, _ctx):
            p = THU_MUC_TRANG / ten
            hd = dict(DAU_AN_TOAN) if an_toan else {"Cache-Control": "no-store"}
            return Response(p.read_bytes(), media_type=_LOAI_TEP[p.suffix], headers=hd)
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

    def _token(request) -> str:
        h = request.headers.get("authorization", "")
        return h[7:].strip() if h[:7].lower() == "bearer " else ""

    def can_dang_nhap(fn):
        """Bọc một API của trang anh Đạt: thiếu hay sai phiên thì 401, lỗi nghiệp vụ thì 400/404."""
        async def h(request, _ctx):
            try:
                ten = lay_xt().kiem_phien(_token(request))
            except Exception:      # noqa: BLE001
                ten = None
            if not ten:
                return _loi("Phiên đăng nhập hết hạn, mời đăng nhập lại.", 401)
            try:
                return _json(await fn(request, ten))
            except KhongThay as e:
                return _loi(e, 404)
            except LoiKho as e:
                return _loi(e, 400)
        return h

    def quan_tri(fn):
        async def h(request, _ctx):
            try:
                kq = await fn(request)
            except KhongThay as e:
                return JSONResponse({"loi": str(e)}, status_code=404)
            except LoiKho as e:
                return JSONResponse({"loi": str(e)}, status_code=400)
            return JSONResponse(kq, headers={"Cache-Control": "no-store"})
        return h

    def _so(request, ten, mac_dinh=0) -> int:
        try:
            return int(request.query_params.get(ten) or mac_dinh)
        except ValueError:
            return mac_dinh

    # ================= TRANG ANH ĐẠT (công khai, tự xác thực) =================
    async def dang_nhap(request, _ctx):
        nv = lay_nv()
        try:
            d = await _than(request)
        except LoiKho as e:
            return _loi(e, 413)
        ip = nv.cong.ip_cua(request)
        try:
            # scrypt tốn ~50ms CPU: chạy ở luồng phụ để không chặn vòng sự kiện của FRIDAY.
            kq = await asyncio.to_thread(lay_xt().dang_nhap, str(d.get("ten") or ""), str(d.get("mk") or ""), ip)
        except LoiDangNhap as e:
            khoa = bool(getattr(e, "khoa_vua_bat", False))
            nv.cong.ghi_bao_mat("plugin_login_failed", ip=ip, ua=request.headers.get("user-agent", ""),
                                user=str(d.get("ten") or "")[:40], chi_tiet="CRM DatCarPlay" + (": khoá 15 phút" if khoa else ""),
                                canh_bao=khoa)
            return _loi(e, 429 if e.cho_giay else 401)
        nv.cong.ghi_bao_mat("plugin_login", ip=ip, ua=request.headers.get("user-agent", ""), user=kq["ten"],
                            chi_tiet="CRM DatCarPlay")
        return _json({"token": kq["token"], "ten": kq["ten"]})

    async def dang_xuat(request, _ctx):
        lay_xt().dang_xuat(_token(request))
        return _json({"ok": True})

    @can_dang_nhap
    async def toi(request, ten):
        nv = lay_nv()
        cd = nv.cd()
        return {"ten": ten, "cai_dat": {k: cd.get(k) for k in CAI_DAT_DAT}, "media": nv.ds_media(),
                "ai_tu_tra_loi": bool(cd.get("ai_tu_tra_loi", True)),
                "da_cau_hinh": bool(cd.get("conn_id")), "co_chat_luyen": bool(cd.get("luyen_chat")),
                "lua_chon": {"dong_xe": list(DONG_XE), "usb": USB, "ket_qua": KET_QUA, "kieu_ma": KIEU_MA}}

    @can_dang_nhap
    async def khach(request, ten):
        return lay_nv().ds_khach(str(request.query_params.get("loc") or "tat_ca"), str(request.query_params.get("q") or "")[:60])

    @can_dang_nhap
    async def chat(request, ten):
        return lay_nv().chat(request.query_params.get("id"), _so(request, "after_id"), _so(request, "before_id"))

    @can_dang_nhap
    async def luu_khach(request, ten):
        d = await _than(request)
        return lay_nv().luu_khach(d.get("id"), {k: v for k, v in d.items() if k != "id"})

    @can_dang_nhap
    async def xin_lai(request, ten):
        d = await _than(request)
        return lay_nv().xin_lai(d.get("id"))

    @can_dang_nhap
    async def them_khach(request, ten):
        return lay_nv().them_khach(await _than(request))

    @can_dang_nhap
    async def an(request, ten):
        d = await _than(request)
        return lay_nv().an_khach(d.get("id"), bool(d.get("an")))

    @can_dang_nhap
    async def soan(request, ten):
        d = await _than(request)
        return await lay_nv().soan(d.get("id"), "nhac_usb" if d.get("kieu") == "nhac_usb" else "thuong", ten)

    @can_dang_nhap
    async def gui(request, ten):
        d = await _than(request)
        return await lay_nv().gui(d.get("id"), d.get("req_id"), d.get("text"), str(d.get("loai") or ""),
                                  bool(d.get("nhac_usb")), ten)

    @can_dang_nhap
    async def che_do(request, ten):
        d = await _than(request)
        return lay_nv().dat_che_do(d.get("id"), str(d.get("che_do") or ""))

    @can_dang_nhap
    async def bo_nhap(request, ten):
        d = await _than(request)
        return await lay_nv().bo_nhap(d.get("id"))

    @can_dang_nhap
    async def gui_media(request, ten):
        d = await _than(request)
        return await lay_nv().gui_media(d.get("id"), d.get("req_id"), d.get("media_id"), ten)

    @can_dang_nhap
    async def doanh_thu(request, ten):
        q = request.query_params
        return lay_nv().doanh_thu(str(q.get("ky") or "hom_nay"), str(q.get("tu") or ""), str(q.get("den") or ""))

    @can_dang_nhap
    async def doi_soat(request, ten):
        d = await _than(request)
        return await lay_nv().doi_soat_ngay(str(d.get("ngay") or ""))

    @can_dang_nhap
    async def ghep_ma(request, ten):
        d = await _than(request)
        return lay_nv().ghep_ma(d.get("ma_id"), d.get("id"))

    @can_dang_nhap
    async def cai_dat(request, ten):
        nv = lay_nv()
        if request.method == "POST":
            nv.kho.luu_cai_dat(kiem_cai_dat(await _than(request), CAI_DAT_DAT))
        cd = nv.cd()
        return {"cai_dat": {k: cd.get(k) for k in CAI_DAT_DAT}}

    @can_dang_nhap
    async def doi_mat_khau(request, ten):
        d = await _than(request)
        await asyncio.to_thread(lay_xt().doi_mat_khau, ten, str(d.get("cu") or ""), str(d.get("moi") or ""))
        return {"ok": True}

    cong_khai = {"public": True, "no_cookie": True}
    ctx.register_http("", _tep("index.html"), **cong_khai)
    ctx.register_http("app.js", _tep("app.js"), **cong_khai)
    ctx.register_http("style.css", _tep("style.css"), **cong_khai)
    ctx.register_http("api/dang-nhap", dang_nhap, methods=("POST",), **cong_khai)
    ctx.register_http("api/dang-xuat", dang_xuat, methods=("POST",), **cong_khai)
    for duong, fn, mt in (("api/toi", toi, ("GET",)), ("api/khach", khach, ("GET",)), ("api/chat", chat, ("GET",)),
                          ("api/luu-khach", luu_khach, ("POST",)), ("api/an", an, ("POST",)),
                          ("api/soan", soan, ("POST",)), ("api/gui", gui, ("POST",)),
                          ("api/bo-nhap", bo_nhap, ("POST",)), ("api/gui-media", gui_media, ("POST",)),
                          ("api/che-do", che_do, ("POST",)), ("api/them-khach", them_khach, ("POST",)),
                          ("api/xin-lai-ma", xin_lai, ("POST",)),
                          ("api/doanh-thu", doanh_thu, ("GET",)), ("api/doi-soat", doi_soat, ("POST",)),
                          ("api/ghep-ma", ghep_ma, ("POST",)), ("api/cai-dat", cai_dat, ("GET", "POST")),
                          ("api/doi-mat-khau", doi_mat_khau, ("POST",))):
        ctx.register_http(duong, fn, methods=mt, **cong_khai)

    # ================= TRANG QUẢN TRỊ (đòi đăng nhập FRIDAY) =================
    @quan_tri
    async def qt_tong_quan(request):
        nv = lay_nv()
        cd = nv.cd()
        conn = str(cd.get("conn_id") or "")
        chat_rieng, bot = [], []
        try:
            nicks = nv.cong.tai_khoan_zalo()
        except Exception as e:      # noqa: BLE001
            nicks, chat_rieng = [], []
            print(f"[friday-datcarplay] đọc nick Zalo lỗi: {type(e).__name__}: {e}")
        tat_ca_chat = []
        if conn:
            try:
                chat_rieng = [{"chat": str(c["external_chat_id"]), "ten": str(c.get("title") or "")}
                              for c in nv.cong.ds_chat(conn, 200)]
                tat_ca_chat = [{"chat": str(c["external_chat_id"]), "ten": str(c.get("title") or ""),
                                "nhom": c.get("chat_type") == "group"} for c in nv.cong.ds_chat_tat_ca(conn, 300)]
                bot = nv.cong.bot_cua_tk(conn)
            except Exception as e:      # noqa: BLE001
                print(f"[friday-datcarplay] đọc chat lỗi: {type(e).__name__}: {e}")
        return {"cai_dat": {k: cd.get(k) for k in CAI_DAT_QUAN_TRI}, "nick": nicks, "chat_rieng": chat_rieng,
                "tat_ca_chat": tat_ca_chat,
                "bot": bot, "nguoi_dung": lay_xt().ds_nguoi_dung(), "media": nv.ds_media(), "kieu_ma": KIEU_MA}

    @quan_tri
    async def qt_cai_dat(request):
        nv = lay_nv()
        moi = kiem_cai_dat(await _than(request), CAI_DAT_QUAN_TRI)
        if moi.get("bot_ma_chat") and not nv.cd().get("bot_ma_chat"):
            moi["xin_ma_tu_luc"] = nv.now()     # mới bật bot mã: không xin hàng loạt cho khách cũ
        nv.kho.luu_cai_dat(moi)
        # Bot tư vấn khách không được trả lời trong chat bot mã và nhóm nhận mã.
        try:
            da_chan = nv.chan_bot_noi_bo()
        except Exception as e:      # noqa: BLE001
            return {"ok": True, "canh_bao": f"Đã lưu, nhưng chưa chặn được bot ở chat bot mã/nhóm: {type(e).__name__}"}
        return {"ok": True, "da_chan": da_chan}

    @quan_tri
    async def qt_nguoi_dung(request):
        d = await _than(request)
        xt = lay_xt()
        viec = str(d.get("viec") or "")
        ten = str(d.get("ten") or "").strip().lower()
        if viec == "dat":
            xt.dat_mat_khau(ten, str(d.get("mk") or ""))
        elif viec == "thu_hoi":
            xt.thu_hoi(ten)
        elif viec == "xoa":
            xt.xoa_nguoi_dung(ten)
        else:
            raise LoiKho("Không rõ việc.")
        return {"ok": True, "nguoi_dung": xt.ds_nguoi_dung()}

    @quan_tri
    async def qt_media(request):
        if int(request.headers.get("content-length") or 0) > TRAN_TAI_LEN:
            raise LoiKho("File quá lớn (tối đa 100 MB).")
        form = await request.form(max_files=1, max_fields=5, max_part_size=TRAN_TAI_LEN)
        f = form.get("tep")
        if f is None or not getattr(f, "filename", ""):
            raise LoiKho("Chưa chọn file.")
        nv = lay_nv()
        nv.media_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=str(nv.media_dir), delete=False, suffix=".tam") as tam:
            while True:
                khoi = await f.read(1024 * 1024)
                if not khoi:
                    break
                tam.write(khoi)
                if tam.tell() > TRAN_TAI_LEN:
                    break
        try:
            return nv.them_media(f.filename, Path(tam.name))
        finally:
            Path(tam.name).unlink(missing_ok=True)

    @quan_tri
    async def qt_media_xoa(request):
        d = await _than(request)
        return lay_nv().xoa_media(d.get("id"))

    # Trang quản trị cũng mang CSP: nó chạy trên tên miền FRIDAY cùng cookie quản trị, và có hiện tên chat Zalo
    # (người ngoài đặt được), nên càng phải chặn mã lạ.
    ctx.register_http("quan-tri", _tep("quan-tri.html"))
    ctx.register_http("quan-tri.js", _tep("quan-tri.js"))
    ctx.register_http("qt/tong-quan", qt_tong_quan)
    ctx.register_http("qt/cai-dat", qt_cai_dat, methods=("POST",))
    ctx.register_http("qt/nguoi-dung", qt_nguoi_dung, methods=("POST",))
    ctx.register_http("qt/media", qt_media, methods=("POST",))
    ctx.register_http("qt/media-xoa", qt_media_xoa, methods=("POST",))
