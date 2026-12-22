"""Sổ của FRIDAY nhiều khách: khách, tài khoản, phiên đăng nhập (SQLite).

Cổng (`cong.py`) và thợ (`tho.py`) cùng đọc file này. Mã vé, mã phiên, mã đặt mật khẩu chỉ lưu dạng băm. Mật khẩu nội bộ
của từng bản FRIDAY KHÔNG lưu: tính ra từ FRIDAY_BI_MAT + số `phien_khoa`, nên tăng `phien_khoa` là đổi nó.
Khoá AI là của khách, nằm trong bản FRIDAY của khách, không bao giờ vào sổ này.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import sys
import time
from contextlib import contextmanager

SLUG = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
SLUG_CAM = {"app", "www", "admin", "quan-tri", "api", "mail", "smtp", "ftp", "cong", "tho", "caddy", "static", "ns1", "ns2"}
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
HAN_VE = 60                      # vé chuyển từ cổng sang tên miền của khách
HAN_MA = 7 * 86400               # link đặt mật khẩu
HAN_PHIEN = 14 * 86400

BANG = """
CREATE TABLE IF NOT EXISTS khach(
  id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT NOT NULL UNIQUE, ten TEXT NOT NULL,
  trang_thai TEXT NOT NULL DEFAULT 'bat' CHECK(trang_thai IN ('bat','khoa','dong')),
  phien_khoa INTEGER NOT NULL DEFAULT 1,
  may TEXT NOT NULL DEFAULT 'cho', may_loi TEXT NOT NULL DEFAULT '',
  viec TEXT NOT NULL DEFAULT '', sao_luu_luc INTEGER NOT NULL DEFAULT 0, tao_luc INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tai_khoan(
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, mk TEXT NOT NULL DEFAULT '',
  quan_tri INTEGER NOT NULL DEFAULT 0, khach_id INTEGER REFERENCES khach(id), tao_luc INTEGER NOT NULL,
  CHECK((quan_tri = 1 AND khach_id IS NULL) OR (quan_tri = 0 AND khach_id IS NOT NULL)));
CREATE TABLE IF NOT EXISTS ma(
  bam TEXT PRIMARY KEY, loai TEXT NOT NULL, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), het INTEGER NOT NULL);
"""


class Loi(Exception):
    """Lỗi nói thẳng được với người dùng."""


def _bam(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


def bam_mk(mk: str) -> str:
    muoi = secrets.token_bytes(16)
    return muoi.hex() + "$" + hashlib.scrypt(mk.encode(), salt=muoi, n=2**15, r=8, p=1, maxmem=2**26).hex()


def dung_mk(mk: str, luu: str) -> bool:
    muoi, _, bam = (luu or bam_mk_gia()).partition("$")
    tinh = hashlib.scrypt(mk.encode(), salt=bytes.fromhex(muoi), n=2**15, r=8, p=1, maxmem=2**26).hex()
    return hmac.compare_digest(tinh, bam) and bool(luu)


def bam_mk_gia() -> str:       # email lạ cũng tốn đúng từng ấy thời gian, nên không dò được email nào có thật
    return "00" * 16 + "$" + "00" * 64


class Kho:
    def __init__(self, duong: str, bi_mat: str):
        if len(bi_mat) < 32:
            raise Loi("FRIDAY_BI_MAT phải dài ít nhất 32 ký tự (tạo bằng: openssl rand -hex 32)")
        self.duong, self._bi_mat = duong, bi_mat.encode()
        with self.mo() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript(BANG)
        os.chmod(duong, 0o600)

    @contextmanager
    def mo(self, ghi: bool = False):
        c = sqlite3.connect(self.duong, timeout=15, isolation_level=None)
        c.row_factory = sqlite3.Row
        try:
            c.execute("PRAGMA foreign_keys=ON")
            if ghi:
                c.execute("BEGIN IMMEDIATE")
            yield c
            if ghi:
                c.execute("COMMIT")
        except BaseException:
            if c.in_transaction:
                c.execute("ROLLBACK")
            raise
        finally:
            c.close()

    # ---- khoá tính ra, không lưu -------------------------------------------------------
    def mk_ban(self, k) -> str:
        return hmac.new(self._bi_mat, f"ban:{k['id']}:{k['phien_khoa']}".encode(), hashlib.sha256).hexdigest()

    # ---- khách ------------------------------------------------------------------------
    def khach(self, kid: int):
        with self.mo() as c:
            return c.execute("SELECT * FROM khach WHERE id=?", (kid,)).fetchone()

    def khach_slug(self, slug: str):
        with self.mo() as c:
            return c.execute("SELECT * FROM khach WHERE slug=?", (slug,)).fetchone()

    def ds_khach(self) -> list:
        with self.mo() as c:
            return c.execute(
                """SELECT k.*, (SELECT email FROM tai_khoan t WHERE t.khach_id=k.id ORDER BY id LIMIT 1) AS email
                   FROM khach k ORDER BY k.id DESC""").fetchall()

    def tao_khach(self, slug: str, ten: str, email: str) -> tuple[int, str]:
        slug, ten, email = slug.strip().lower(), ten.strip(), email.strip().lower()
        if not (3 <= len(slug) <= 30 and SLUG.fullmatch(slug)) or slug in SLUG_CAM:
            raise Loi("Địa chỉ riêng cần 3 tới 30 ký tự: chữ thường không dấu, số, gạch ngang, bắt đầu bằng chữ.")
        if not ten or len(ten) > 100:
            raise Loi("Tên khách cần từ 1 tới 100 ký tự.")
        if not EMAIL.fullmatch(email) or len(email) > 200:
            raise Loi("Email chưa đúng.")
        now = int(time.time())
        try:
            with self.mo(True) as c:
                kid = c.execute("INSERT INTO khach(slug,ten,tao_luc) VALUES(?,?,?)", (slug, ten, now)).lastrowid
                tid = c.execute("INSERT INTO tai_khoan(email,khach_id,tao_luc) VALUES(?,?,?)", (email, kid, now)).lastrowid
        except sqlite3.IntegrityError:
            raise Loi("Địa chỉ riêng hoặc email này đã có khách dùng.") from None
        return kid, self.cap_ma("mat_khau", tid, HAN_MA)

    def dat_trang_thai(self, kid: int, tt: str) -> None:
        with self.mo(True) as c:
            c.execute("UPDATE khach SET trang_thai=? WHERE id=?", (tt, kid))
            if tt != "bat":
                c.execute("DELETE FROM ma WHERE loai IN ('phien','ban','ve') AND tai_khoan_id IN "
                          "(SELECT id FROM tai_khoan WHERE khach_id=?)", (kid,))

    def doi_khoa(self, kid: int) -> None:
        with self.mo(True) as c:
            c.execute("UPDATE khach SET phien_khoa=phien_khoa+1 WHERE id=?", (kid,))

    def ghi_may(self, kid: int, may: str, loi: str = "") -> None:
        with self.mo(True) as c:
            c.execute("UPDATE khach SET may=?, may_loi=? WHERE id=? AND (may<>? OR may_loi<>?)", (may, loi[:500], kid, may, loi[:500]))

    def ghi_viec(self, kid: int, viec: str) -> None:
        with self.mo(True) as c:
            c.execute("UPDATE khach SET viec=? WHERE id=?", (viec, kid))

    def ghi_sao_luu(self, kid: int) -> None:
        with self.mo(True) as c:
            c.execute("UPDATE khach SET sao_luu_luc=? WHERE id=?", (int(time.time()), kid))

    # ---- tài khoản, phiên ----------------------------------------------------------------
    def tao_quan_tri(self, email: str) -> str:
        email = email.strip().lower()
        if not EMAIL.fullmatch(email):
            raise Loi("Email chưa đúng.")
        with self.mo(True) as c:
            t = c.execute("SELECT * FROM tai_khoan WHERE email=?", (email,)).fetchone()
            if t and not t["quan_tri"]:
                raise Loi("Email này đang là tài khoản khách.")
            tid = t["id"] if t else c.execute("INSERT INTO tai_khoan(email,quan_tri,tao_luc) VALUES(?,1,?)",
                                              (email, int(time.time()))).lastrowid
        return self.cap_ma("mat_khau", tid, HAN_MA)

    def ma_mat_khau_khach(self, kid: int) -> str:
        with self.mo() as c:
            t = c.execute("SELECT id FROM tai_khoan WHERE khach_id=? ORDER BY id LIMIT 1", (kid,)).fetchone()
        if not t:
            raise Loi("Khách này chưa có tài khoản.")
        return self.cap_ma("mat_khau", t["id"], HAN_MA)

    def dang_nhap(self, email: str, mk: str):
        with self.mo() as c:
            t = c.execute("SELECT * FROM tai_khoan WHERE email=?", (email.strip().lower(),)).fetchone()
        return t if dung_mk(mk, t["mk"] if t else "") else None

    def dat_mat_khau(self, ma: str, mk: str) -> int:
        if not 10 <= len(mk) <= 200:
            raise Loi("Mật khẩu cần từ 10 tới 200 ký tự.")
        bam = bam_mk(mk)
        with self.mo(True) as c:
            d = c.execute("DELETE FROM ma WHERE bam=? AND loai='mat_khau' AND het>? RETURNING tai_khoan_id",
                          (_bam(ma), int(time.time()))).fetchall()
            if not d:
                raise Loi("Link đặt mật khẩu đã dùng rồi hoặc hết hạn. Hãy xin link mới.")
            tid = d[0][0]
            c.execute("UPDATE tai_khoan SET mk=? WHERE id=?", (bam, tid))
            c.execute("DELETE FROM ma WHERE tai_khoan_id=?", (tid,))       # đăng xuất mọi nơi, huỷ link cũ
        return tid

    def cap_ma(self, loai: str, tid: int, han: int) -> str:
        ma, now = secrets.token_urlsafe(32), int(time.time())
        with self.mo(True) as c:
            c.execute("DELETE FROM ma WHERE het<=?", (now,))
            if loai == "mat_khau":
                c.execute("DELETE FROM ma WHERE loai='mat_khau' AND tai_khoan_id=?", (tid,))
            c.execute("INSERT INTO ma VALUES(?,?,?,?)", (_bam(ma), loai, tid, now + han))
        return ma

    def doc_ma(self, loai: str, ma: str):
        """Tài khoản giữ mã còn hạn. loai: phien (cookie ở cổng) | ban (cookie ở tên miền khách) | mat_khau."""
        if not ma:
            return None
        with self.mo() as c:
            return c.execute("SELECT t.* FROM ma m JOIN tai_khoan t ON t.id=m.tai_khoan_id WHERE m.bam=? AND m.loai=? AND m.het>?",
                             (_bam(ma), loai, int(time.time()))).fetchone()

    def dung_ve(self, ma: str):
        with self.mo(True) as c:
            d = c.execute("DELETE FROM ma WHERE bam=? AND loai='ve' AND het>? RETURNING tai_khoan_id", (_bam(ma), int(time.time()))).fetchall()
            return c.execute("SELECT * FROM tai_khoan WHERE id=?", (d[0][0],)).fetchone() if d else None

    def dang_xuat(self, tid: int) -> None:
        with self.mo(True) as c:
            c.execute("DELETE FROM ma WHERE tai_khoan_id=? AND loai IN ('phien','ban','ve')", (tid,))

def tu_moi_truong() -> Kho:
    return Kho(os.environ.get("FRIDAY_SO", "/so/friday.db"), os.environ.get("FRIDAY_BI_MAT", ""))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "tao-quan-tri":
        raise SystemExit("Dùng: python kho.py tao-quan-tri <email>")
    try:
        _ma = tu_moi_truong().tao_quan_tri(sys.argv[2])
    except Loi as e:
        raise SystemExit(str(e))
    print(f"Mở link này để đặt mật khẩu quản trị (dùng một lần, hạn 7 ngày):\n"
          f"{os.environ.get('FRIDAY_GIAO_THUC', 'https')}://{os.environ['FRIDAY_MIEN']}/dat-mat-khau?ma={_ma}")
