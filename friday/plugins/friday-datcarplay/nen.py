"""Luồng nền của CRM: 45 giây một vòng (giữ chế độ nháp, tự điền thông tin xe, tự soạn nháp, đối soát cuối ngày).

Friday nạp plugin nhiều lần (mỗi não một bản, thêm một bản cho trang web). Chỉ MỘT luồng làm việc:
- khoá file `nen.lock` trong thư mục dữ liệu plugin;
- luồng của bản nạp cũ tự thôi khi `sys.modules` đã trỏ sang bản mới, hoặc khi plugin bị tắt.
Việc cần MCP Zalo hay AI chạy trên vòng sự kiện chính của máy chủ (không dùng `asyncio.run` ở luồng này: kết nối
MCP gắn với vòng chính, mở vòng khác có thể làm Zalo mở phiên thứ hai và đá phiên đang nghe tin).
"""
from __future__ import annotations

import asyncio
import sys
import threading
import traceback
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

import yaml

CHU_KY_GIAY = 45
CHO_DAU_GIAY = 30
TRAN_MOT_VONG = 300


def _plugin_con_bat(plugin_dir: Path) -> bool:
    try:
        m = yaml.safe_load((plugin_dir / "plugin.yaml").read_text(encoding="utf-8")) or {}
        return bool(m.get("enabled"))
    except Exception:  # noqa: BLE001
        return False


def bat(ctx, lay_nv) -> None:
    goi = sys.modules.get(__package__)
    dung = threading.Event()
    ctx.on_unload(dung.set)

    def con_la_ban_moi() -> bool:
        return goi is not None and sys.modules.get(__package__) is goi

    def chay():
        if dung.wait(CHO_DAU_GIAY):
            return
        f = None
        try:
            while not dung.is_set() and con_la_ban_moi() and _plugin_con_bat(ctx.dir):
                if f is None:
                    f = _giu_khoa(Path(ctx.data_dir) / "nen.lock")
                if f is not None:
                    try:
                        nv = lay_nv()
                        vong = nv.cong.vong_chinh()
                        if vong is not None:
                            kq = asyncio.run_coroutine_threadsafe(nv.vong_nen(), vong).result(TRAN_MOT_VONG)
                            if any(kq.values()):
                                print(f"[friday-datcarplay] vòng nền: {kq}", file=sys.stderr)
                    except Exception:  # noqa: BLE001
                        print("[friday-datcarplay] vòng nền lỗi:\n" + traceback.format_exc()[-1500:], file=sys.stderr)
                dung.wait(CHU_KY_GIAY)
        finally:
            if f is not None:
                try:
                    if fcntl:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                    f.close()
                except OSError:
                    pass

    threading.Thread(target=chay, name="friday-datcarplay-nen", daemon=True).start()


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
