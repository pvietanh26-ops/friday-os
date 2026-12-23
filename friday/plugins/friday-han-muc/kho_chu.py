"""Kho trên FRIDAY chủ: nhân viên, trần tuần, sổ cộng thêm (chỉ thêm dòng), mã nối (chỉ lưu băm), số báo về theo ngày.

Nguồn sự thật: trần và sổ cộng thêm ở đây; số dùng do FRIDAY nhân viên đếm và báo về (ghi đè theo ngày, nên gửi
lặp không cộng hai lần). Công thức số dư nằm ở so_hoc.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from . import so_hoc

_BANG = """
CREATE TABLE IF NOT EXISTS nhan_vien (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    tran_tuan INTEGER NOT NULL,
    ma_bam TEXT,
    thu_hoi INTEGER NOT NULL DEFAULT 0,
    may_id TEXT,
    may_la TEXT,
    may_la_luc REAL,
    dia_chi TEXT NOT NULL DEFAULT '',
    bao_luc REAL,
    bi_chan INTEGER NOT NULL DEFAULT 0,
    bao_ngat_tuan TEXT,
    tao_luc REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS cong_them (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nv_id INTEGER NOT NULL,
    luc REAL NOT NULL,
    so_token INTEGER NOT NULL,
    ghi_chu TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS bao_cao_ngay (
    nv_id INTEGER NOT NULL, ngay TEXT NOT NULL, token INTEGER NOT NULL, PRIMARY KEY (nv_id, ngay)
);
CREATE TABLE IF NOT EXISTS tran_tuan (
    nv_id INTEGER NOT NULL, tuan TEXT NOT NULL, tran INTEGER NOT NULL, PRIMARY KEY (nv_id, tuan)
);
CREATE TABLE IF NOT EXISTS cai_dat (khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL);
"""
TRAN_TOI_DA = 10 ** 13


class LoiKho(ValueError):
    """Dữ liệu không hợp lệ; chuỗi lỗi hiện cho người dùng."""


class KhongThay(LookupError):
    pass


def _bam(ma: str) -> str:
    return hashlib.sha256(ma.encode("utf-8")).hexdigest()


def _so_nguyen(v, ten: str, thap: int, cao: int) -> int:
    if isinstance(v, bool):
        raise LoiKho(f"{ten} phải là số.")
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise LoiKho(f"{ten} phải là số.") from None
    if n != v and not (isinstance(v, str) and v.strip().lstrip("-").isdigit()):
        raise LoiKho(f"{ten} phải là số nguyên.")
    if not thap <= n <= cao:
        raise LoiKho(f"{ten} nằm ngoài khoảng cho phép.")
    return n


class KhoChu:
    def __init__(self, duong: Path):
        Path(duong).parent.mkdir(parents=True, exist_ok=True)
        self._khoa = threading.RLock()
        self._db = sqlite3.connect(str(duong), check_same_thread=False, timeout=10)
        self._db.row_factory = sqlite3.Row
        with self._khoa:
            self._db.executescript(_BANG)
            self._db.commit()

    # ---------- nhân viên, mã nối ----------
    def _nv(self, nv_id: int) -> sqlite3.Row:
        r = self._db.execute("SELECT * FROM nhan_vien WHERE id = ?", (int(nv_id),)).fetchone()
        if r is None:
            raise KhongThay("Không thấy nhân viên này.")
        return r

    def them_nhan_vien(self, ten: str, tran_tuan: int = so_hoc.TRAN_MAC_DINH) -> int:
        ten = str(ten or "").strip()
        if not ten or len(ten) > 80:
            raise LoiKho("Tên nhân viên phải có từ 1 đến 80 ký tự.")
        tran = _so_nguyen(tran_tuan, "Trần tuần", 0, TRAN_TOI_DA)
        with self._khoa:
            cur = self._db.execute("INSERT INTO nhan_vien (ten, tran_tuan, tao_luc) VALUES (?, ?, ?)",
                                   (ten, tran, time.time()))
            self._db.commit()
            return int(cur.lastrowid)

    def tao_ma(self, nv_id: int) -> str:
        ma = secrets.token_urlsafe(32)
        with self._khoa:
            self._nv(nv_id)
            self._db.execute("UPDATE nhan_vien SET ma_bam = ?, thu_hoi = 0, may_id = NULL, may_la = NULL, "
                             "may_la_luc = NULL WHERE id = ?", (_bam(ma), int(nv_id)))
            self._db.commit()
        return ma

    def thu_hoi(self, nv_id: int) -> None:
        with self._khoa:
            self._nv(nv_id)
            self._db.execute("UPDATE nhan_vien SET thu_hoi = 1 WHERE id = ?", (int(nv_id),))
            self._db.commit()

    def tim_theo_ma(self, ma: str):
        if not ma:
            return None
        bam = _bam(str(ma))
        with self._khoa:
            rows = self._db.execute("SELECT id, ten, ma_bam, thu_hoi FROM nhan_vien WHERE ma_bam IS NOT NULL").fetchall()
        for r in rows:
            if hmac.compare_digest(r["ma_bam"], bam):
                return {"id": int(r["id"]), "ten": r["ten"], "thu_hoi": bool(r["thu_hoi"])}
        return None

    def kiem_may(self, nv_id: int, may_id: str) -> str:
        """"ok" (gắn lần đầu hoặc đúng máy), "may_la_moi" (lần đầu thấy máy lạ này), "may_la"."""
        with self._khoa:
            nv = self._nv(nv_id)
            if nv["may_id"] is None:
                self._db.execute("UPDATE nhan_vien SET may_id = ? WHERE id = ?", (may_id, int(nv_id)))
                self._db.commit()
                return "ok"
            if nv["may_id"] == may_id:
                return "ok"
            if nv["may_la"] == may_id:
                return "may_la"
            self._db.execute("UPDATE nhan_vien SET may_la = ?, may_la_luc = ? WHERE id = ?",
                             (may_id, time.time(), int(nv_id)))
            self._db.commit()
            return "may_la_moi"

    def xac_nhan_may(self, nv_id: int) -> None:
        with self._khoa:
            nv = self._nv(nv_id)
            if not nv["may_la"]:
                raise LoiKho("Không có máy lạ nào chờ xác nhận.")
            self._db.execute("UPDATE nhan_vien SET may_id = may_la, may_la = NULL, may_la_luc = NULL WHERE id = ?",
                             (int(nv_id),))
            self._db.commit()

    # ---------- trần, cộng thêm, báo cáo ----------
    def doi_tran(self, nv_id: int, tran: int, luc: float) -> None:
        tran = _so_nguyen(tran, "Trần tuần", 0, TRAN_TOI_DA)
        with self._khoa:
            self._nv(nv_id)
            self._db.execute("UPDATE nhan_vien SET tran_tuan = ? WHERE id = ?", (tran, int(nv_id)))
            self._db.execute("INSERT INTO tran_tuan (nv_id, tuan, tran) VALUES (?, ?, ?) "
                             "ON CONFLICT(nv_id, tuan) DO UPDATE SET tran = excluded.tran",
                             (int(nv_id), so_hoc.tuan_cua(luc), tran))
            self._db.commit()

    def cong_them(self, nv_id: int, so_token: int, ghi_chu: str, luc: float) -> None:
        so = _so_nguyen(so_token, "Số token", -TRAN_TOI_DA, TRAN_TOI_DA)
        ghi_chu = str(ghi_chu or "").strip()[:200]
        if so == 0:
            raise LoiKho("Số token phải khác 0.")
        if so < 0 and not ghi_chu:
            raise LoiKho("Dòng trừ phải ghi lý do.")
        with self._khoa:
            self._nv(nv_id)
            self._db.execute("INSERT INTO cong_them (nv_id, luc, so_token, ghi_chu) VALUES (?, ?, ?, ?)",
                             (int(nv_id), float(luc), so, ghi_chu))
            self._db.commit()

    def ghi_bao_cao(self, nv_id: int, ngay_token: dict, luc: float, dia_chi: str, bi_chan: bool) -> bool:
        """Ghi số báo về. Trả True khi đây là lần đầu tuần này FRIDAY nhân viên báo đã bị ngắt."""
        tuan = so_hoc.tuan_cua(luc)
        with self._khoa:
            nv = self._nv(nv_id)
            for ngay, token in ngay_token.items():
                self._db.execute("INSERT INTO bao_cao_ngay (nv_id, ngay, token) VALUES (?, ?, ?) "
                                 "ON CONFLICT(nv_id, ngay) DO UPDATE SET token = excluded.token",
                                 (int(nv_id), ngay, int(token)))
                self._db.execute("INSERT OR IGNORE INTO tran_tuan (nv_id, tuan, tran) VALUES (?, ?, ?)",
                                 (int(nv_id), so_hoc.tuan_cua_ngay(ngay), int(nv["tran_tuan"])))
            moi_ngat = bool(bi_chan) and nv["bao_ngat_tuan"] != tuan
            self._db.execute("UPDATE nhan_vien SET bao_luc = ?, dia_chi = ?, bi_chan = ?, "
                             "bao_ngat_tuan = CASE WHEN ? THEN ? ELSE bao_ngat_tuan END WHERE id = ?",
                             (float(luc), str(dia_chi or "")[:200], int(bool(bi_chan)), int(moi_ngat), tuan,
                              int(nv_id)))
            self._db.commit()
        return moi_ngat

    # ---------- số dư ----------
    def _dung_theo_tuan(self, nv_id: int) -> dict:
        tong: dict = {}
        for r in self._db.execute("SELECT ngay, token FROM bao_cao_ngay WHERE nv_id = ?", (int(nv_id),)):
            t = so_hoc.tuan_cua_ngay(r["ngay"])
            tong[t] = tong.get(t, 0) + int(r["token"])
        return tong

    def _tinh(self, nv: sqlite3.Row, luc: float) -> dict:
        nv_id = int(nv["id"])
        tuan = so_hoc.tuan_cua(luc)
        dung = self._dung_theo_tuan(nv_id)
        tran_ghi = {r["tuan"]: int(r["tran"]) for r in
                    self._db.execute("SELECT tuan, tran FROM tran_tuan WHERE nv_id = ?", (nv_id,))}
        tran_nay = tran_ghi.get(tuan, int(nv["tran_tuan"]))
        tuan_cu = [(t, tran_ghi.get(t, int(nv["tran_tuan"])), d) for t, d in dung.items() if t < tuan]
        cong = [(float(r["luc"]), int(r["so_token"])) for r in
                self._db.execute("SELECT luc, so_token FROM cong_them WHERE nv_id = ?", (nv_id,))]
        so_du = so_hoc.so_du_dau_tuan(tuan, tuan_cu, cong)
        return {"tuan": tuan, "tran_tuan": tran_nay, "so_du_mua": so_du, "dung_tuan": dung.get(tuan, 0)}

    def han_muc_cho(self, nv_id: int, luc: float) -> dict:
        with self._khoa:
            nv = self._nv(nv_id)
            t = self._tinh(nv, luc)
            lien_he = self.cai_dat()["lien_he"]
        return {"ten": nv["ten"], "tuan": t["tuan"], "tran_tuan": t["tran_tuan"], "so_du_mua": t["so_du_mua"],
                "lien_he": lien_he}

    def danh_sach(self, luc: float) -> list:
        ra = []
        with self._khoa:
            for nv in self._db.execute("SELECT * FROM nhan_vien ORDER BY id").fetchall():
                t = self._tinh(nv, luc)
                con = so_hoc.con_lai(t["tran_tuan"], t["dung_tuan"], t["so_du_mua"])
                het = so_hoc.het(t["tran_tuan"], t["dung_tuan"], t["so_du_mua"])
                if nv["thu_hoi"]:
                    tt = "thu_hoi"
                elif nv["may_la"]:
                    tt = "may_la"
                elif not nv["ma_bam"] or nv["bao_luc"] is None:
                    tt = "chua_noi"
                elif luc - float(nv["bao_luc"]) > so_hoc.MAT_LIEN_LAC_GIAY:
                    tt = "mat_lien_lac"
                elif het:
                    # Theo số của chủ (báo cáo gần nhất + trần + sổ cộng thêm). Không dựa vào cờ "bị chặn" trong báo
                    # cáo: cộng thêm hay nâng trần sau báo cáo thì nhân viên mở lại ở lần đồng bộ sau (tối đa 5 phút).
                    tt = "da_ngat"
                else:
                    tt = "dang_chay"
                ra.append({"id": int(nv["id"]), "ten": nv["ten"], "dia_chi": nv["dia_chi"],
                           "dung_tuan": t["dung_tuan"], "tran_tuan": t["tran_tuan"], "so_du_mua": t["so_du_mua"],
                           "so_du_con": max(0, t["so_du_mua"] - max(0, t["dung_tuan"] - t["tran_tuan"])),
                           "con_lai": con, "bao_luc": nv["bao_luc"], "trang_thai": tt,
                           "co_ma": bool(nv["ma_bam"])})
        return ra

    def chi_tiet(self, nv_id: int, luc: float) -> dict:
        hom_nay = datetime.strptime(so_hoc.ngay_cua(luc), "%Y-%m-%d").date()
        cac = [(hom_nay - timedelta(days=i)).isoformat() for i in range(28)]
        with self._khoa:
            self._nv(nv_id)
            co = {r["ngay"]: int(r["token"]) for r in self._db.execute(
                "SELECT ngay, token FROM bao_cao_ngay WHERE nv_id = ? AND ngay >= ?", (int(nv_id), cac[-1]))}
            cong = [{"luc": float(r["luc"]), "so_token": int(r["so_token"]), "ghi_chu": r["ghi_chu"]} for r in
                    self._db.execute("SELECT luc, so_token, ghi_chu FROM cong_them WHERE nv_id = ? "
                                     "ORDER BY luc DESC, id DESC", (int(nv_id),))]
        return {"ngay": {n: co.get(n, 0) for n in cac}, "cong_them": cong}

    # ---------- cài đặt ----------
    def cai_dat(self) -> dict:
        with self._khoa:
            r = self._db.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'lien_he'").fetchone()
        return {"lien_he": r["gia_tri"] if r else so_hoc.LIEN_HE_MAC_DINH}

    def luu_cai_dat(self, lien_he: str) -> None:
        lien_he = str(lien_he or "").strip()
        if len(lien_he) > 200:
            raise LoiKho("Dòng liên hệ dài quá 200 ký tự.")
        with self._khoa:
            if lien_he:
                self._db.execute("INSERT INTO cai_dat (khoa, gia_tri) VALUES ('lien_he', ?) "
                                 "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri", (lien_he,))
            else:
                self._db.execute("DELETE FROM cai_dat WHERE khoa = 'lien_he'")
            self._db.commit()

    def dong(self) -> None:
        with self._khoa:
            try:
                self._db.close()
            except sqlite3.Error:
                pass
