"""Sổ của FRIDAY nhiều khách: khách, tài khoản, phiên đăng nhập, lượng AI đã dùng (SQLite).

Cổng (`cong.py`) và thợ (`tho.py`) cùng đọc file này. Mã vé, mã phiên, mã đặt mật khẩu chỉ lưu dạng băm. Mật khẩu nội bộ
của từng bản FRIDAY và khoá AI của từng khách KHÔNG lưu: tính ra từ FRIDAY_BI_MAT + số `phien_khoa`, nên tăng
`phien_khoa` là đổi cả hai.

Tiền tính bằng micro-USD (1 USD = 1.000.000) để không cộng số lẻ.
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
from datetime import datetime, timedelta, timezone

USD = 1_000_000
GIO_VN = timezone(timedelta(hours=7))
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
  han_muc INTEGER NOT NULL CHECK(han_muc >= 0), phien_khoa INTEGER NOT NULL DEFAULT 1,
  may TEXT NOT NULL DEFAULT 'cho', may_loi TEXT NOT NULL DEFAULT '',
  viec TEXT NOT NULL DEFAULT '', sao_luu_luc INTEGER NOT NULL DEFAULT 0, tao_luc INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS tai_khoan(
  id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, mk TEXT NOT NULL DEFAULT '',
  quan_tri INTEGER NOT NULL DEFAULT 0, khach_id INTEGER REFERENCES khach(id), tao_luc INTEGER NOT NULL,
  CHECK((quan_tri = 1 AND khach_id IS NULL) OR (quan_tri = 0 AND khach_id IS NOT NULL)));
CREATE TABLE IF NOT EXISTS ma(
  bam TEXT PRIMARY KEY, loai TEXT NOT NULL, tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id), het INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS dung(
  id INTEGER PRIMARY KEY AUTOINCREMENT, khach_id INTEGER NOT NULL REFERENCES khach(id), thang TEXT NOT NULL,
  luc INTEGER NOT NULL, model TEXT NOT NULL, vao INTEGER NOT NULL DEFAULT 0, ra INTEGER NOT NULL DEFAULT 0,
  tien INTEGER NOT NULL, trang_thai TEXT NOT NULL CHECK(trang_thai IN ('giu','xong','uoc')));
CREATE INDEX IF NOT EXISTS dung_thang ON dung(khach_id, thang);
"""


class Loi(Exception):
    """Lỗi nói thẳng được với người dùng."""


def _bam(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


def thang_nay(luc: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if luc is None else luc, GIO_VN).strftime("%Y-%m")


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
    def _tinh(self, loai: str, k) -> str:
        return hmac.new(self._bi_mat, f"{loai}:{k['id']}:{k['phien_khoa']}".encode(), hashlib.sha256).hexdigest()

    def mk_ban(self, k) -> str:
        return self._tinh("ban", k)

    def khoa_ai(self, k) -> str:
        return f"fk_{k['id']}_{self._tinh('ai', k)}"

    def khach_theo_khoa(self, khoa: str):
        m = re.fullmatch(r"fk_(\d{1,12})_[0-9a-f]{64}", khoa or "", re.ASCII)
        k = self.khach(int(m[1])) if m else None
        return k if k and k["trang_thai"] == "bat" and hmac.compare_digest(self.khoa_ai(k), khoa) else None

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
                """SELECT k.*, (SELECT email FROM tai_khoan t WHERE t.khach_id=k.id ORDER BY id LIMIT 1) AS email,
                   (SELECT COALESCE(SUM(tien),0) FROM dung d WHERE d.khach_id=k.id AND d.thang=?) AS da_dung
                   FROM khach k ORDER BY k.id DESC""", (thang_nay(),)).fetchall()

    def tao_khach(self, slug: str, ten: str, email: str, han_muc: int) -> tuple[int, str]:
        slug, ten, email = slug.strip().lower(), ten.strip(), email.strip().lower()
        if not (3 <= len(slug) <= 30 and SLUG.fullmatch(slug)) or slug in SLUG_CAM:
            raise Loi("Địa chỉ riêng cần 3 tới 30 ký tự: chữ thường không dấu, số, gạch ngang, bắt đầu bằng chữ.")
        if not ten or len(ten) > 100:
            raise Loi("Tên khách cần từ 1 tới 100 ký tự.")
        if not EMAIL.fullmatch(email) or len(email) > 200:
            raise Loi("Email chưa đúng.")
        if han_muc < 0:
            raise Loi("Hạn mức không được âm.")
        now = int(time.time())
        try:
            with self.mo(True) as c:
                kid = c.execute("INSERT INTO khach(slug,ten,han_muc,tao_luc) VALUES(?,?,?,?)", (slug, ten, han_muc, now)).lastrowid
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

    def dat_han_muc(self, kid: int, han_muc: int) -> None:
        if han_muc < 0:
            raise Loi("Hạn mức không được âm.")
        with self.mo(True) as c:
            c.execute("UPDATE khach SET han_muc=? WHERE id=?", (han_muc, kid))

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

    # ---- lượng AI ------------------------------------------------------------------------
    def da_dung(self, kid: int) -> int:
        with self.mo() as c:
            return c.execute("SELECT COALESCE(SUM(tien),0) FROM dung WHERE khach_id=? AND thang=?", (kid, thang_nay())).fetchone()[0]

    def giu_tien(self, kid: int, model: str, tinh) -> tuple[int, int] | None:
        """Giữ chỗ trước khi gọi AI, trong một giao dịch, nên nhiều lượt cùng lúc không vượt hạn mức.

        `tinh(con_lai)` trả (số tiền giữ, số token ra tối đa) hoặc None nếu không đủ. Trả (mã giữ, token ra)."""
        with self.mo(True) as c:
            k = c.execute("SELECT han_muc FROM khach WHERE id=? AND trang_thai='bat'", (kid,)).fetchone()
            if not k:
                return None
            thang = thang_nay()
            da = c.execute("SELECT COALESCE(SUM(tien),0) FROM dung WHERE khach_id=? AND thang=?", (kid, thang)).fetchone()[0]
            kq = tinh(k["han_muc"] - da)
            if not kq:
                return None
            mid = c.execute("INSERT INTO dung(khach_id,thang,luc,model,tien,trang_thai) VALUES(?,?,?,?,?,'giu')",
                            (kid, thang, int(time.time()), model, kq[0])).lastrowid
            return mid, kq[1]

    def chot_tien(self, mid: int, tien: int, vao: int, ra: int, uoc: bool = False) -> None:
        with self.mo(True) as c:
            c.execute("UPDATE dung SET tien=?, vao=?, ra=?, trang_thai=? WHERE id=? AND trang_thai='giu'",
                      (max(0, tien), vao, ra, "uoc" if uoc else "xong", mid))

    def bo_giu(self, mid: int) -> None:
        with self.mo(True) as c:
            c.execute("DELETE FROM dung WHERE id=? AND trang_thai='giu'", (mid,))

    def don_giu_treo(self) -> int:
        """Cổng tắt giữa chừng: AI có thể đã chạy, nên phần giữ được tính luôn (ghi rõ là ước lượng)."""
        with self.mo(True) as c:
            return c.execute("UPDATE dung SET trang_thai='uoc' WHERE trang_thai='giu'").rowcount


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
