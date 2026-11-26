"""Luồng nền của plugin: 5 phút một vòng (hết hạn, hẹn giờ bài đã duyệt, xác minh bài đã lên,
bình luận link, chụp số liệu).

Friday nạp plugin nhiều lần (mỗi não một bản, thêm một bản cho trang web), mỗi lần gọi
`register()`. Để chỉ MỘT luồng chạy:
- khoá file `nen.lock` trong thư mục dữ liệu plugin: ai giữ khoá mới làm việc;
- luồng của bản nạp cũ tự thôi khi `sys.modules` đã trỏ sang bản nạp mới, hoặc khi plugin bị tắt.
Không dùng mô hình AI nào: chỉ là mã, không tốn lượt gọi.
"""
from __future__ import annotations

import asyncio
import sys
import threading
import time
import traceback
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

import yaml

CHU_KY_GIAY = 300
CHO_DAU_GIAY = 60


def _plugin_con_bat(plugin_dir: Path) -> bool:
    try:
        m = yaml.safe_load((plugin_dir / "plugin.yaml").read_text(encoding="utf-8")) or {}
        return bool(m.get("enabled"))
    except Exception:  # noqa: BLE001
        return False


def bat(ctx, tao_nghiep_vu) -> None:
    """Khởi động luồng nền cho bản nạp này. `tao_nghiep_vu()` trả NghiepVu của não mặc định."""
    goi = sys.modules.get(__package__)
    dung = threading.Event()
    ctx.on_unload(dung.set)

    def con_la_ban_moi() -> bool:
        return goi is not None and sys.modules.get(__package__) is goi

    def chay():
        time.sleep(CHO_DAU_GIAY)
        f = None
        try:
            while not dung.is_set() and con_la_ban_moi() and _plugin_con_bat(ctx.dir):
                if f is None:
                    f = _giu_khoa(Path(ctx.data_dir) / "nen.lock")
                if f is not None:
                    try:
                        nv = tao_nghiep_vu()
                        if nv is not None:
                            kq = asyncio.run(nv.mot_vong_nen())
                            if any(kq.values()):
                                print(f"[friday-noi-dung] vòng nền: {kq}", file=sys.stderr)
                    except Exception:  # noqa: BLE001
                        print("[friday-noi-dung] vòng nền lỗi:\n" + traceback.format_exc()[-1500:], file=sys.stderr)
                dung.wait(CHU_KY_GIAY)
        finally:
            if f is not None:
                try:
                    if fcntl:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                    f.close()
                except OSError:
                    pass

    threading.Thread(target=chay, name="friday-noi-dung-nen", daemon=True).start()


def _giu_khoa(p: Path):
    """Mở và giữ khoá độc quyền; None nếu luồng khác đang giữ."""
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        f = open(p, "a+")
    except OSError:
        return None
    if fcntl is None:
        return f
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None
