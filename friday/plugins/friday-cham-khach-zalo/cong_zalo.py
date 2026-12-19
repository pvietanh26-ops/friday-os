"""Nối bộ máy gửi với Zalo thật (lệnh javis-zalo qua `zalo_cli`) và với Hộp thư FRIDAY (`conversations`).

Chạy trong luồng nền của plugin với vòng asyncio RIÊNG: `zalo_cli.run_cli` chỉ mở một tiến trình con, không đụng vòng
sự kiện chính của FRIDAY. Không đi qua MCP (`_goi`), vì MCP chạy trên vòng chính.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

KENH = "zalo_personal"
GIO_CHO_TRA = 60
GIO_CHO_GUI = 90
GIO_CHO_ANH = 180


def _nguoi(u: Any) -> dict:
    u = u if isinstance(u, dict) else {}
    return {"uid": str(u.get("userId") or u.get("uid") or u.get("user_id") or ""),
            "ten": str(u.get("displayName") or u.get("display_name") or u.get("zaloName") or u.get("zalo_name") or "")}


class CongZalo:
    def ket_noi(self) -> List[dict]:
        import zalo_cli
        return [c for c in zalo_cli.connections() if c.get("id") and c.get("home")]

    async def tra_so(self, conn: dict, so: List[str]) -> Tuple[bool, Dict[str, dict], str, bool]:
        import zalo_cli
        ok, data, err = await zalo_cli.run_cli(conn, ["friend", "find-phones"], list(so)[:20], timeout=GIO_CHO_TRA)
        if not ok:
            return False, {}, err, zalo_cli.is_timeout(err)
        kq = {}
        for phone, u in (data.items() if isinstance(data, dict) else []):
            p = _nguoi(u)
            if p["uid"]:
                kq[str(phone)] = p
        return True, kq, "", False

    async def gui_chu(self, conn: dict, uid: str, chu: str) -> Tuple[bool, str, str, bool]:
        import zalo_cli
        from .may_gui import lay_msg_id
        try:
            import zalo_personal_channel as zc
            zc.ghi_da_gui(conn["id"], uid, chu)      # để Hộp thư nhận ra tin của máy, bot không tưởng anh tự nhắn
        except Exception:  # noqa: BLE001
            pass
        ok, data, err = await zalo_cli.run_cli(conn, ["msg", "send"], [str(uid), chu], ["-t", "0"], timeout=GIO_CHO_GUI)
        if not ok:
            return False, "", err, zalo_cli.is_timeout(err)
        return True, lay_msg_id(data), "", False

    async def gui_anh(self, conn: dict, uid: str, duong: List[str]) -> Tuple[bool, str, bool]:
        import zalo_cli
        try:
            import zalo_personal_channel as zc
            zc.ghi_da_gui_anh(conn["id"], uid, len(duong))
        except Exception:  # noqa: BLE001
            pass
        ok, _data, err = await zalo_cli.run_cli(conn, ["msg", "send-image"], [str(uid)] + list(duong), ["-t", "0"],
                                                timeout=GIO_CHO_ANH)
        if ok:
            return True, "", False
        return False, err, zalo_cli.is_timeout(err)

    async def ket_ban(self, conn: dict, uid: str, loi_moi: str) -> Tuple[bool, str, bool]:
        import zalo_cli
        ok, _data, err = await zalo_cli.run_cli(conn, ["friend", "add"], [str(uid)], ["-m", loi_moi] if loi_moi else [],
                                                timeout=GIO_CHO_TRA)
        e = str(err or "")
        if ok or ("✓" in e and "✗" not in e):        # zca-js trả "undefined" cho lời mời đã gửi được
            return True, "", False
        return False, err, zalo_cli.is_timeout(err)

    # ---------------- nguồn khách không cần tra số (phương án B) ----------------
    def uid_minh(self, conn_id: str) -> str:
        """Id Zalo của chính tài khoản này, FRIDAY học được từ tin nó gửi (rỗng nếu chưa biết)."""
        try:
            import zalo_personal_channel as zpc
            uid = str((getattr(zpc, "_ID_MINH", {}).get(str(conn_id)) or {}).get("uid") or "")
            return uid or str(zpc._cached_self_uid(str(conn_id)) or "")
        except Exception:  # noqa: BLE001
            return ""

    async def thanh_vien_nhom(self, conn: dict, nhom_id: str) -> Tuple[List[dict], str]:
        import zalo_cli
        ok, data, err = await zalo_cli.run_cli(conn, ["group", "info"], [str(nhom_id)], timeout=GIO_CHO_TRA)
        if not ok:
            return [], err
        grid = (data or {}).get("gridInfoMap") if isinstance(data, dict) else None
        info = (grid.get(str(nhom_id)) or next(iter(grid.values()), {})) if isinstance(grid, dict) and grid else {}
        ra, co = [], set()
        for m in info.get("currentMems") or []:
            if isinstance(m, dict) and m.get("id"):
                uid = str(m["id"]).split("_")[0]
                if uid not in co:
                    co.add(uid)
                    ra.append({"uid": uid, "ten": str(m.get("dName") or m.get("zaloName") or "")})
        thieu = [str(x).split("_")[0] for x in (info.get("memberIds") or info.get("memVerList") or [])]
        thieu = [u for u in dict.fromkeys(thieu) if u and u not in co]
        for i in range(0, min(len(thieu), 500), 50):
            ok2, d2, _e = await zalo_cli.run_cli(conn, ["group", "members-info"], thieu[i:i + 50], timeout=GIO_CHO_TRA)
            ho_so = (d2 or {}).get("profiles") if ok2 and isinstance(d2, dict) else None
            if not isinstance(ho_so, dict):
                break
            for uid, p in ho_so.items():
                uid = str(uid).split("_")[0]
                if uid not in co:
                    co.add(uid)
                    ra.append({"uid": uid, "ten": str((p or {}).get("displayName") or (p or {}).get("zaloName") or "")})
        for uid in thieu:
            if uid not in co:
                co.add(uid)
                ra.append({"uid": uid, "ten": ""})
        return ra, ""

    async def loi_moi_ket_ban(self, conn: dict) -> Tuple[List[dict], str]:
        """Người đang gửi lời mời kết bạn cho tài khoản này (khách quét mã QR, khách tự tìm)."""
        import zalo_cli
        ok, data, err = await zalo_cli.run_cli(conn, ["friend", "recommendations"], [], timeout=GIO_CHO_TRA)
        if not ok:
            return [], err
        ra = []
        for it in (data or {}).get("recommItems") or [] if isinstance(data, dict) else []:
            d = (it or {}).get("dataInfo") or {}
            if d.get("recommType") != 2:
                continue
            p = _nguoi(d)
            if p["uid"]:
                ra.append(p)
        return ra, ""


class HopThu:
    """Đọc Hộp thư FRIDAY (chỉ đọc)."""

    def da_tra_loi(self, conn_id: str, uid: str, sau_luc: float) -> bool:
        try:
            import conversations
            for m in conversations.tin_gan_day(KENH, conn_id, uid, 60):
                if m.get("sender_type") != "customer" or float(m.get("created_at") or 0) <= float(sau_luc):
                    continue
                if conversations.la_tin_ket_ban(m.get("text") or ""):
                    continue
                return True
        except Exception:  # noqa: BLE001
            return False
        return False

    def da_tung_chat(self, conn_id: str, uid: str) -> bool:
        try:
            import conversations
            return bool(conversations.co_tin(KENH, conn_id, uid))
        except Exception:  # noqa: BLE001
            return False

    def _hoi_thoai(self, conn_id: str, loai: str, tu_luc: float = 0, tran: int = 5000) -> List[dict]:
        """Mọi hội thoại một loại (private | group) của tài khoản, lọc ngay trong kho và đọc từng trang 200 dòng
        (một lần gọi chỉ trả tối đa 200 hội thoại)."""
        import conversations
        acct = conversations._tai_khoan_id(KENH, conn_id)
        ra, o = [], 0
        while len(ra) < tran:
            trang = conversations.danh_sach(account_id=acct, chat_type=loai, since=float(tu_luc or 0), limit=200,
                                            offset=o)
            if not trang:
                break
            ra += [r for r in trang if str(r.get("chat_type") or loai) == loai]
            o += len(trang)
            if len(trang) < 200:
                break
        return ra[:tran]

    def nhom(self, conn_id: str) -> List[dict]:
        """Nhóm Zalo của tài khoản này có trong Hộp thư (để chọn nhóm lấy thành viên)."""
        try:
            ra = [{"id": str(r.get("external_chat_id") or ""), "ten": str(r.get("title") or r.get("ten") or "")}
                  for r in self._hoi_thoai(conn_id, "group", tran=1000)]
            return [x for x in ra if x["id"]]
        except Exception:  # noqa: BLE001
            return []

    def khach_da_nhan(self, conn_id: str, tu_luc: float = 0) -> List[dict]:
        """Khách nhắn riêng cho tài khoản này (nguồn B: người đã chủ động nhắn)."""
        try:
            ra = [{"uid": str(r.get("external_chat_id") or ""), "ten": str(r.get("title") or r.get("ten") or "")}
                  for r in self._hoi_thoai(conn_id, "private", tu_luc)]
            return [x for x in ra if x["uid"]]
        except Exception:  # noqa: BLE001
            return []
