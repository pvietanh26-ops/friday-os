"""Đăng nhập riêng của trang CRM (anh Đạt không dùng tài khoản FRIDAY).

- Mật khẩu băm scrypt kèm muối; so bằng `hmac.compare_digest`.
- Mã phiên ngẫu nhiên 32 byte, kho chỉ giữ bản băm SHA-256; hết hạn sau 30 ngày không dùng (gia hạn khi dùng).
- Sai 5 lần thì khoá 15 phút, tính riêng theo tên đăng nhập và theo địa chỉ IP.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from typing import Optional

from .kho import Kho, LoiKho

SO_LAN_SAI = 5
KHOA_GIAY = 15 * 60
CUA_SO_GIAY = 15 * 60
PHIEN_GIAY = 30 * 86400
GIA_HAN_SAU_GIAY = 3600
MAT_KHAU_TOI_THIEU = 10
_TEN = re.compile(r"^[a-z0-9._-]{3,32}$")
_N, _R, _P = 2 ** 14, 8, 1


class LoiDangNhap(LoiKho):
    def __init__(self, cau: str, cho_giay: int = 0):
        super().__init__(cau)
        self.cho_giay = cho_giay


def _bam_mat_khau(mk: str, muoi: bytes) -> bytes:
    return hashlib.scrypt(mk.encode("utf-8"), salt=muoi, n=_N, r=_R, p=_P, maxmem=64 * 1024 * 1024, dklen=32)


def tao_bam(mk: str) -> str:
    muoi = secrets.token_bytes(16)
    b = _bam_mat_khau(mk, muoi)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(muoi).decode()}${base64.b64encode(b).decode()}"


def khop(mk: str, bam: str) -> bool:
    try:
        _ten, n, r, p, muoi, h = bam.split("$")
        b = hashlib.scrypt(mk.encode("utf-8"), salt=base64.b64decode(muoi), n=int(n), r=int(r), p=int(p),
                           maxmem=64 * 1024 * 1024, dklen=32)
        return hmac.compare_digest(b, base64.b64decode(h))
    except (ValueError, TypeError):
        return False


_BAM_GIA = None


def _bam_gia() -> str:
    """Bản băm giả để tên không tồn tại vẫn tốn đúng một lần scrypt (không lộ tên nào có thật qua thời gian chờ)."""
    global _BAM_GIA
    if _BAM_GIA is None:
        _BAM_GIA = tao_bam(secrets.token_hex(8))
    return _BAM_GIA


def _bam_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class XacThuc:
    def __init__(self, kho: Kho):
        self.kho = kho

    # ---------- tài khoản (chỉ trang quản trị gọi) ----------
    def dat_mat_khau(self, ten: str, mk: str) -> None:
        ten = str(ten or "").strip().lower()
        if not _TEN.match(ten):
            raise LoiKho("Tên đăng nhập 3-32 ký tự: chữ thường không dấu, số, dấu chấm, gạch.")
        mk = str(mk or "")
        if len(mk) < MAT_KHAU_TOI_THIEU:
            raise LoiKho(f"Mật khẩu tối thiểu {MAT_KHAU_TOI_THIEU} ký tự.")
        t = self.kho.now()
        self.kho._x("INSERT INTO nguoi_dung(ten, bam, tao_luc, doi_luc) VALUES(?,?,?,?)"
                    " ON CONFLICT(ten) DO UPDATE SET bam=excluded.bam, doi_luc=excluded.doi_luc",
                    (ten, tao_bam(mk), t, t))
        # Đổi mật khẩu thì mọi phiên cũ hết hiệu lực.
        self.kho._x("DELETE FROM phien WHERE ten=?", (ten,))

    def xoa_nguoi_dung(self, ten: str) -> None:
        self.kho._x("DELETE FROM phien WHERE ten=?", (ten,))
        self.kho._x("DELETE FROM nguoi_dung WHERE ten=?", (ten,))

    def thu_hoi(self, ten: str) -> int:
        return self.kho._x("DELETE FROM phien WHERE ten=?", (ten,)).rowcount

    def ds_nguoi_dung(self) -> list:
        ds = self.kho._q("SELECT ten, tao_luc, doi_luc FROM nguoi_dung ORDER BY ten")
        for d in ds:
            d["so_phien"] = int(self.kho._q("SELECT COUNT(*) AS n FROM phien WHERE ten=? AND het_han>?",
                                            (d["ten"], self.kho.now()))[0]["n"])
        return ds

    # ---------- khoá khi sai nhiều ----------
    def _con_khoa(self, khoa: str) -> int:
        r = self.kho._q("SELECT khoa_den FROM dang_nhap_sai WHERE khoa=?", (khoa,))
        con = int((r[0]["khoa_den"] if r else 0) - self.kho.now())
        return max(0, con)

    def _ghi_sai(self, khoa: str) -> bool:
        """Ghi một lần sai. True nếu lần này làm khoá."""
        t = self.kho.now()
        r = self.kho._q("SELECT so, dau FROM dang_nhap_sai WHERE khoa=?", (khoa,))
        if not r or t - r[0]["dau"] > CUA_SO_GIAY:
            so, dau = 1, t
        else:
            so, dau = r[0]["so"] + 1, r[0]["dau"]
        khoa_den = t + KHOA_GIAY if so >= SO_LAN_SAI else 0
        self.kho._x("INSERT INTO dang_nhap_sai(khoa, so, dau, khoa_den) VALUES(?,?,?,?) ON CONFLICT(khoa) DO UPDATE"
                    " SET so=excluded.so, dau=excluded.dau, khoa_den=excluded.khoa_den",
                    (khoa, 0 if khoa_den else so, t if khoa_den else dau, khoa_den))
        return bool(khoa_den)

    # ---------- đăng nhập ----------
    def dang_nhap(self, ten: str, mk: str, ip: str = "") -> dict:
        """{"token", "ten", "khoa_vua_bat"}; sai thì LoiDangNhap (câu chung, không nói tên có tồn tại hay không)."""
        ten = str(ten or "").strip().lower()[:64]
        khoa_ten, khoa_ip = f"ten:{ten}", f"ip:{ip or '?'}"
        cho = max(self._con_khoa(khoa_ten), self._con_khoa(khoa_ip))
        if cho:
            raise LoiDangNhap(f"Đăng nhập sai nhiều lần. Thử lại sau {max(1, cho // 60)} phút.", cho)
        r = self.kho._q("SELECT bam FROM nguoi_dung WHERE ten=?", (ten,))
        dung = khop(str(mk or ""), r[0]["bam"] if r else _bam_gia()) and bool(r)
        if not dung:
            k1 = self._ghi_sai(khoa_ten)
            k2 = self._ghi_sai(khoa_ip)
            e = LoiDangNhap("Sai tên đăng nhập hoặc mật khẩu.")
            e.khoa_vua_bat = k1 or k2
            raise e
        self.kho._x("DELETE FROM dang_nhap_sai WHERE khoa=?", (khoa_ten,))
        token = secrets.token_urlsafe(32)
        t = self.kho.now()
        self.kho._x("INSERT INTO phien(bam_token, ten, tao_luc, het_han, dung_luc, ip) VALUES(?,?,?,?,?,?)",
                    (_bam_token(token), ten, t, t + PHIEN_GIAY, t, ip[:64]))
        self.kho._x("DELETE FROM phien WHERE het_han<?", (t,))
        return {"token": token, "ten": ten}

    def kiem_phien(self, token: str) -> Optional[str]:
        """Tên người dùng nếu phiên còn hạn, None nếu không. Gia hạn trượt (ghi tối đa mỗi giờ một lần)."""
        token = str(token or "")
        if not token or len(token) > 200:
            return None
        h = _bam_token(token)
        r = self.kho._q("SELECT ten, het_han, dung_luc FROM phien WHERE bam_token=?", (h,))
        t = self.kho.now()
        if not r or r[0]["het_han"] < t:
            return None
        if t - r[0]["dung_luc"] > GIA_HAN_SAU_GIAY:
            self.kho._x("UPDATE phien SET het_han=?, dung_luc=? WHERE bam_token=?", (t + PHIEN_GIAY, t, h))
        return r[0]["ten"]

    def dang_xuat(self, token: str) -> None:
        self.kho._x("DELETE FROM phien WHERE bam_token=?", (_bam_token(str(token or "")),))

    def doi_mat_khau(self, ten: str, mk_cu: str, mk_moi: str) -> None:
        r = self.kho._q("SELECT bam FROM nguoi_dung WHERE ten=?", (ten,))
        if not r or not khop(str(mk_cu or ""), r[0]["bam"]):
            raise LoiKho("Mật khẩu cũ không đúng.")
        self.dat_mat_khau(ten, mk_moi)
