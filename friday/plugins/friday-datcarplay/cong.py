"""Cổng DUY NHẤT nối vào lõi FRIDAY. Bài kiểm thử thay lớp này bằng bản giả (`tests/_tai.py: CongGia`).

Quy tắc:
- Gửi tin và soạn nháp đi qua ĐÚNG các endpoint Hộp thư của lõi (`/conversations/{id}/draft`, `/reply`, `/ai-reply`),
  gọi trong cùng tiến trình, để cách gửi và cách ghi nhận giống hệt khi anh bấm trong Hộp thư. Không tìm thấy endpoint
  (lõi đổi sau cập nhật) thì TỪ CHỐI, không tự viết lại.
- `/ai-reply` LUÔN gọi với mode="draft": plugin này không bao giờ để AI tự gửi.
- Mọi hàm async phải chạy trên vòng sự kiện chính của máy chủ (kết nối MCP Zalo gắn với vòng đó).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

KENH = "zalo_personal"


class LoiCong(Exception):
    pass


def tk_key(conn_id: str) -> str:
    return f"{KENH}:{conn_id}"


def _ket_qua(res: Any) -> dict:
    """Kết quả endpoint (dict hoặc JSONResponse) -> dict có "ok"."""
    if isinstance(res, dict):
        d = dict(res)
        d.setdefault("ok", True)
        return d
    code = int(getattr(res, "status_code", 500) or 500)
    try:
        d = json.loads(bytes(getattr(res, "body", b"") or b"{}").decode("utf-8") or "{}")
    except ValueError:
        d = {}
    if not isinstance(d, dict):
        d = {}
    d["ok"] = bool(d.get("ok", code < 400)) and code < 400
    d.setdefault("error", d.get("error") or f"lỗi {code}")
    return d


class CongThat:
    # ---------- đọc ----------
    def tai_khoan_zalo(self) -> List[dict]:
        import zalo_personal_channel
        return [{"id": c["id"], "label": c.get("label") or "Zalo", "theo_doi": bool(c.get("theo_doi"))}
                for c in zalo_personal_channel.tai_khoan()]

    def ds_chat(self, conn_id: str, limit: int = 200) -> List[dict]:
        import conversations
        return conversations.danh_sach(account_ids=[tk_key(conn_id)], chat_type="private", limit=limit)

    def ds_chat_tat_ca(self, conn_id: str, limit: int = 300) -> List[dict]:
        """Mọi cuộc chat (riêng và nhóm) của nick, cho ô chọn chat bot mã và nhóm nhận mã."""
        import conversations
        return conversations.danh_sach(account_ids=[tk_key(conn_id)], limit=limit)

    def chi_tiet(self, cid: int) -> Optional[dict]:
        import conversations
        return conversations.chi_tiet(int(cid))

    def tin_nhan(self, cid: int, limit: int = 60, before_id: int = 0, after_id: int = 0) -> List[dict]:
        import conversations
        return conversations.tin_nhan(int(cid), limit=limit, before_id=before_id, after_id=after_id)

    def conversation_id_of(self, conn_id: str, chat: str) -> int:
        import conversations
        return conversations.conversation_id_of(KENH, conn_id, chat)

    def last_customer_message_id(self, cid: int) -> int:
        import conversations
        return conversations.last_customer_message_id(int(cid))

    def dat_che_do(self, cid: int, mode: str) -> None:
        import conversations
        conversations.dat_che_do(int(cid), mode)

    def gan_bot_thieu(self) -> None:
        import conversations
        conversations.fill_missing_bots()

    def bot_cua_tk(self, conn_id: str) -> List[dict]:
        import chatbot_store
        ra = []
        for b in chatbot_store.list_bots():
            tks = [str(x.get("id") if isinstance(x, dict) else x) for x in (b.get("accounts") or [])]
            if any(t == conn_id or t.endswith(":" + conn_id) for t in tks):
                ra.append({"id": b.get("id"), "name": b.get("name") or "", "enabled": bool(b.get("enabled")),
                           "muc_quyen": b.get("muc_quyen") or "", "brain": b.get("brain") or ""})
        return ra

    # ---------- gọi endpoint Hộp thư ----------
    @staticmethod
    def _endpoint(duong: str, method: str = "POST"):
        try:
            import routes.conversations as rc
        except Exception as e:      # noqa: BLE001
            raise LoiCong(f"không nạp được Hộp thư của FRIDAY ({type(e).__name__})")
        for r in getattr(rc.router, "routes", []):
            if getattr(r, "path", "") == duong and method in (getattr(r, "methods", None) or set()):
                return r.endpoint
        raise LoiCong("FRIDAY đã đổi đường gửi tin sau cập nhật; plugin dừng gửi để an toàn. Báo anh Việt Anh.")

    async def ai_soan(self, cid: int, chi_dan: str = "") -> dict:
        ep = self._endpoint("/conversations/{conv_id}/ai-reply")
        return _ket_qua(await ep(conv_id=int(cid), mode="draft", instruction=str(chi_dan or "")))

    async def gui_nhap(self, cid: int, text: str) -> dict:
        ep = self._endpoint("/conversations/{conv_id}/draft")
        return _ket_qua(await ep(conv_id=int(cid), action="send", text=str(text)))

    async def bo_nhap(self, cid: int) -> dict:
        ep = self._endpoint("/conversations/{conv_id}/draft")
        return _ket_qua(await ep(conv_id=int(cid), action="discard", text=""))

    async def gui_tay(self, cid: int, text: str) -> dict:
        ep = self._endpoint("/conversations/{conv_id}/reply")
        return _ket_qua(await ep(conv_id=int(cid), text=str(text)))

    # ---------- nhắn bot mã, nhắn nhóm nhận mã ----------
    async def gui_zalo(self, conn_id: str, chat: str, text: str, la_nhom: bool) -> Tuple[bool, str]:
        """Nhắn một tin chữ từ nick vào một chat (bot mã, nhóm nhận mã) qua năng lực gửi của kênh Zalo cá nhân.
        Tin quay về vòng đọc như tin của chính nick (`human`), nên bot tư vấn coi như chủ đã nhắn ở chat đó."""
        import channels
        kq = await channels.gui(KENH, {"id": conn_id, "channel": KENH}, str(chat), str(text), "group" if la_nhom else "private")
        ok = bool(kq and kq[0])
        return ok, ("" if ok else str((kq or [None, "không gửi được"])[1] or "không gửi được"))

    def chan_bot_o_chat(self, conn_id: str, chat: str, la_nhom: bool) -> List[str]:
        """Không cho bot tư vấn khách nào của nick trả lời trong chat này (bot mã, nhóm nhận mã). Trả id bot đã chặn."""
        import chatbot_store
        import chatbot_runtime
        da_chan = []
        for b in chatbot_store.list_bots():
            tks = [str(x.get("id") if isinstance(x, dict) else x) for x in (b.get("accounts") or [])]
            if not any(t == conn_id or t.endswith(":" + conn_id) for t in tks):
                continue
            if str(chat) in [str(x) for x in (b.get("blocked") or [])]:
                continue
            ok, _loi = chatbot_store.update_bot(b["id"], chatbot_store.allow_patch(b, "group" if la_nhom else "private",
                                                                                   str(chat), False))
            if ok:
                da_chan.append(b["id"])
                if b["id"] in getattr(chatbot_runtime, "_RUNNING", {}):
                    chatbot_runtime.start_bot(b["id"])      # bot đang chạy: nạp lại để luật chặn có hiệu lực ngay
        return da_chan

    # ---------- gửi file ----------
    async def gui_tep(self, conn_id: str, chat: str, tep: Path, la_anh: bool) -> Tuple[bool, str]:
        import zalo_personal_channel
        conn = zalo_personal_channel.ket_noi_theo_id(conn_id)
        if not conn:
            return False, "nick Zalo của anh Đạt đang không kết nối trên FRIDAY"
        if la_anh:
            from channels import zalo_personal as zp
            ok, loi = await zp.gui_anh({"id": conn_id}, chat, [str(tep)], "private")
            return bool(ok), str(loi or "")
        import zalo_cli
        ok, _d, loi = await zalo_cli.send_files(conn_id, zalo_cli.home_of(conn), chat, [Path(tep)], 0, "")
        return bool(ok), str(loi or "")

    # ---------- lịch sử Zalo (bù chỗ hở khi đối soát) ----------
    async def lich_su(self, conn_id: str, chat: str, tu_ms: int, den_ms: int) -> Tuple[List[dict], bool]:
        """Tin của một chat trong khoảng thời gian, đã chuẩn hoá như kho FRIDAY. (tin, đủ_hay_không)."""
        import zalo_personal_channel as zc
        conn = zc.ket_noi_theo_id(conn_id)
        if not conn:
            return [], False
        ra, du, last = [], True, ""
        for _ in range(20):
            args = {"threadId": chat, "threadType": 0, "since": int(tu_ms), "until": int(den_ms), "limit": 200}
            if last:
                args["lastMsgId"] = last
            d = await zc._goi(conn, "zalo_get_history", args)
            if not isinstance(d, dict):
                return ra, False
            msgs = d.get("messages") or d.get("items") or []
            sync = d.get("sync") if isinstance(d.get("sync"), dict) else {}
            if sync and sync.get("complete") is False:
                du = False
            for m in msgs:
                ev = zc.chuan_hoa_tin(conn, m, {})
                if ev:
                    ra.append(ev)
            # Trang sau là các tin CŨ hơn con trỏ (`cursor`, truyền lại qua `lastMsgId`).
            if not d.get("hasMore") or not msgs:
                break
            last = str(d.get("cursor") or "")
            if not last:
                break
        return ra, du

    # ---------- bảo mật ----------
    def ghi_bao_mat(self, su_kien: str, ip: str = "", ua: str = "", user: str = "", chi_tiet: str = "",
                    canh_bao: bool = False) -> None:
        try:
            import security_log
            security_log.record(su_kien, ip=ip, ua=ua, user=user, detail=chi_tiet, source="friday-datcarplay",
                                alert=canh_bao or None)
        except Exception:      # noqa: BLE001
            pass

    def ip_cua(self, request) -> str:
        try:
            import security_log
            return security_log.client_ip(request)
        except Exception:      # noqa: BLE001
            return request.client.host if getattr(request, "client", None) else ""

    def vong_chinh(self):
        """Vòng sự kiện chính của máy chủ, hoặc None khi chưa có."""
        import sys
        for ten, thuoc in (("main", "_MAIN_LOOP"), ("connect_health", "_main_loop")):
            m = sys.modules.get(ten)
            v = getattr(m, thuoc, None) if m else None
            if isinstance(v, list):
                v = v[0] if v else None
            if v is not None and not v.is_closed():
                return v
        return None
