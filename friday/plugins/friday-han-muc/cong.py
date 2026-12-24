"""Cửa chặn: trên FRIDAY nhân viên, mọi lượt gọi AI đi qua đây trước khi chạy.

Bốn lớp cửa, không sửa lõi:
1. Động cơ chạy bằng chương trình ngoài (Claude Code, Codex, Grok, Antigravity): bọc `query` của lớp, và
   `claude_warm.query` (đường chat chính của FRIDAY, mở phiên Claude giữ ấm mà không qua ClaudeSDK.query). Bị chặn
   thì trả đúng một sự kiện {"type": "error"} rồi dừng, để lõi coi là lượt hỏng (chatbot khách không gửi gì).
1b. Gốc của mọi lần chạy Claude Code: `claude_agent_sdk.ClaudeSDKClient.connect`, `.query` và hàm
   `claude_agent_sdk.query`. Phủ giọng nói Claude (voice_brain), tự cải thiện và mọi đường mở phiên Claude thêm về
   sau. Bị chặn thì ném HanMucHet trước khi chương trình claude chạy.
2. Mọi yêu cầu HTTP tới nhà cung cấp AI (httpx, cả bất đồng bộ lẫn đồng bộ): chat API, chuyển giọng nói, đọc giọng,
   tạo ảnh, sửa chính tả, mọi đường thêm về sau. Bị chặn thì ném HanMucHet; các động cơ bắt lỗi và trả sự kiện lỗi.
3. Gọi thoại trực tiếp (voice_live, qua websockets): bọc `connect`.

Lượt đang chạy được làm xong: lần đầu một lượt (binding của turn_context) được cho qua thì mọi yêu cầu sau của cùng
lượt luôn qua. Không có lượt (việc nền) thì kiểm từng yêu cầu.

Plugin nạp nhiều lần trong một tiến trình (mỗi brain một bản). Hàm kiểm, danh sách lượt đã cho qua và các bọc nằm
trong một module chung đặt ở sys.modules, nên bọc chỉ cài một lần và luôn dùng hàm kiểm của bản nạp mới nhất.
"""
from __future__ import annotations

import functools
import importlib
import sys
import threading
import time
import types

import httpx

from .so_hoc import LIEN_HE_MAC_DINH
LOI_KHONG_KIEM_DUOC = ("Không kiểm được hạn mức token trên máy này.\nFRIDAY tạm ngừng mọi việc dùng AI.\n"
                       "Muốn dùng tiếp: " + LIEN_HE_MAC_DINH + ".")
GIU_LUOT_GIAY = 7200


def loi_chan(lien_he: str) -> str:
    return ("Đã hết hạn mức token tuần này.\nFRIDAY tạm ngừng mọi việc dùng AI, kể cả trả lời khách.\n"
            f"Muốn dùng tiếp: {(lien_he or LIEN_HE_MAC_DINH).strip().rstrip('.')}.")


class HanMucHet(RuntimeError):
    """Lời chặn là chuỗi lỗi."""


DICH_QUERY = [("claude_sdk_engine", "ClaudeSDK"), ("claude_cli", "CodexCLI"), ("grok_cli", "GrokCLI"),
              ("antigravity_cli", "AntigravityCLI"),
              # Javis 0.792: việc nền của tài khoản khác, và lượt chỉ chữ trên Antigravity (tự viết đè `query`).
              ("account_background", "AccountEngine"), ("team_engine", "AntigravityTextOnly")]
# Hàm cấp module trả luồng sự kiện như động cơ (bọc như query của lớp: trả sự kiện lỗi).
DICH_HAM_LUONG = [("claude_warm", "query")]
DICH_HTTP = [(httpx.AsyncClient, "send"), (httpx.Client, "send")]

HOST_AI = {"api.anthropic.com", "api.openai.com", "openrouter.ai", "generativelanguage.googleapis.com",
           "aiplatform.googleapis.com", "api.groq.com", "api.x.ai", "chatgpt.com", "api.elevenlabs.io",
           "api.deepseek.com", "ollama.com", "integrate.api.nvidia.com", "api.mistral.ai", "api.together.xyz",
           "api.fireworks.ai", "api.cerebras.ai", "api.moonshot.ai", "api.minimax.io", "dashscope.aliyuncs.com",
           "dashscope-intl.aliyuncs.com"}
DUOI_AI = ("/chat/completions", "/v1/completions", "/v1/messages", "/responses", ":generateContent",
           ":streamGenerateContent", "/audio/transcriptions", "/audio/translations", "/audio/speech",
           "/images/generations", "/images/edits", "/embeddings", "/text-to-speech")
HOST_KHONG_PHAI_AI = {"api.telegram.org", "open.larksuite.com", "open.feishu.cn", "discord.com", "slack.com",
                      "api.github.com"}

_DAU = "_friday_han_muc_cong"


def _chung() -> types.ModuleType:
    m = sys.modules.get("_friday_han_muc_chung")
    if m is None:
        m = types.ModuleType("_friday_han_muc_chung")
        m.kiem = None
        m.khoa = threading.Lock()
        m.cho_qua = {}       # id(binding) -> (binding, hết hạn)
        m.cua_minh = []      # các hàm bọc của plugin (giữ tham chiếu để nhận ra)
        sys.modules["_friday_han_muc_chung"] = m
    return m


def la_goi_ai(method: str, url) -> bool:
    if str(method).upper() in ("GET", "HEAD", "OPTIONS"):
        return False
    u = httpx.URL(str(url))
    host, path = (u.host or "").lower(), u.path or ""
    if host in HOST_KHONG_PHAI_AI or "/open-apis/" in path:
        return False
    if host in HOST_AI or any(host.endswith("." + h) for h in HOST_AI):
        return True
    return path.rstrip("/").endswith(DUOI_AI)


def _binding():
    try:
        import turn_context
        b = turn_context._CURRENT.get()
    except Exception:  # noqa: BLE001
        return None
    return b if b is not None and getattr(b, "alive", False) else None


def kiem_luot():
    """None = cho qua; chuỗi = lời chặn."""
    c = _chung()
    kiem = c.kiem
    if kiem is None:
        return None
    b = _binding()
    bay_gio = time.monotonic()
    if b is not None:
        with c.khoa:
            for k in [k for k, (_, het) in c.cho_qua.items() if het < bay_gio]:
                c.cho_qua.pop(k, None)
            rec = c.cho_qua.get(id(b))
            if rec is not None and rec[0] is b:
                return None
    try:
        loi = kiem()
    except Exception as e:  # noqa: BLE001 - không kiểm được thì chặn (fail closed)
        print(f"[friday-han-muc] lỗi kiểm hạn mức: {e}", file=sys.stderr)
        loi = LOI_KHONG_KIEM_DUOC
    if loi is None and b is not None:
        with c.khoa:
            c.cho_qua[id(b)] = (b, bay_gio + GIU_LUOT_GIAY)
    return loi


def _boc_query(goc):
    @functools.wraps(goc)
    async def query(self, *a, **kw):
        loi = kiem_luot()
        if loi:
            yield {"type": "error", "content": loi, "han_muc_het": True}
            return
        agen = goc(self, *a, **kw)
        try:
            async for ev in agen:
                yield ev
        finally:
            await agen.aclose()
    return query


def _boc_send_async(goc):
    @functools.wraps(goc)
    async def send(self, request, *a, **kw):
        if la_goi_ai(request.method, request.url):
            loi = kiem_luot()
            if loi:
                raise HanMucHet(loi)
        return await goc(self, request, *a, **kw)
    return send


def _boc_send_sync(goc):
    @functools.wraps(goc)
    def send(self, request, *a, **kw):
        if la_goi_ai(request.method, request.url):
            loi = kiem_luot()
            if loi:
                raise HanMucHet(loi)
        return goc(self, request, *a, **kw)
    return send


def _boc_connect(goc):
    @functools.wraps(goc)
    async def connect(self, *a, **kw):
        loi = kiem_luot()
        if loi:
            raise HanMucHet(loi)
        return await goc(self, *a, **kw)
    return connect


def _boc_luong_nem(goc):
    """Hàm luồng không có self (claude_agent_sdk.query, tham số chỉ theo tên): bị chặn thì ném HanMucHet."""
    @functools.wraps(goc)
    async def ham(*a, **kw):
        loi = kiem_luot()
        if loi:
            raise HanMucHet(loi)
        agen = goc(*a, **kw)
        try:
            async for ev in agen:
                yield ev
        finally:
            await agen.aclose()
    return ham


def _boc_cloud(goc):
    """cloud_policy.recheck_submission: bước kiểm ngay trước khi gửi một lượt lên máy chủ Codex/Claude. Hết hạn mức thì
    từ chối bằng chính lỗi của module (mã "disabled"), nên lượt dừng gọn, chưa gửi gì đi."""
    @functools.wraps(goc)
    def ham(*a, **kw):
        if kiem_luot():
            from cloud_store import Conflict
            raise Conflict("disabled")
        return goc(*a, **kw)
    return ham


def _co_cua_minh(ham) -> bool:
    c, n = _chung(), 0
    while ham is not None and n < 20:
        if any(ham is x for x in c.cua_minh):
            return True
        ham, n = getattr(ham, "__wrapped__", None), n + 1
    return False


def _cai(chu, ten, boc) -> bool:
    hien = getattr(chu, ten)
    if _co_cua_minh(hien):
        return False
    moi = boc(hien)
    setattr(moi, _DAU, True)
    moi.__wrapped__ = hien
    _chung().cua_minh.append(moi)
    setattr(chu, ten, moi)
    return True


def _cac_dich():
    """[(chủ, tên, hàm bọc, nhãn)] tìm được lúc này; module thiếu thì trả nhãn "thieu:..."."""
    ds, thieu = [], []
    for mod, lop in DICH_QUERY:
        try:
            ds.append((getattr(importlib.import_module(mod), lop), "query", _boc_query, f"{mod}.{lop}.query"))
        except Exception:  # noqa: BLE001
            thieu.append(f"thieu:{mod}.{lop}.query")
    for mod, ten in DICH_HAM_LUONG:
        try:
            ds.append((importlib.import_module(mod), ten, _boc_query, f"{mod}.{ten}"))
        except Exception:  # noqa: BLE001
            thieu.append(f"thieu:{mod}.{ten}")
    try:
        sdk = importlib.import_module("claude_agent_sdk")
        for ten in ("connect", "query"):
            ds.append((sdk.ClaudeSDKClient, ten, _boc_connect, f"claude_agent_sdk.ClaudeSDKClient.{ten}"))
        ds.append((sdk, "query", _boc_luong_nem, "claude_agent_sdk.query"))
    except Exception:  # noqa: BLE001
        thieu.append("thieu:claude_agent_sdk.ClaudeSDKClient")
    try:
        ds.append((importlib.import_module("cloud_policy"), "recheck_submission", _boc_cloud,
                   "cloud_policy.recheck_submission"))
    except Exception:  # noqa: BLE001
        thieu.append("thieu:cloud_policy.recheck_submission")
    for lop, ten in DICH_HTTP:
        boc = _boc_send_async if lop is httpx.AsyncClient else _boc_send_sync
        ds.append((lop, ten, boc, f"httpx.{lop.__name__}.{ten}"))
    try:
        vl = importlib.import_module("voice_live")
        goc = getattr(vl, "LiveProvider")
        for ten_lop, lop in sorted(vars(vl).items()):
            if isinstance(lop, type) and issubclass(lop, goc) and "connect" in vars(lop):
                ds.append((lop, "connect", _boc_connect, f"voice_live.{ten_lop}.connect"))
    except Exception:  # noqa: BLE001
        thieu.append("thieu:voice_live.LiveProvider.connect")
    return ds, thieu


def cai_cong(kiem) -> list:
    """Cài các cửa (một lần mỗi tiến trình) và đặt hàm kiểm. Trả nhãn các đích đang có cửa."""
    _chung().kiem = kiem
    ds, thieu = _cac_dich()
    for chu, ten, boc, _ in ds:
        _cai(chu, ten, boc)
    return [nhan for *_, nhan in ds] + thieu


def go_cong() -> None:
    """Tắt cửa: bỏ hàm kiểm (cửa còn sót trong chuỗi thành cho qua) và gỡ các cửa đang nằm ngoài cùng."""
    c = _chung()
    c.kiem = None
    ds, _ = _cac_dich()
    for chu, ten, _, _ in ds:
        hien = getattr(chu, ten)
        if any(hien is x for x in c.cua_minh):
            setattr(chu, ten, hien.__wrapped__)
    with c.khoa:
        c.cho_qua.clear()
