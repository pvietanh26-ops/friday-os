"""FRIDAY OS - plugin "Quản trị token" (31/12/2026). Số liệu do friday-token-admin.service gom, plugin chỉ đọc trang đã
dựng, lưu ngưỡng và báo. Không có đường nào tới bản FRIDAY của khách."""
from __future__ import annotations

import asyncio
import fcntl
import json
import sys
import threading
from pathlib import Path

for _m in [m for m in list(sys.modules) if m.startswith(__name__.rsplit(".", 1)[0] + ".") and m != __name__]:
    sys.modules.pop(_m, None)

from . import nguong  # noqa: E402

TRANG = Path("/opt/friday-os/brains/Brain Default/exports/token-ten-mien/index.html")
DAU = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
       "X-Frame-Options": "SAMEORIGIN", "X-Robots-Tag": "noindex, nofollow"}
CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; "
       "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'")


def la_chu(request) -> bool:
    import identity
    return bool(identity.of(request).is_owner)


def bao(cau: str) -> None:
    import inbox
    inbox.add(cau, kind="system", source="friday-quan-tri-token", title="Ngưỡng token", user_id="owner")


def doc_nhom(tep: Path) -> dict:
    """{"conn_id", "thread_id", "ten"} của nhóm Zalo nhận báo. Không có tệp là chưa bật, chỉ báo ở chuông."""
    try:
        d = json.loads(tep.read_text(encoding="utf-8"))
        return {k: str(d[k]) for k in ("conn_id", "thread_id", "ten")}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def gui_nhom(nhom: dict, cau: str) -> str:
    """Gửi một tin vào nhóm, trả câu lỗi (rỗng là đã gửi). Không gửi lại: quá giờ có thể là tin đã đi."""
    import zalo_cli
    import zalo_personal_channel as zc
    conn = next((c for c in zalo_cli.connections() if c.get("id") == nhom["conn_id"] and c.get("home")), None)
    if not conn:
        return "nick Zalo gửi báo không còn kết nối"
    zc.ghi_da_gui(nhom["conn_id"], nhom["thread_id"], cau)
    ok, _, loi = asyncio.run(zalo_cli.run_cli(conn, ["msg", "send"], [nhom["thread_id"], cau], ["-t", "1"], timeout=60))
    return "" if ok else str(loi or "Zalo không nhận tin")[:200]


def kiem_mot_lan(kho, tep_bao: Path, tep_nhom: Path) -> None:
    """FRIDAY nạp plugin nhiều bản (mỗi não một bản): khoá tệp để mỗi cảnh báo chỉ một bản gửi."""
    with open(tep_bao.with_suffix(".lock"), "a") as khoa:
        try:
            fcntl.flock(khoa, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        _kiem(kho, tep_bao, tep_nhom)


def _kiem(kho, tep_bao: Path, tep_nhom: Path) -> None:
    ng = kho.doc()
    if not ng["mac_dinh"] and not any(ng["rieng"].values()):
        return
    try:
        cu = json.loads(tep_bao.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cu = {}
    cau, moi = nguong.can_bao(nguong.doc_trang(TRANG)[1], ng, cu)
    if moi != cu:
        nguong.ghi(tep_bao, moi)    # ghi trước khi báo: thà sót một lần còn hơn báo lặp mỗi phút
    nhom = doc_nhom(tep_nhom) if cau else {}
    for c in cau:
        loi = gui_nhom(nhom, "FRIDAY OS: " + c) if nhom else ""
        bao(c + (f" Chưa chắc đã gửi được lên nhóm {nhom['ten']}: {loi}." if loi else ""))


def register(ctx):
    from starlette.responses import HTMLResponse, JSONResponse
    kho = nguong.Kho(ctx.data_dir / "nguong.json")
    tep_nhom = ctx.data_dir / "zalo.json"

    def tra(d, ma=200):
        return JSONResponse(d, status_code=ma, headers=DAU)

    def cam(request):
        return None if la_chu(request) else tra({"error": "Chỉ tài khoản chủ xem được."}, 403)

    def trang(request, _ctx):
        return cam(request) or HTMLResponse(TRANG.read_text(encoding="utf-8"),
                                            headers={**DAU, "Content-Security-Policy": CSP})

    def xem(request, _ctx):
        return cam(request) or tra({**kho.doc(), "nhom": doc_nhom(tep_nhom).get("ten", "")})

    async def dat(request, _ctx):
        if (c := cam(request)) is not None:
            return c
        than = await request.body()
        try:
            d = json.loads(than) if len(than) <= 1000 else None
            if not isinstance(d, dict) or not {"host", "gia_tri"} <= set(d):
                raise nguong.Sai("Dữ liệu gửi lên không hợp lệ.")
            return tra({**kho.dat(d["host"], d["gia_tri"]), "nhom": doc_nhom(tep_nhom).get("ten", "")})
        except ValueError as e:
            return tra({"error": str(e) if isinstance(e, nguong.Sai) else "Dữ liệu gửi lên không hợp lệ."}, 400)

    ctx.register_http("", trang)
    ctx.register_http("api/nguong", xem)
    ctx.register_http("api/nguong", dat, methods=("POST",))

    dung = threading.Event()
    ctx.on_unload(dung.set)

    goi = sys.modules.get(__package__)

    def nen():
        while not dung.wait(60) and sys.modules.get(__package__) is goi:
            try:
                kiem_mot_lan(kho, ctx.data_dir / "da-bao-tuan.json", tep_nhom)
            except Exception as e:  # noqa: BLE001
                print(f"[friday-quan-tri-token] chưa kiểm được ngưỡng: {type(e).__name__}", file=sys.stderr)

    threading.Thread(target=nen, name="quan-tri-token", daemon=True).start()
