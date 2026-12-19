"""FRIDAY OS - plugin "Zalo Auto" (tên cũ "Friday Zalo Auto", "Chăm khách Zalo"; mã friday-cham-khach-zalo), bản 1.0 (anh Việt Anh duyệt phương án A + B, 18/12/2026).

Chăm khách qua Zalo cá nhân bằng MÁY, không dùng AI cho từng tin:
- A: nhập danh sách từ tệp Excel/CSV, làm sạch số, bỏ khách đã liên hệ, tra số ra Zalo từng lô nhỏ, nhớ số đã tra;
- B: lấy khách không cần tra số: thành viên nhóm Zalo, khách đã nhắn riêng, người đang gửi lời mời kết bạn;
- chuỗi nhiều bước (ngày 1, ngày 2 kèm ảnh...), dừng khi khách trả lời; nhiều tài khoản chia việc;
- tự nghỉ khi Zalo chặn, dừng hẳn khi tài khoản bị hạn chế; báo anh vào hộp thông báo FRIDAY.
Trang `/ext/friday-cham-khach-zalo/` chỉ cho chủ FRIDAY đã đăng nhập. Chiến dịch tạo ra là NHÁP; máy chỉ gửi sau khi anh bấm
"Duyệt và chạy", hoặc khi anh bảo trợ lý chạy trong khung chat FRIDAY và lời tin trùng một mẫu anh đã duyệt.
Công cụ cho trợ lý (`tro_ly.py`, tên `zalo_auto_*`): chỉ phiên của anh gọi được, bot trả lời khách luôn bị từ chối.
Mã gốc nằm ở `friday/plugins/friday-cham-khach-zalo/`; `friday/plugins/cai-dat.sh` chép sang `server/plugins/`.
"""
from __future__ import annotations

import os
import sys as _sys
import threading
from pathlib import Path

# Nạp lại plugin: xoá module con cũ để luôn nạp mã mới trên đĩa.
for _m in [_m for _m in list(_sys.modules) if _m.startswith(__name__ + ".")]:
    _sys.modules.pop(_m, None)

from . import nen, tro_ly, web
from .cong_zalo import CongZalo, HopThu
from .kho import Kho
from .may_gui import MayGui

_KHOA = threading.Lock()


def _bao_anh(chu: str) -> None:
    """Bỏ một thư vào hộp thông báo FRIDAY (chuông). Lỗi thì in ra nhật ký, không làm hỏng nhịp gửi."""
    try:
        import inbox
        inbox.add(chu, kind="system", source="friday-cham-khach-zalo", title="Zalo Auto")
    except Exception as e:  # noqa: BLE001
        nen.ghi_loi(f"không báo được vào hộp thông báo: {e}; nội dung: {chu}")


def _tim_nao(ctx, kho_hay_none) -> str:
    """Thư mục não để tìm ảnh và hàng đợi cũ: cài đặt `goc_nao` nếu có, rồi "Brain Default" trong thư mục brains của
    FRIDAY, rồi não đầu tiên. Không dùng ctx.vault_root: trang và máy gửi có thể nằm ở hai bản nạp khác não, mà hai bên
    phải tìm ảnh ở cùng một chỗ (ảnh kiểm lúc tạo chiến dịch phải đúng là ảnh máy gửi)."""
    if kho_hay_none is not None:
        g = str(kho_hay_none.cai_dat().get("goc_nao") or "")
        if g and Path(g).is_dir():
            return g
    brains = Path(os.getenv("BRAINS_DIR") or (Path(ctx.dir).resolve().parent.parent.parent / "brains"))
    mac_dinh = brains / "Brain Default"
    if mac_dinh.is_dir():
        return str(mac_dinh)
    ds = sorted(p for p in brains.glob("*") if p.is_dir()) if brains.is_dir() else []
    return str(ds[0]) if ds else ""


def _la_chu() -> bool:
    """Lượt đang gọi công cụ có phải của anh không (khung chat FRIDAY, kênh quản trị). Không rõ là ai thì KHÔNG phải."""
    try:
        import turn_context
    except ImportError:
        return False
    t = turn_context.current()
    return isinstance(t, dict) and t.get("la_chu") is True


def _thu_muc_doc(ctx) -> list:
    """Chỗ trợ lý được đọc tệp danh sách: tệp đính kèm của khung chat (`.staging` của FRIDAY) và thư mục các não."""
    state = Path(ctx.data_dir).resolve().parent.parent
    brains = Path(os.getenv("BRAINS_DIR") or (Path(ctx.dir).resolve().parent.parent.parent / "brains"))
    return [state / ".staging", brains]


def register(ctx):
    cache = {}
    cong, hop_thu = CongZalo(), HopThu()

    def lay_kho() -> Kho:
        with _KHOA:
            if "kho" not in cache:
                cache["kho"] = Kho(ctx.data_dir / "cham-khach.sqlite3")
                ctx.on_unload(cache["kho"].dong)
            return cache["kho"]

    def lay_may() -> MayGui:
        with _KHOA:
            if "may" not in cache:
                kho = lay_kho_khong_khoa()
                cache["may"] = MayGui(kho, cong, hop_thu, _bao_anh, vault_root=lambda: _tim_nao(ctx, kho))
            return cache["may"]

    def lay_kho_khong_khoa() -> Kho:
        if "kho" not in cache:
            cache["kho"] = Kho(ctx.data_dir / "cham-khach.sqlite3")
            ctx.on_unload(cache["kho"].dong)
        return cache["kho"]

    web.dang_ky(ctx, lay_kho, cong, hop_thu, lay_may, lambda: _tim_nao(ctx, lay_kho()))
    tro_ly.dang_ky(ctx, tro_ly.TroLy(lay_kho, cong.ket_noi, lambda: _tim_nao(ctx, lay_kho()), ctx.data_dir,
                                     lambda: _thu_muc_doc(ctx), _bao_anh, _la_chu))
    nen.bat(ctx, lay_may)
