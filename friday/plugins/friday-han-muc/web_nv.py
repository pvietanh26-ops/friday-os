"""API trên FRIDAY nhân viên (đòi đăng nhập): xem tình hình hạn mức, kiểm tra lại với FRIDAY chủ ngay."""
from __future__ import annotations

import asyncio

DAU_AN_TOAN = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


def dang_ky(ctx, trang_thai, nen) -> None:
    from starlette.responses import JSONResponse

    async def tinh_hinh(request, _ctx):
        return JSONResponse(trang_thai.tinh_hinh(), headers=DAU_AN_TOAN)

    async def kiem_tra_lai(request, _ctx):
        kq = await asyncio.to_thread(nen.chay_ngay)
        return JSONResponse({**trang_thai.tinh_hinh(), "ket_qua": kq}, headers=DAU_AN_TOAN)

    ctx.register_http("api/tinh-hinh", tinh_hinh)
    ctx.register_http("api/kiem-tra-lai", kiem_tra_lai, methods=("POST",))
