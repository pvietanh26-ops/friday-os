"""Cổng DUY NHẤT nối vào lõi FRIDAY ở bản 2.1, và CHỈ ĐỌC: tin nhóm Zalo của nick "Đạt Carplay" mà Hộp thư FRIDAY đã lưu.

Không gửi tin, không đổi gì trong lõi (bot tư vấn, chế độ hội thoại...). Lõi đổi hàm sau cập nhật thì lỗi nổi lên trang
quản trị ("không đọc được Hộp thư"), CRM chỉ ngừng nhận khách mới, không làm hỏng gì.
Bài kiểm thử thay lớp này bằng bản giả (`tests/test_nhom.py: CongGia`).
"""
from __future__ import annotations

from typing import List, Optional

KENH = "zalo_personal"


def _la_nhom_zalo(c: Optional[dict]) -> bool:
    return bool(c) and c.get("chat_type") == "group" and str(c.get("channel_account_id") or "").startswith(KENH + ":")


class CongNhom:
    def tin_moi(self, conv_id: int, sau_id: int, gioi_han: int = 200) -> List[dict]:
        """Tin MỚI hơn `sau_id`, cũ trước mới sau. `sau_id` = 0: các tin gần nhất (tối đa `gioi_han`)."""
        import conversations
        return conversations.tin_nhan(int(conv_id), limit=int(gioi_han), after_id=int(sau_id or 0))

    def nhom(self, conv_id: int) -> Optional[dict]:
        import conversations
        c = conversations.chi_tiet(int(conv_id))
        if not _la_nhom_zalo(c):
            return None
        return {"id": int(c["id"]), "ten": str(c.get("title") or ""), "chat": str(c.get("external_chat_id") or ""),
                "tai_khoan": str(c.get("account_name") or "")}

    def nguoi_gui(self, conv_id: int, gioi_han: int = 200) -> List[dict]:
        """Ai đã nhắn trong nhóm (để chọn bot trả mã): id, tên, số tin."""
        dem = {}
        for m in self.tin_moi(conv_id, 0, gioi_han):
            if m.get("sender_type") == "ai" or not m.get("sender_id"):
                continue
            k = str(m["sender_id"])
            d = dem.setdefault(k, {"id": k, "ten": str(m.get("sender_name") or ""), "so_tin": 0})
            d["so_tin"] += 1
            if m.get("sender_name"):
                d["ten"] = str(m["sender_name"])
        return sorted(dem.values(), key=lambda d: -d["so_tin"])

    def ds_nhom(self, gioi_han: int = 60) -> List[dict]:
        """Nhóm Zalo (nick cá nhân) trong Hộp thư, mới nhất trước, kèm vài tên người nhắn gần đây để dễ nhận ra."""
        import conversations
        ra = []
        for c in conversations.danh_sach(chat_type="group", limit=int(gioi_han)):
            if not _la_nhom_zalo(c):
                continue
            ten_gan = []
            for m in reversed(self.tin_moi(c["id"], 0, 30)):
                t = str(m.get("sender_name") or "")
                if t and m.get("sender_type") != "ai" and t not in ten_gan:
                    ten_gan.append(t)
            ra.append({"id": int(c["id"]), "ten": str(c.get("title") or ""), "tai_khoan": str(c.get("account_name") or ""),
                       "tin_cuoi_luc": c.get("last_message_at") or 0, "nguoi_gan_day": ten_gan[:4]})
        return ra
