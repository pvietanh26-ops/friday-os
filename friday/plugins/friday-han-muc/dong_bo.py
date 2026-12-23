"""Đồng bộ với FRIDAY chủ: gửi số token theo ngày, nhận trần và số dư mua thêm.

Gửi lặp không cộng hai lần (FRIDAY chủ ghi đè theo ngày). Lỗi mạng hay bị từ chối thì giữ hạn mức nhận lần cuối và
ghi lý do để trang hiện. Một luồng nền làm việc này mỗi vài phút; giữa nhiều bản nạp plugin, khóa tệp bảo đảm chỉ
một luồng chạy theo nhịp.
"""
from __future__ import annotations

import re
import sys
import threading
import time
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None

from . import so_hoc

DUONG_DONG_BO = "/ext/friday-han-muc/api/nv/dong-bo"
_TUAN_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LY_DO = {
    401: "Mã nối không đúng. Nhờ người quản lý tạo mã mới.",
    403: "Mã nối đã bị thu hồi. Nhờ người quản lý tạo mã mới.",
    409: "FRIDAY chủ chưa nhận máy này. Nhờ người quản lý xác nhận máy mới trong trang Hạn mức.",
    429: "FRIDAY chủ tạm chặn vì có nhiều lần gửi sai mã. Thử lại sau ít phút.",
}


def gui_httpx(url: str, headers: dict, body: dict) -> tuple:
    import httpx
    with httpx.Client(timeout=15) as c:
        r = c.post(url, json=body, headers=headers)
    try:
        d = r.json()
    except ValueError:
        d = {}
    return r.status_code, d if isinstance(d, dict) else {}


def _so_khong_am(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _han_muc_hop_le(d: dict) -> bool:
    return (_so_khong_am(d.get("tran_tuan")) and _so_khong_am(d.get("so_du_mua"))
            and isinstance(d.get("tuan"), str) and bool(_TUAN_RE.match(d["tuan"]))
            and isinstance(d.get("lien_he", ""), str) and isinstance(d.get("ten", ""), str))


def dong_bo_mot_lan(kho, cau_hinh: dict, may_id: str, bi_chan: bool, gui=gui_httpx, dong_ho=time.time) -> dict:
    luc = dong_ho()

    def that_bai(loi: str) -> dict:
        kho.ghi_dong_bo(False, loi, luc)
        return {"ok": False, "loi": loi}

    if cau_hinh.get("vai") != "nhan_vien":
        return that_bai("Cấu hình hạn mức trên máy này bị lỗi: " + str(cau_hinh.get("loi") or ""))
    body = {"may_id": may_id, "dia_chi": cau_hinh.get("dia_chi", ""),
            "ngay": kho.dung_theo_ngay(so_hoc.NGAY_GUI, luc), "bi_chan": bool(bi_chan)}
    try:
        ma, d = gui(cau_hinh["may_chu"] + DUONG_DONG_BO, {"Authorization": "Bearer " + cau_hinh["ma_noi"]}, body)
    except Exception as e:  # noqa: BLE001 - mạng hỏng thì giữ hạn mức cũ
        return that_bai(f"Không kết nối được FRIDAY chủ ({type(e).__name__}).")
    if ma != 200:
        return that_bai(_LY_DO.get(ma, f"FRIDAY chủ trả lỗi {ma}."))
    if not _han_muc_hop_le(d):
        return that_bai("FRIDAY chủ trả dữ liệu không đọc được.")
    kho.luu_han_muc(d)
    kho.ghi_dong_bo(True, "", luc)
    return {"ok": True, "loi": ""}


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


class NenDongBo:
    def __init__(self, chay, khoa: Path, nhip: float = so_hoc.NHIP_DONG_BO_GIAY, cho_dau: float = 5):
        self._chay, self._duong_khoa, self._nhip, self._cho_dau = chay, Path(khoa), nhip, cho_dau
        self._dung = threading.Event()
        self._danh_thuc = threading.Event()
        self._giu = False
        self._mot_lan = threading.Lock()

    def chay_ngay(self) -> dict:
        with self._mot_lan:
            try:
                return self._chay()
            except Exception as e:  # noqa: BLE001
                print(f"[friday-han-muc] đồng bộ lỗi: {e}", file=sys.stderr)
                return {"ok": False, "loi": f"Đồng bộ lỗi ({type(e).__name__})."}

    def kich(self) -> None:
        """Đồng bộ ngay (sau khi vừa bị chặn)."""
        if self._giu:
            self._danh_thuc.set()
        elif not self._mot_lan.locked():
            threading.Thread(target=self.chay_ngay, name="friday-han-muc-kich", daemon=True).start()

    def _vong(self) -> None:
        f = None
        try:
            while not self._dung.is_set():
                if f is None:
                    f = _giu_khoa(self._duong_khoa)
                    if f is None:
                        self._dung.wait(30)
                        continue
                    self._giu = True
                    self._danh_thuc.wait(self._cho_dau)
                if self._dung.is_set():
                    break
                self._danh_thuc.clear()
                self.chay_ngay()
                self._danh_thuc.wait(self._nhip)
        finally:
            self._giu = False
            if f is not None:
                try:
                    if fcntl:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                    f.close()
                except OSError:
                    pass

    def bat(self) -> None:
        threading.Thread(target=self._vong, name="friday-han-muc", daemon=True).start()

    def dung(self) -> None:
        self._dung.set()
        self._danh_thuc.set()
