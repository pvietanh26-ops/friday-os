"""Cổng AI nội bộ: các bản FRIDAY gọi vào đây bằng khoá riêng, cổng kiểm hạn mức rồi mới gọi nhà cung cấp.

Khoá thật của nhà cung cấp chỉ nằm ở đây, không bao giờ vào container của khách. Nói chuẩn OpenAI Chat Completions.
Giá lấy từ danh mục `/models` của nhà cung cấp (kiểu OpenRouter) hoặc FRIDAY_AI_GIA. Model chưa biết giá thì KHÔNG bán:
thà từ chối còn hơn cho chạy mà không tính được tiền.
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

from kho import Kho

TOI_DA_THAN = 30 * 1024 * 1024
RA_MAC_DINH = 16_000
RA_IT_NHAT = 256
TOKEN_ANH = 3_000
# Chỉ chuyển tiếp những mục này. Các mục riêng của nhà cung cấp (models, plugins, provider, route...) có thể đổi sang
# model đắt hơn hoặc bật dịch vụ tính tiền riêng, nên bị bỏ.
CHO_QUA = ("model", "messages", "tools", "tool_choice", "parallel_tool_calls", "temperature", "top_p", "stop", "seed", "stream",
           "response_format", "reasoning", "reasoning_effort", "presence_penalty", "frequency_penalty")


def loi(ma: int, chu: str, loai: str) -> JSONResponse:
    return JSONResponse({"error": {"message": chu, "type": loai, "code": loai}}, status_code=ma)


class Gia:
    """Giá theo micro-USD cho mỗi token, tức đúng bằng USD cho một triệu token."""

    def __init__(self, base: str, models: list[str], gia_tay: dict | None = None):
        self.base, self.models, self.tay, self.bang, self.luc = base, models, gia_tay or {}, {}, 0.0
        self._khoa = asyncio.Lock()
        self._gop({})

    def _gop(self, xa: dict) -> None:
        moi = {}
        for m in self.models:
            v = self.tay.get(m) or xa.get(m)
            if v and all(isinstance(v.get(x), (int, float)) and math.isfinite(v[x]) and v[x] >= 0 for x in ("vao", "ra")):
                moi[m] = {"vao": float(v["vao"]), "ra": float(v["ra"])}
        self.bang = moi

    async def lay(self, client: httpx.AsyncClient, khoa: str) -> dict:
        if all(m in self.tay for m in self.models) or time.time() - self.luc < (3600 if self.bang else 30):
            return self.bang
        async with self._khoa:
            if time.time() - self.luc < (3600 if self.bang else 30):
                return self.bang
            self.luc = time.time()
            try:
                r = await client.get(self.base + "/models", headers={"Authorization": f"Bearer {khoa}"}, timeout=20)
                r.raise_for_status()
                xa = {}
                for d in r.json().get("data", []):
                    p = d.get("pricing") or {}
                    try:
                        xa[d["id"]] = {"vao": float(p["prompt"]) * 1e6, "ra": float(p["completion"]) * 1e6}
                    except (KeyError, TypeError, ValueError):
                        continue
                self._gop(xa)
            except (httpx.HTTPError, ValueError, AttributeError) as e:
                print(f"[ai] chưa lấy được bảng giá: {type(e).__name__}", flush=True)   # giữ bảng giá cũ
        return self.bang


def don_than(d: dict) -> dict:
    """Thân gọn, chỉ gồm chữ, ảnh và hàm. Ném ValueError nếu có thứ cổng không tính được tiền."""
    if not isinstance(d.get("messages"), list) or not d["messages"]:
        raise ValueError("thiếu messages")
    if d.get("n") not in (None, 1):
        raise ValueError("chỉ nhận n = 1")
    for m in d["messages"]:
        if not isinstance(m, dict):
            raise ValueError("messages sai dạng")
        for p in m["content"] if isinstance(m.get("content"), list) else []:
            if not isinstance(p, dict) or p.get("type") not in ("text", "image_url"):
                raise ValueError("chỉ nhận chữ và ảnh")
    for t in d.get("tools") or []:
        if not isinstance(t, dict) or t.get("type") != "function":
            raise ValueError("chỉ nhận tools kiểu function")
    return {k: d[k] for k in CHO_QUA if d.get(k) is not None}


def uoc_vao(d: dict) -> int:
    """Ước số token vào, cố ý hơi cao. Ảnh nhúng base64 tính theo tấm, không theo số byte."""
    chu = json.dumps(d, ensure_ascii=False)
    anh = len(re.findall(r'"type": "image_url"', chu))
    chu = re.sub(r"data:image/[^\"\\]*", "", chu)
    return len(chu.encode()) // 2 + anh * TOKEN_ANH + 50


def tien_that(u: dict, gia: dict) -> tuple[int, int, int]:
    vao, ra = int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)
    c = u.get("cost")
    if isinstance(c, (int, float)) and not isinstance(c, bool) and math.isfinite(c) and c > 0:
        return math.ceil(c * 1e6), vao, ra
    return math.ceil(vao * gia["vao"] + ra * gia["ra"]), vao, ra


def tao(kho: Kho, base: str, khoa: str, gia: Gia, client: httpx.AsyncClient) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    def ai_goi(request: Request):
        h = request.headers.get("authorization", "")
        return kho.khach_theo_khoa(h[7:].strip()) if h[:7].lower() == "bearer " else None

    @app.get("/v1/models")
    async def models(request: Request):
        if not ai_goi(request):
            return loi(401, "Khoá không đúng hoặc tài khoản đang khoá.", "invalid_api_key")
        bang = await gia.lay(client, khoa)
        return {"object": "list", "data": [{"id": m, "object": "model", "owned_by": "friday"} for m in gia.models if m in bang]}

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        k = ai_goi(request)
        if not k:
            return loi(401, "Khoá không đúng hoặc tài khoản đang khoá.", "invalid_api_key")
        tho = bytearray()
        async for x in request.stream():
            tho += x
            if len(tho) > TOI_DA_THAN:
                return loi(413, "Tin quá dài.", "request_too_large")
        try:
            goc = json.loads(tho)
            d = don_than(goc)
        except (ValueError, AttributeError, TypeError) as e:
            return loi(400, f"Yêu cầu không hợp lệ: {e}", "invalid_request_error")
        bang = await gia.lay(client, khoa)
        g = bang.get(d.get("model")) if isinstance(d.get("model"), str) else None
        if not g:
            return loi(404, "Gói này không có model đó.", "model_not_found")
        xin = goc.get("max_completion_tokens") or goc.get("max_tokens") or RA_MAC_DINH
        if not isinstance(xin, int) or isinstance(xin, bool) or xin < 1:
            return loi(400, "max_tokens không hợp lệ", "invalid_request_error")
        vao = uoc_vao(d)

        def tinh(con: int):
            du = con - vao * g["vao"]
            if con <= 0 or du < 0:
                return None
            ra = min(xin, int(du / g["ra"])) if g["ra"] else xin
            if ra < min(xin, RA_IT_NHAT):
                return None
            return math.ceil(vao * g["vao"] + ra * g["ra"]), ra

        giu = await asyncio.to_thread(kho.giu_tien, k["id"], d["model"], tinh)
        if not giu:
            return loi(402, "Đã hết hạn mức AI của tháng này. Hãy liên hệ người cung cấp FRIDAY để nâng gói.", "insufficient_quota")
        mid, d["max_tokens"] = giu
        stream = d["stream"] = bool(d.get("stream"))
        if stream:
            d["stream_options"] = {"include_usage": True}
        try:
            r = await client.send(client.build_request("POST", base + "/chat/completions", json=d,
                                                       headers={"Authorization": f"Bearer {khoa}"},
                                                       timeout=httpx.Timeout(600, connect=15)), stream=True)
        except httpx.ConnectError:
            await asyncio.to_thread(kho.bo_giu, mid)
            return loi(502, "Chưa gọi được nhà cung cấp AI.", "upstream_error")
        except BaseException as e:
            # Đã gửi đi rồi mới đứt: có thể đã bị tính tiền phần đọc vào.
            await asyncio.shield(asyncio.to_thread(kho.chot_tien, mid, math.ceil(vao * g["vao"]), vao, 0, True))
            if not isinstance(e, httpx.HTTPError):
                raise
            return loi(502, "Nhà cung cấp AI không trả lời.", "upstream_error")
        if r.status_code != 200:
            chu = (await r.aread()).decode("utf-8", "replace")[:300]
            await r.aclose()
            await asyncio.to_thread(kho.bo_giu, mid)
            print(f"[ai] nhà cung cấp trả {r.status_code}: {chu}", flush=True)
            # 401/402/403 là chuyện của khoá thật, không phải của khách: đừng để FRIDAY tưởng khoá khách hỏng.
            ma = r.status_code if r.status_code in (400, 408, 413, 429) else 502
            return loi(ma, "Nhà cung cấp AI đang bận hoặc từ chối yêu cầu này.", "rate_limit_exceeded" if ma == 429 else "upstream_error")

        async def chot(u: dict | None, ra_byte: int):
            if u:
                tien, v, o = tien_that(u, g)
                await asyncio.shield(asyncio.to_thread(kho.chot_tien, mid, tien, v, o))
            else:
                o = min(d["max_tokens"], ra_byte // 3 + 1)
                await asyncio.shield(asyncio.to_thread(kho.chot_tien, mid, math.ceil(vao * g["vao"] + o * g["ra"]), vao, o, True))

        if not stream:
            u = None
            try:
                than = await r.aread()
                try:
                    u = json.loads(than).get("usage")
                except (ValueError, AttributeError):
                    than = b'{"error":{"message":"upstream_error"}}'
            finally:
                await r.aclose()
                await chot(u if isinstance(u, dict) else None, 0)
            return StreamingResponse(iter([than]), media_type="application/json")

        async def chay():
            u, ra_byte = None, 0
            try:
                async for dong in r.aiter_lines():
                    if dong.startswith("data:") and dong[5:].strip() not in ("", "[DONE]"):
                        try:
                            goi = json.loads(dong[5:])
                            if isinstance(goi.get("usage"), dict):
                                u = goi["usage"]
                            for ch in goi.get("choices") or []:
                                ra_byte += len(json.dumps(ch.get("delta") or {}, ensure_ascii=False).encode())
                        except (ValueError, AttributeError):
                            pass
                    yield dong + "\n"
            except httpx.HTTPError:
                yield 'data: {"error":{"message":"Mất kết nối với nhà cung cấp AI.","type":"upstream_error"}}\n\n'
            finally:
                try:
                    await asyncio.shield(r.aclose())
                finally:
                    await chot(u, ra_byte)
        return StreamingResponse(chay(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})

    return app
