"""Luồng nền chạy bộ máy gửi.

FRIDAY nạp plugin nhiều lần (mỗi não một bản, thêm một bản cho trang web), nên chỉ MỘT luồng được làm việc:
- giữ khoá file `may.lock` trong thư mục dữ liệu plugin;
- luồng của bản nạp cũ tự thôi khi `sys.modules` đã trỏ sang bản mới, hoặc khi plugin bị tắt.
Luồng có vòng asyncio riêng; không đụng vòng sự kiện của FRIDAY.
"""
from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
import traceback
from pathlib import Path

try:
    import fcntl
except ImportError:      # pragma: no cover
    fcntl = None

import yaml

CHO_DAU_GIAY = 20
NHIP_GIAY = 20


def _plugin_con_bat(plugin_dir: Path) -> bool:
    try:
        m = yaml.safe_load((plugin_dir / "plugin.yaml").read_text(encoding="utf-8")) or {}
        return bool(m.get("enabled"))
    except Exception:  # noqa: BLE001
        return False


def ghi_loi(chu: str) -> None:
    print(f"[friday-cham-khach-zalo] {chu}", file=sys.stderr)


def _giu_khoa(p: Path):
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


def bat(ctx, lay_may) -> None:
    """`lay_may()` trả MayGui (dựng một lần)."""
    goi = sys.modules.get(__package__)
    dung = threading.Event()
    ctx.on_unload(dung.set)
    trang_thai = {"nhip_luc": 0.0, "ket_qua": "", "loi": ""}

    def con_chay() -> bool:
        return (not dung.is_set() and goi is not None and sys.modules.get(__package__) is goi
                and _plugin_con_bat(ctx.dir))

    def chay():
        if dung.wait(CHO_DAU_GIAY):
            return
        f = None
        vong = asyncio.new_event_loop()
        try:
            while con_chay():
                if f is None:
                    f = _giu_khoa(Path(ctx.data_dir) / "may.lock")
                    if f is None:
                        dung.wait(30)
                        continue
                try:
                    kq = vong.run_until_complete(lay_may().mot_nhip())
                    trang_thai.update(nhip_luc=time.time(), ket_qua=str(kq)[:300], loi="")
                    if kq and not kq.startswith(("cho", "ngoai_gio", "chu_nhat", "khong_co", "dung_tat_ca")):
                        ghi_loi(kq)
                except Exception:  # noqa: BLE001
                    loi = traceback.format_exc()[-1500:]
                    trang_thai.update(nhip_luc=time.time(), loi=loi[-300:])
                    ghi_loi("nhịp lỗi:\n" + loi)
                try:
                    (Path(ctx.data_dir) / "trang-thai.json").write_text(json.dumps(trang_thai, ensure_ascii=False),
                                                                        encoding="utf-8")
                except OSError:
                    pass
                dung.wait(NHIP_GIAY)
        finally:
            try:
                vong.close()
            except Exception:  # noqa: BLE001
                pass
            if f is not None:
                try:
                    if fcntl:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                    f.close()
                except OSError:
                    pass

    threading.Thread(target=chay, name="friday-cham-khach-zalo", daemon=True).start()
    return trang_thai


def doc_trang_thai(data_dir) -> dict:
    """Nhịp cuối của luồng nền (luồng có thể nằm ở bản nạp khác của plugin nên đọc qua tệp)."""
    try:
        return json.loads((Path(data_dir) / "trang-thai.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
