"""FRIDAY OS - plugin "Hạn mức" (friday-han-muc), bản 1.0 (anh Việt Anh duyệt thiết kế 23/12/2026).

Một plugin, hai vai, do tệp cấu hình của root quyết định (cau_hinh.py):
- FRIDAY chủ (không có tệp): trang "Hạn mức nhân viên" và đường công khai nhận số từ FRIDAY nhân viên. Không bao giờ
  cài cửa chặn.
- FRIDAY nhân viên (có tệp): đếm token (dem.py), chặn mọi lượt gọi AI khi hết hạn mức (cong.py), báo trước, gửi số
  về FRIDAY chủ (dong_bo.py), trang "Hạn mức của bạn".
Thiết kế: docs/superpowers/specs/2026-12-23-han-muc-token-nhan-vien-design.md.
Mã gốc nằm ở `friday/plugins/friday-han-muc/`; `friday/plugins/cai-dat.sh` chép sang `server/plugins/`.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path

# Nạp lại plugin: xoá module con cũ để luôn nạp mã mới trên đĩa.
for _m in [_m for _m in list(_sys.modules) if _m.startswith(__name__.rsplit(".", 1)[0] + ".")
           and _m != __name__]:
    _sys.modules.pop(_m, None)

from . import cau_hinh as _cau_hinh  # noqa: E402
from . import cong, dem, dong_bo, web_chu, web_nv  # noqa: E402
from .kho_chu import KhoChu  # noqa: E402
from .kho_nv import KhoNV  # noqa: E402
from .trang_thai import TrangThaiNV  # noqa: E402

THU_MUC_TRANG = Path(__file__).parent / "trang"
_LOAI_TEP = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
             ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
DAU_TRANG = {"Content-Security-Policy": CSP, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
             "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}


def _bao(chu: str) -> None:
    """Một thư vào hộp thông báo FRIDAY (chuông). Lỗi thì ghi nhật ký, không làm hỏng việc đang chạy."""
    try:
        import inbox
        inbox.add(chu, kind="system", source="friday-han-muc", title="Hạn mức")
    except Exception as e:  # noqa: BLE001
        print(f"[friday-han-muc] không báo được vào hộp thông báo: {e}; nội dung: {chu}", file=_sys.stderr)


def _trang(ctx) -> None:
    from starlette.responses import Response

    def tep(ten):
        def h(request, _ctx):
            p = THU_MUC_TRANG / ten
            return Response(p.read_bytes(), media_type=_LOAI_TEP[p.suffix], headers=dict(DAU_TRANG))
        return h

    ctx.register_http("", tep("index.html"))
    for ten in ("app.js", "style.css", "logo.svg"):
        ctx.register_http(ten, tep(ten))


def _vai_chu(ctx) -> None:
    from starlette.responses import JSONResponse
    kho = KhoChu(ctx.data_dir / "han-muc-chu.sqlite3")
    web_chu.dang_ky(ctx, lambda: kho, _bao)
    ctx.register_http("api/tinh-hinh", lambda request, _ctx: JSONResponse({"vai": "chu"}, headers=web_chu.DAU_AN_TOAN))


def _vai_nhan_vien(ctx, ch: dict) -> None:
    try:
        kho = KhoNV(ctx.data_dir / "han-muc-nv.sqlite3")
        hop: dict = {}
        tt = TrangThaiNV(kho, ch, _bao, lambda: hop["nen"].kich())
        may_id = _cau_hinh.ma_may(ctx.data_dir)
        nen = dong_bo.NenDongBo(lambda: dong_bo.dong_bo_mot_lan(kho, ch, may_id, tt.tinh_hinh()["bi_chan"]),
                                ctx.data_dir / "dong-bo.lock")
        hop["nen"] = nen

        def ghi(token, luc):
            kho.cong(token, luc)
            tt.sau_khi_dem()

        dem.cai_dem(ghi)
        cong.cai_cong(tt.kiem)
    except Exception:
        cong.cai_cong(lambda: cong.LOI_KHONG_KIEM_DUOC)   # vai nhân viên mà không dựng được: chặn
        raise
    web_nv.dang_ky(ctx, tt, nen)
    nen.bat()
    # Không đóng kho khi gỡ bản nạp: bản nạp mới nhất có thể vẫn đang dùng hàm kiểm của bản này tới khi nó thay.
    ctx.on_unload(nen.dung)


def register(ctx):
    ch = _cau_hinh.doc_cau_hinh()
    if ch["vai"] == "chu":
        _vai_chu(ctx)
    else:
        _vai_nhan_vien(ctx, ch)
    _trang(ctx)
