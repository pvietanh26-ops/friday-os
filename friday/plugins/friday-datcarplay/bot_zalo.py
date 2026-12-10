"""ZaloBot (bot chính thức của Zalo, tạo ở Zalo Bot Creator) cho CRM DatCarPlay.

Plugin tự giữ con bot này (không qua trang Chatbot của FRIDAY), gọi thẳng API Bot của Zalo bằng token anh dán ở trang
quản trị. Khuôn API giống Telegram Bot API, theo đúng những gì `server/zalo_bot.py` của FRIDAY đã đo trên Zalo thật:
- `getUpdates` chỉ có tham số `timeout`, không có offset: tự chống trùng theo `message_id` (bảng `tin_bot`);
- hết giờ chờ mà không có tin, Zalo trả `ok: false` + "Request timeout": đó là nhịp rảnh, không phải lỗi;
- webhook đang đặt thì long-poll không nhận được gì: xoá webhook trước khi nghe;
- `sendMessage` tối đa 2000 ký tự: chia nhỏ, gửi chữ trơn (markdown của Zalo hỏng vì một dấu ngoặc nhọn lạc).

Token nằm trong đường dẫn API, nên mọi câu lỗi đều được che token trước khi ghi ra đâu.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

import httpx

API = "https://bot-api.zaloplatforms.com/bot{token}/{method}"
MAX_TIN = 1900
_HET_GIO_CHO = ("request timeout", "timeout", "no update", "no new update", "empty")
MA_CAN_NGUOI = (401, 403, 404)      # sai token, bot bị xoá: anh phải ra tay
SK_TEXT = "message.text.received"


def la_het_gio_cho(d: dict) -> bool:
    if d.get("ok") or d.get("loi_mang"):
        return False
    if d.get("error_code") in MA_CAN_NGUOI:
        return False
    mo_ta = str(d.get("description") or "").lower()
    return any(x in mo_ta for x in _HET_GIO_CHO)


def boc_su_kien(d: dict) -> List[Tuple[str, dict]]:
    """Phản hồi getUpdates -> [(tên sự kiện, message)]. Nhận cả ba khuôn đã gặp (một sự kiện, danh sách, bọc trong khoá)."""
    res = d.get("result")
    tho: list = []
    if isinstance(res, dict):
        if res.get("message") or res.get("event_name"):
            tho = [res]
        else:
            for khoa in ("updates", "messages", "events", "data"):
                if isinstance(res.get(khoa), list):
                    tho = res[khoa]
                    break
    elif isinstance(res, list):
        tho = res
    ra = []
    for item in tho:
        if not isinstance(item, dict):
            continue
        msg = item.get("message")
        if not isinstance(msg, dict):
            msg = item if item.get("message_id") else None
        if msg:
            ra.append((str(item.get("event_name") or SK_TEXT), msg))
    return ra


def thong_tin_tin(su_kien: str, msg: dict) -> dict:
    """Những gì CRM cần từ một tin: ai gửi, chat nào, riêng hay nhóm, chữ gì."""
    chat = msg.get("chat") if isinstance(msg.get("chat"), dict) else {}
    frm = msg.get("from") if isinstance(msg.get("from"), dict) else {}
    nguoi = str(frm.get("id") or "")
    chat_id = str(chat.get("id") or nguoi)
    # Như `_chat_type` của server/zalo_bot.py: có kiểu chat thì tin kiểu chat; thiếu kiểu thì chat riêng của ZaloBot
    # mang chính id người gửi, id khác là nhóm.
    loai = str(chat.get("chat_type") or chat.get("type") or "").strip().lower()
    nhom = loai.startswith("group") if loai else (bool(nguoi) and bool(chat.get("id")) and chat_id != nguoi)
    return {"message_id": str(msg.get("message_id") or ""), "user_id": nguoi, "chat_id": chat_id, "nhom": nhom,
            "ten_zalo": str(frm.get("display_name") or ""), "la_chu": su_kien == SK_TEXT,
            "text": str(msg.get("text") or "") if su_kien == SK_TEXT else ""}


class ApiZaloBot:
    def __init__(self, token: str, client: Optional[httpx.Client] = None):
        self.token = str(token or "").strip()
        self._client = client or httpx.Client(timeout=httpx.Timeout(40.0))

    def _che(self, s: str) -> str:
        return str(s).replace(self.token, "***") if self.token else str(s)

    def goi(self, method: str, payload: Optional[dict] = None, cho_giay: float = 40.0) -> dict:
        """Luôn trả dict. Lỗi mạng cũng thành dict (`loi_mang: True`), câu lỗi đã che token.
        (`payload` tách riêng: getUpdates có khoá "timeout" của chính nó, trùng tên tham số chờ của httpx.)"""
        try:
            r = self._client.post(API.format(token=self.token, method=method), json=payload or {}, timeout=cho_giay)
            try:
                d = r.json()
            except ValueError:
                d = None
            if not isinstance(d, dict):
                d = {"ok": False, "description": f"HTTP {r.status_code}", "error_code": r.status_code}
            if not d.get("ok") and "error_code" not in d and r.status_code >= 400:
                d["error_code"] = r.status_code
            return d
        except Exception as e:      # noqa: BLE001
            return {"ok": False, "description": self._che(f"{type(e).__name__}: {e}")[:200], "loi_mang": True}

    def danh_tinh(self) -> dict:
        return self.goi("getMe", cho_giay=20)

    def xoa_webhook(self) -> dict:
        return self.goi("deleteWebhook", cho_giay=20)

    def lay_tin(self, cho_giay: int = 25) -> dict:
        return self.goi("getUpdates", {"timeout": cho_giay}, cho_giay=cho_giay + 15)

    def gui(self, chat_id: str, text: str) -> Tuple[bool, str]:
        text = str(text or "").strip()
        if not text:
            return True, ""
        for i in range(0, len(text), MAX_TIN):
            d = self.goi("sendMessage", {"chat_id": str(chat_id), "text": text[i:i + MAX_TIN]}, cho_giay=20)
            if not d.get("ok"):
                return False, self._che(str(d.get("description") or "gửi lỗi"))[:200]
        return True, ""

    def dong(self) -> None:
        try:
            self._client.close()
        except Exception:      # noqa: BLE001
            pass
