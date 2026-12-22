"""Cổng FRIDAY: nơi khách đăng nhập, trang quản trị, và đường vào bản FRIDAY riêng của từng khách.

    MIEN              đăng nhập, đặt mật khẩu, trang quản trị
    <slug>.MIEN       chuyển tiếp tới container của đúng khách đó, chỉ khi người mở là tài khoản của khách đó

Phiên ở mỗi tên miền là một cookie riêng (host-only), không có cookie dùng chung cho cả MIEN: trang của khách A không bao giờ
nhận được cookie của khách B hay của trang quản trị. Từ cổng sang tên miền của khách đi bằng vé dùng một lần, hạn 60 giây.
"""
from __future__ import annotations

import asyncio
import html
import json
import os
import re
import time
from contextlib import asynccontextmanager
from urllib.parse import quote, urlsplit

import httpx
from fastapi import FastAPI, Form, Request, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response, StreamingResponse
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

import ai
import kho as k_
from kho import USD, Kho, Loi

COOKIE_BAN = "javis_session"           # cookie đăng nhập của chính FRIDAY, chỉ cổng giữ
# Webhook và trang chia sẻ: bên ngoài gọi vào mà không đăng nhập. FRIDAY tự kiểm chữ ký hoặc mã của từng đường.
CONG_KHAI = {"/robots.txt", "/whatsapp/webhook", "/messenger/webhook", "/messenger/oauth/callback", "/messenger/privacy",
             "/threads/webhook", "/threads/oauth/callback", "/threads/uninstall", "/threads/delete", "/zalo-oa/webhook",
             "/zalo-oa/oauth/callback", "/wechat/webhook", "/connect/oauth/callback"}
CONG_KHAI_DAU = ("/s/", "/hooks/", "/ext/", "/zalo_verifier")
# Đăng nhập, mật khẩu và cập nhật do cổng lo; để khách đổi trong FRIDAY thì cổng không vào được bản của họ nữa.
CHAN_GHI = ("/auth/", "/update")
BO_HEADER = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer", "transfer-encoding", "upgrade",
             "proxy-connection"}
BAO_VE = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
          # same-origin, không phải no-referrer: no-referrer làm trình duyệt gửi "Origin: null" và form của chính cổng bị chặn.
          "Referrer-Policy": "same-origin", "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}
CSS = """
:root{--nen:#141210;--the:#1e1b18;--chu:#f3ede2;--mo:#b3a996;--vang:#b49060;--vien:#38322b;--do:#e08a78}
@media(prefers-color-scheme:light){:root{--nen:#f7f2e8;--the:#fffdf8;--chu:#241f19;--mo:#6d6353;--vang:#80602f;--vien:#ddd2bf;--do:#a33a26}}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:16px/1.55 'Be Vietnam Pro',system-ui,sans-serif}
main{max-width:1000px;margin:0 auto;padding:32px 16px}main.hep{max-width:420px;padding-top:12vh}h1{font-size:26px;margin:0 0 20px}h2{font-size:18px;margin:0 0 12px}
.the{background:var(--the);border:1px solid var(--vien);border-radius:14px;padding:20px;margin:0 0 16px}label{display:block;margin:0 0 12px;color:var(--mo);font-size:14px}
input{display:block;width:100%;margin-top:4px;padding:10px 12px;border:1px solid var(--vien);border-radius:9px;background:var(--nen);color:var(--chu);font:inherit}
button,.nut{display:inline-block;min-height:42px;padding:8px 16px;border:1px solid var(--vang);border-radius:9px;background:var(--vang);color:var(--nen);font:inherit;font-weight:600;text-decoration:none;cursor:pointer}
button.nhe{background:transparent;color:var(--chu);border-color:var(--vien);font-weight:500}.hang{display:flex;flex-wrap:wrap;gap:8px;align-items:end}.hang form{display:flex;gap:8px;align-items:end;margin:0}
.luoi{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0 16px}.mo{color:var(--mo);font-size:14px}.loi{color:var(--do)}.hang input{width:110px;margin:0}
.dau{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}a{color:var(--vang)}code{overflow-wrap:anywhere}progress{width:100%;accent-color:var(--vang)}
:focus-visible{outline:2px solid var(--vang);outline-offset:2px}
"""
MAY = {"cho": "Đang chuẩn bị", "chay": "Đang chạy", "dung": "Đã dừng", "loi": "Đang lỗi"}


def e(x) -> str:
    return html.escape(str(x), quote=True)


def usd(x: int) -> str:
    return f"{x / USD:,.2f} USD"


def trang(tieu_de: str, than: str, ma: int = 200, hep: bool = True, them: str = "") -> HTMLResponse:
    return HTMLResponse(f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                        f'<meta name="robots" content="noindex">{them}<title>{e(tieu_de)}</title><style>{CSS}</style></head>'
                        f'<body><main class="{"hep" if hep else ""}"><h1>{e(tieu_de)}</h1>{than}</main></body></html>', ma, BAO_VE)


class Phanh:
    """Chặn dò mật khẩu: đếm lần sai trong 15 phút theo email + IP, theo IP, và theo email."""
    TRAN = {"cap": 8, "ip": 40, "email": 60}

    def __init__(self):
        self.d: dict = {}

    def _cac(self, ip, email):
        return (("cap", ip + "|" + email), ("ip", ip), ("email", email))

    def khoa(self, ip: str, email: str) -> bool:
        now = time.time()
        for x in self._cac(ip, email):
            self.d[x] = [t for t in self.d.get(x, ()) if now - t < 900]
            if not self.d[x]:
                del self.d[x]
        return any(len(self.d.get(x, ())) >= self.TRAN[x[0]] for x in self._cac(ip, email))

    def sai(self, ip: str, email: str) -> None:
        if len(self.d) > 50_000:
            now = time.time()
            self.d = {x: v for x, v in self.d.items() if now - v[-1] < 900}
        for x in self._cac(ip, email):
            self.d.setdefault(x, []).append(time.time())


def tao(kho: Kho, mien: str, giao_thuc: str = "https", dich=lambda k: f"http://friday-k-{k['slug']}:7777", client: httpx.AsyncClient | None = None) -> FastAPI:
    mien = mien.lower()
    ten_mien = mien.split(":")[0]
    an_toan = giao_thuc == "https"
    CK = "__Host-friday" if an_toan else "friday"
    goc_cong = f"{giao_thuc}://{mien}"
    phanh, phien_ban, khoa_vao = Phanh(), {}, {}

    @asynccontextmanager
    async def doi(app):
        yield
        await client.aclose()
    client = client or httpx.AsyncClient(timeout=httpx.Timeout(None, connect=5), limits=httpx.Limits(max_connections=None, max_keepalive_connections=100),
                                         follow_redirects=False, trust_env=False)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=doi)

    def dat_cookie(r: Response, ma: str) -> Response:
        r.set_cookie(CK, ma, max_age=k_.HAN_PHIEN, httponly=True, secure=an_toan, samesite="lax", path="/")
        return r

    def goc_khach(k) -> str:
        return f"{giao_thuc}://{k['slug']}.{mien}"

    def slug_cua(host: str) -> str | None:
        """'' là cổng, None là tên miền lạ."""
        h = host.lower().split(":")[0]
        if h == ten_mien:
            return ""
        s = h[:-len(ten_mien) - 1] if h.endswith("." + ten_mien) else ""
        return s if s and k_.SLUG.fullmatch(s) else None

    def ip(r) -> str:
        # Caddy đứng trước ghi địa chỉ thật vào cuối X-Forwarded-For.
        return (r.headers.get("x-forwarded-for", "").split(",")[-1].strip() or (r.client.host if r.client else "?"))[:64]

    # ================= bản FRIDAY của khách =================
    async def vao_ban(k, moi: bool = False) -> str:
        """Phiên của chính FRIDAY trong container, cổng đăng nhập hộ. Khách không thấy mật khẩu này."""
        ch = (k["id"], k["phien_khoa"])
        async with khoa_vao.setdefault(k["id"], asyncio.Lock()):
            if moi:
                phien_ban.pop(ch, None)
            if ch not in phien_ban:
                r = await client.post(dich(k) + "/auth/login", data={"username": "friday", "password": kho.mk_ban(k)}, timeout=15)
                ma = r.cookies.get(COOKIE_BAN)
                if r.status_code != 200 or not ma:
                    raise httpx.HTTPError(f"FRIDAY của {k['slug']} từ chối đăng nhập ({r.status_code})")
                phien_ban[ch] = ma
            return phien_ban[ch]

    def header_gui(nguon, ma: str) -> list:
        ra, ck = [], []
        ket_noi = {x.strip().lower() for x in nguon.headers.get("connection", "").split(",")}
        for t, v in nguon.headers.items():
            if t == "cookie":
                ck += [x.strip() for x in v.split(";") if x.strip().split("=")[0].strip() not in (CK, COOKIE_BAN)]
            elif t not in BO_HEADER and t not in ket_noi and not t.startswith(("x-forwarded-", "sec-websocket-")) and t not in ("forwarded", "x-real-ip"):
                ra.append((t, v))
        if ma:
            ck.append(f"{COOKIE_BAN}={ma}")
        if ck:
            ra.append(("cookie", "; ".join(ck)))
        return ra + [("x-forwarded-for", ip(nguon)), ("x-forwarded-proto", giao_thuc), ("x-forwarded-host", nguon.headers.get("host", ""))]

    def cung_goc(nguon) -> bool:
        o = nguon.headers.get("origin")
        return not o or (urlsplit(o).netloc.lower() == nguon.headers.get("host", "").lower() and urlsplit(o).scheme == giao_thuc)

    def la_cong_khai(p: str) -> bool:
        return p in CONG_KHAI or p.startswith(CONG_KHAI_DAU)

    def chua_san_sang(req, k) -> Response:
        if "text/html" not in req.headers.get("accept", ""):
            return JSONResponse({"error": "FRIDAY đang khởi động"}, 503, headers={"Retry-After": "5"})
        return trang("FRIDAY đang khởi động", '<p>Lần đầu có thể mất vài phút. Trang này tự thử lại.</p>', 503, them='<meta http-equiv="refresh" content="5">')

    async def chuyen(req: Request, slug: str) -> Response:
        k = await asyncio.to_thread(kho.khach_slug, slug)
        if not k:
            return trang("Không tìm thấy địa chỉ này", f'<p><a href="{e(goc_cong)}">Về trang đăng nhập</a></p>', 404)
        p = req.scope["path"]
        if p == "/_cong/vao":
            t = await asyncio.to_thread(kho.dung_ve, req.query_params.get("ve", ""))
            if not t or t["khach_id"] != k["id"] or k["trang_thai"] != "bat":
                return RedirectResponse(goc_cong + "/", 303)
            ma = await asyncio.to_thread(kho.cap_ma, "ban", t["id"], k_.HAN_PHIEN)
            return dat_cookie(RedirectResponse("/", 303, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}), ma)
        t = await asyncio.to_thread(kho.doc_ma, "ban", req.cookies.get(CK, ""))
        chu = bool(t and t["khach_id"] == k["id"])
        if k["trang_thai"] != "bat":
            return trang("Tài khoản đang tạm khóa", "<p>Hãy liên hệ người cung cấp FRIDAY cho bạn.</p>", 403)
        if not chu and not la_cong_khai(p):
            if req.method == "GET" and "text/html" in req.headers.get("accept", ""):
                return RedirectResponse(goc_cong + "/", 303, headers={"Cache-Control": "no-store"})
            return JSONResponse({"error": "unauthorized", "auth_required": True}, 401)
        if chu and req.method not in ("GET", "HEAD", "OPTIONS") and not cung_goc(req):
            if not la_cong_khai(p):
                return JSONResponse({"error": "yêu cầu từ trang khác bị chặn"}, 403)
            chu = False
        if p == "/auth/logout":
            if req.method != "POST":
                return JSONResponse({"error": "method not allowed"}, 405)
            await asyncio.to_thread(kho.dang_xuat, t["id"])
            r = JSONResponse({"ok": True})
            r.delete_cookie(CK, path="/", secure=an_toan, httponly=True, samesite="lax")
            return r
        if req.method not in ("GET", "HEAD") and p.startswith(CHAN_GHI):
            return JSONResponse({"ok": False, "error": "Việc này do cổng FRIDAY quản lý. Hãy liên hệ người cung cấp FRIDAY."}, 403)
        try:
            ma = await vao_ban(k) if chu else ""
            url = httpx.URL(dich(k)).copy_with(raw_path=req.scope["raw_path"] + (b"?" + req.scope["query_string"] if req.scope["query_string"] else b""))
            co_than = "content-length" in req.headers or "transfer-encoding" in req.headers

            async def gui(ma_):
                return await client.send(client.build_request(req.method, url, headers=header_gui(req, ma_), content=req.stream() if co_than else None), stream=True)
            r = await gui(ma)
            if chu and not co_than and (r.status_code == 401 or p == "/auth/status"):
                # Phiên bên trong hết hạn hoặc bản vừa dựng lại: đăng nhập lại một lần.
                than = await r.aread()
                await r.aclose()
                het = r.status_code == 401
                if p == "/auth/status" and not het:
                    try:
                        het = json.loads(than).get("authed") is False
                    except (ValueError, AttributeError):
                        het = False
                if het:
                    r = await gui(await vao_ban(k, True))
                else:
                    return tra(r, iter([than]), giai=True)
            elif chu and r.status_code == 401:
                phien_ban.pop((k["id"], k["phien_khoa"]), None)
        except httpx.HTTPError as x:
            print(f"[cong] {slug}: {type(x).__name__}: {x}", flush=True)
            return chua_san_sang(req, k)

        async def than_ra():
            try:
                async for x in r.aiter_raw():
                    yield x
            finally:
                await asyncio.shield(r.aclose())
        return tra(r, than_ra())

    def tra(r: httpx.Response, than, giai: bool = False) -> Response:
        ra = StreamingResponse(than, r.status_code)
        ket_noi = {x.strip().lower() for x in r.headers.get("connection", "").split(",")}
        dau = []
        for t, v in r.headers.multi_items():
            tl = t.lower()
            if tl in BO_HEADER or tl in ket_noi or (giai and tl in ("content-encoding", "content-length")):
                continue
            if tl == "set-cookie" and (v.split("=")[0].strip() in (CK, COOKIE_BAN) or re.search(r";\s*domain\s*=", v, re.I)):
                continue
            dau.append((tl.encode("latin-1"), v.encode("latin-1")))
        ra.raw_headers = dau
        return ra

    @app.websocket("/{p:path}")
    async def ws(w: WebSocket, p: str):
        slug = slug_cua(w.headers.get("host", ""))
        k = await asyncio.to_thread(kho.khach_slug, slug) if slug else None
        t = await asyncio.to_thread(kho.doc_ma, "ban", w.cookies.get(CK, "")) if k else None
        # Trình duyệt luôn gửi Origin khi mở WebSocket; thiếu hay khác là trang lạ.
        if not k or k["trang_thai"] != "bat" or not t or t["khach_id"] != k["id"] or not w.headers.get("origin") or not cung_goc(w):
            await w.close(1008)
            return
        qs = w.scope["query_string"].decode("latin-1")
        url = "ws" + dich(k)[4:] + quote(w.scope["path"]) + ("?" + qs if qs else "")
        try:
            ma = await vao_ban(k)
            # Hỏi trước xem phiên bên trong còn sống không: WebSocket bị từ chối thì không biết vì sao.
            tt = await client.get(dich(k) + "/auth/status", headers={"cookie": f"{COOKIE_BAN}={ma}"}, timeout=10)
            if tt.json().get("authed") is False:
                ma = await vao_ban(k, True)
            h = [(a, b) for a, b in header_gui(w, ma) if a not in ("host", "origin", "user-agent", "content-length")]
            trong = await connect(url, additional_headers=h, subprotocols=w.scope.get("subprotocols") or None,
                                  max_size=64 * 2**20, open_timeout=15)
        except (httpx.HTTPError, OSError, ValueError, WebSocketException, asyncio.TimeoutError) as x:
            print(f"[cong] ws {slug}: {type(x).__name__}: {x}", flush=True)
            await w.close(1013)
            return
        await w.accept(subprotocol=trong.subprotocol)

        async def vao():
            while True:
                m = await w.receive()
                if m["type"] == "websocket.disconnect":
                    return
                await trong.send(m["text"] if m.get("text") is not None else m["bytes"])

        async def ra():
            async for m in trong:
                await (w.send_text(m) if isinstance(m, str) else w.send_bytes(m))

        async def con_quyen():
            """Khoá khách, đổi mật khẩu hay đăng xuất thì cuộc nối đang mở cũng phải dứt."""
            while True:
                await asyncio.sleep(10)
                t2 = await asyncio.to_thread(kho.doc_ma, "ban", w.cookies.get(CK, ""))
                if not t2 or t2["khach_id"] != k["id"]:
                    return
        viec = [asyncio.create_task(x()) for x in (vao, ra, con_quyen)]
        try:
            await asyncio.wait(viec, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for v in viec:
                v.cancel()
            await asyncio.gather(*viec, return_exceptions=True)
            await trong.close()
            try:
                await w.close()
            except RuntimeError:
                pass

    # ================= trang của cổng =================
    @app.middleware("http")
    async def chia_duong(req: Request, tiep):
        host = req.headers.get("host", "")
        if req.scope["path"] == "/_cong/tls":        # Caddy hỏi trước khi xin chứng chỉ
            s = slug_cua(req.query_params.get("domain", ""))
            co = s == "" or bool(s and await asyncio.to_thread(kho.khach_slug, s))
            return PlainTextResponse("ok" if co else "no", 200 if co else 404)
        if req.scope["path"] == "/_cong/song":
            return PlainTextResponse("ok")
        s = slug_cua(host)
        if s is None:
            return PlainTextResponse("Không có trang này", 404)
        if s:
            return await chuyen(req, s)
        # Tên miền của khách là "cùng site" với cổng, nên SameSite chưa đủ: mọi lệnh ghi phải tới từ đúng trang cổng.
        if req.method not in ("GET", "HEAD") and req.headers.get("origin") != goc_cong:
            return PlainTextResponse("Yêu cầu từ trang khác bị chặn", 403)
        r = await tiep(req)
        # Nút Mở FRIDAY gửi form rồi chuyển sang tên miền của khách, nên form-action phải cho cả bước chuyển đó.
        r.headers["Content-Security-Policy"] = BAO_VE["Content-Security-Policy"].replace("form-action 'self'", f"form-action 'self' {giao_thuc}://*.{mien}")
        return r

    def toi(req: Request):
        return kho.doc_ma("phien", req.cookies.get(CK, ""))

    def form_vao(loi: str = "", ma: int = 200) -> HTMLResponse:
        return trang("Đăng nhập FRIDAY", (f'<p class="loi" role="alert">{e(loi)}</p>' if loi else "") +
                     '<form class="the" method="post" action="/dang-nhap"><label>Email<input name="email" type="email" autocomplete="username" required></label>'
                     '<label>Mật khẩu<input name="mk" type="password" autocomplete="current-password" required></label><button>Đăng nhập</button></form>', ma)

    @app.get("/")
    def nha(req: Request):
        t = toi(req)
        if not t:
            return form_vao()
        if t["quan_tri"]:
            return RedirectResponse("/quan-tri", 303)
        k = kho.khach(t["khach_id"])
        da = kho.da_dung(k["id"])
        mo = ('<form method="post" action="/mo"><button>Mở FRIDAY</button></form>' if k["trang_thai"] == "bat" else
              '<p class="loi">Tài khoản đang tạm khóa. Hãy liên hệ người cung cấp FRIDAY.</p>')
        return trang(f"Chào {k['ten']}", f'<div class="the">{mo}</div><div class="the"><h2>AI tháng này</h2>'
                     f'<progress max="{max(1, k["han_muc"])}" value="{min(da, max(1, k["han_muc"]))}"></progress>'
                     f'<p>Đã dùng {usd(da)} trong {usd(k["han_muc"])}.</p></div>'
                     '<form method="post" action="/dang-xuat"><button class="nhe">Đăng xuất</button></form>')

    def sang_ban(t) -> Response:
        k = kho.khach(t["khach_id"])
        return RedirectResponse(f"{goc_khach(k)}/_cong/vao?ve={kho.cap_ma('ve', t['id'], k_.HAN_VE)}", 303, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})

    @app.post("/dang-nhap")
    def dang_nhap(req: Request, email: str = Form("", max_length=200), mk: str = Form("", max_length=200)):
        i, em = ip(req), email.strip().lower()
        if phanh.khoa(i, em):
            return form_vao("Sai quá nhiều lần. Hãy thử lại sau 15 phút.", 429)
        t = kho.dang_nhap(em, mk)
        if not t:
            phanh.sai(i, em)
            return form_vao("Email hoặc mật khẩu chưa đúng.", 401)
        return dat_cookie(RedirectResponse("/", 303), kho.cap_ma("phien", t["id"], k_.HAN_PHIEN))

    @app.post("/mo")
    def mo(req: Request):
        t = toi(req)
        return sang_ban(t) if t and not t["quan_tri"] and kho.khach(t["khach_id"])["trang_thai"] == "bat" else RedirectResponse("/", 303)

    @app.post("/dang-xuat")
    def dang_xuat(req: Request):
        t = toi(req)
        if t:
            kho.dang_xuat(t["id"])
        r = RedirectResponse("/", 303)
        r.delete_cookie(CK, path="/", secure=an_toan, httponly=True, samesite="lax")
        return r

    def form_mk(ma: str, loi: str = "", so: int = 200) -> HTMLResponse:
        return trang("Đặt mật khẩu", (f'<p class="loi" role="alert">{e(loi)}</p>' if loi else "") +
                     f'<form class="the" method="post" action="/dat-mat-khau"><input type="hidden" name="ma" value="{e(ma)}">'
                     '<label>Mật khẩu mới (từ 10 ký tự)<input name="mk" type="password" minlength="10" autocomplete="new-password" required></label>'
                     '<label>Gõ lại<input name="mk2" type="password" minlength="10" autocomplete="new-password" required></label><button>Lưu mật khẩu</button></form>', so)

    @app.get("/dat-mat-khau")
    def xem_mk(ma: str = ""):
        if not kho.doc_ma("mat_khau", ma):
            return trang("Link không còn dùng được", "<p>Link này đã dùng rồi hoặc hết hạn. Hãy xin link mới.</p>", 410)
        return form_mk(ma)

    @app.post("/dat-mat-khau")
    def luu_mk(ma: str = Form(""), mk: str = Form(""), mk2: str = Form("")):
        if mk != mk2:
            return form_mk(ma, "Hai lần gõ chưa giống nhau.", 400)
        try:
            tid = kho.dat_mat_khau(ma, mk)
        except Loi as x:
            return form_mk(ma, str(x), 400)
        return dat_cookie(RedirectResponse("/", 303), kho.cap_ma("phien", tid, k_.HAN_PHIEN))

    # ---------------- quản trị ----------------
    def link_mk(ma: str) -> str:
        return f"{goc_cong}/dat-mat-khau?ma={ma}"

    def ve_quan_tri(tin: str = "", loi: str = "", ma: int = 200) -> HTMLResponse:
        the = []
        for k in kho.ds_khach():
            i, bat = k["id"], k["trang_thai"] == "bat"
            may = MAY.get(k["may"], k["may"]) if bat else ("Đã đóng" if k["trang_thai"] == "dong" else "Đang khóa")
            luu = time.strftime("%d/%m/%Y %H:%M", time.gmtime(k["sao_luu_luc"] + 7 * 3600)) if k["sao_luu_luc"] else "chưa có"

            def nut(viec, chu, lop="nhe"):
                return f'<form method="post" action="/quan-tri/{i}/{viec}"><button class="{lop}">{chu}</button></form>'
            the.append(f'<section class="the"><div class="dau"><div><h2>{e(k["ten"])}</h2><p class="mo">{e(k["email"])} · {e(k["slug"])}.{e(mien)}</p></div><b>{e(may)}</b></div>'
                       + (f'<p class="loi">{e(k["may_loi"])}</p>' if k["may_loi"] else "") +
                       f'<p>AI tháng này: {usd(k["da_dung"])} trong {usd(k["han_muc"])}. Sao lưu gần nhất: {luu}.</p>'
                       f'<div class="hang"><form method="post" action="/quan-tri/{i}/han-muc"><input name="usd" aria-label="Hạn mức USD mỗi tháng" inputmode="decimal" value="{k["han_muc"] / USD:g}"><button class="nhe">Lưu hạn mức</button></form>'
                       + (nut("khoa", "Khóa") if bat else nut("mo-khoa", "Mở khóa")) + nut("link", "Link đặt mật khẩu") + nut("sao-luu", "Sao lưu ngay") + nut("doi-khoa", "Đổi khóa nội bộ") + '</div></section>')
        return trang("Khách dùng FRIDAY", (f'<div class="the" role="status">{tin}</div>' if tin else "") + (f'<p class="loi" role="alert">{e(loi)}</p>' if loi else "") +
                     '<form class="the" method="post" action="/quan-tri/tao"><h2>Thêm khách</h2><div class="luoi"><label>Tên khách<input name="ten" maxlength="100" required></label>'
                     f'<label>Email<input name="email" type="email" required></label><label>Địa chỉ riêng (.{e(mien)})<input name="slug" pattern="[a-z][a-z0-9-]+" minlength="3" maxlength="30" required></label>'
                     '<label>Hạn mức AI mỗi tháng (USD)<input name="usd" inputmode="decimal" value="5" required></label></div><button>Tạo tài khoản</button></form>'
                     + ("".join(the) or '<p class="mo">Chưa có khách nào.</p>') + '<form method="post" action="/dang-xuat"><button class="nhe">Đăng xuất</button></form>', ma, hep=False)

    def la_quan_tri(req) -> bool:
        t = toi(req)
        return bool(t and t["quan_tri"])

    def doc_usd(x: str) -> int:
        x = x.strip().replace(",", ".")
        if not re.fullmatch(r"\d{1,5}(\.\d{1,4})?", x, re.ASCII):
            raise Loi("Hạn mức là số USD, ví dụ 5 hoặc 12.5.")
        return round(float(x) * USD)

    @app.get("/quan-tri")
    def quan_tri(req: Request):
        return ve_quan_tri() if la_quan_tri(req) else RedirectResponse("/", 303)

    @app.post("/quan-tri/tao")
    def tao_khach(req: Request, ten: str = Form(""), email: str = Form(""), slug: str = Form(""), usd_: str = Form("", alias="usd")):
        if not la_quan_tri(req):
            return RedirectResponse("/", 303)
        try:
            _, ma = kho.tao_khach(slug, ten, email, doc_usd(usd_))
        except Loi as x:
            return ve_quan_tri(loi=str(x), ma=400)
        return ve_quan_tri(f"Đã tạo. Gửi link này cho khách để đặt mật khẩu (dùng một lần, hạn 7 ngày):<br><code>{e(link_mk(ma))}</code>")

    @app.post("/quan-tri/{kid}/{viec}")
    def lam(req: Request, kid: int, viec: str, usd_: str = Form("", alias="usd")):
        if not la_quan_tri(req):
            return RedirectResponse("/", 303)
        k = kho.khach(kid)
        if not k:
            return ve_quan_tri(loi="Không tìm thấy khách này.", ma=404)
        tin = "Đã lưu."
        try:
            if viec == "han-muc":
                kho.dat_han_muc(kid, doc_usd(usd_))
            elif viec == "khoa":
                kho.dat_trang_thai(kid, "khoa")
                tin = f"Đã khóa {e(k['ten'])}. Dữ liệu vẫn giữ nguyên."
            elif viec == "mo-khoa":
                kho.dat_trang_thai(kid, "bat")
                tin = f"Đã mở khóa {e(k['ten'])}."
            elif viec == "doi-khoa":
                kho.doi_khoa(kid)
                tin = "Đang đổi khóa, FRIDAY của khách khởi động lại trong chốc lát."
            elif viec == "sao-luu":
                if k["viec"]:
                    raise Loi("Khách này đang có việc chạy dở, hãy thử lại sau.")
                kho.ghi_viec(kid, "sao-luu")
                tin = "Đã xếp việc sao lưu. FRIDAY của khách dừng vài giây khi chép."
            elif viec == "link":
                tin = f"Link đặt mật khẩu mới (link cũ hết tác dụng):<br><code>{e(link_mk(kho.ma_mat_khau_khach(kid)))}</code>"
            else:
                raise Loi("Không có việc này.")
        except Loi as x:
            return ve_quan_tri(loi=str(x), ma=400)
        return ve_quan_tri(tin)

    return app


async def chay() -> None:
    import uvicorn
    mt = os.environ
    kho = k_.tu_moi_truong()
    kho.don_giu_treo()
    base, khoa = mt["FRIDAY_AI_BASE"].rstrip("/"), mt["FRIDAY_AI_KHOA"]
    models = [x.strip() for x in mt["FRIDAY_AI_MODEL"].split(",") if x.strip()]
    if not models or not khoa:
        raise SystemExit("Cần FRIDAY_AI_MODEL và FRIDAY_AI_KHOA")
    client = httpx.AsyncClient(limits=httpx.Limits(max_connections=None))
    gia = ai.Gia(base, models, json.loads(mt.get("FRIDAY_AI_GIA") or "{}"))
    bang = await gia.lay(client, khoa)
    for m in models:
        if m not in bang:
            print(f"[ai] CHƯA BÁN được model {m}: không thấy giá. Kiểm tra tên model hoặc đặt FRIDAY_AI_GIA.", flush=True)
    chung = dict(host="0.0.0.0", access_log=False, proxy_headers=False, server_header=False, timeout_graceful_shutdown=20)
    cac = [uvicorn.Server(uvicorn.Config(tao(kho, mt["FRIDAY_MIEN"], mt.get("FRIDAY_GIAO_THUC", "https")), port=8080, ws_max_size=64 * 2**20, **chung)),
           uvicorn.Server(uvicorn.Config(ai.tao(kho, base, khoa, gia, client), port=8081, **chung))]
    await asyncio.gather(*(s.serve() for s in cac))


if __name__ == "__main__":
    asyncio.run(chay())
