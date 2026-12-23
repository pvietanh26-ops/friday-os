"""Kho số trên máy nhân viên: token dùng theo ngày (giờ Việt Nam), hạn mức nhận lần cuối, đã báo mức nào, đồng bộ.

Một tệp SQLite, một kết nối dùng chung các luồng, mọi lệnh đi qua một khóa.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from . import so_hoc

_BANG = """
CREATE TABLE IF NOT EXISTS dung_ngay (ngay TEXT PRIMARY KEY, token INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS gia_tri (khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS da_bao (tuan TEXT NOT NULL, muc TEXT NOT NULL, PRIMARY KEY (tuan, muc));
"""
_KHOA_HAN_MUC = ("tran_tuan", "so_du_mua", "tuan", "lien_he", "ten")


class KhoNV:
    def __init__(self, duong: Path):
        Path(duong).parent.mkdir(parents=True, exist_ok=True)
        self._khoa = threading.Lock()
        self._db = sqlite3.connect(str(duong), check_same_thread=False, timeout=10)
        with self._khoa:
            self._db.executescript(_BANG)
            self._db.commit()

    def _doc(self, khoa: str):
        r = self._db.execute("SELECT gia_tri FROM gia_tri WHERE khoa = ?", (khoa,)).fetchone()
        return json.loads(r[0]) if r else None

    def _ghi(self, khoa: str, gia_tri) -> None:
        self._db.execute("INSERT INTO gia_tri (khoa, gia_tri) VALUES (?, ?) "
                         "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
                         (khoa, json.dumps(gia_tri, ensure_ascii=False)))

    def cong(self, token: int, luc: float) -> None:
        token = int(token)
        if token <= 0:
            return
        with self._khoa:
            self._db.execute("INSERT INTO dung_ngay (ngay, token) VALUES (?, ?) "
                             "ON CONFLICT(ngay) DO UPDATE SET token = token + excluded.token",
                             (so_hoc.ngay_cua(luc), token))
            self._db.commit()

    def dung_tuan(self, tuan: str) -> int:
        ngay = so_hoc.cac_ngay_cua_tuan(tuan)
        with self._khoa:
            r = self._db.execute("SELECT COALESCE(SUM(token), 0) FROM dung_ngay WHERE ngay >= ? AND ngay <= ?",
                                 (ngay[0], ngay[-1])).fetchone()
        return int(r[0])

    def dung_theo_ngay(self, so_ngay: int, luc: float) -> dict:
        hom_nay = datetime.strptime(so_hoc.ngay_cua(luc), "%Y-%m-%d").date()
        cac = [(hom_nay - timedelta(days=i)).isoformat() for i in range(int(so_ngay))]
        with self._khoa:
            rows = self._db.execute("SELECT ngay, token FROM dung_ngay WHERE ngay >= ? AND ngay <= ?",
                                    (cac[-1], cac[0])).fetchall()
        co = {n: int(t) for n, t in rows}
        return {n: co.get(n, 0) for n in cac}

    def luu_han_muc(self, d: dict) -> None:
        gia_tri = {k: d.get(k) for k in _KHOA_HAN_MUC}
        gia_tri["nhan_luc"] = time.time()
        with self._khoa:
            self._ghi("han_muc", gia_tri)
            self._db.commit()

    def han_muc(self):
        with self._khoa:
            return self._doc("han_muc")

    def da_bao(self, tuan: str, muc: str) -> bool:
        with self._khoa:
            r = self._db.execute("SELECT 1 FROM da_bao WHERE tuan = ? AND muc = ?", (tuan, str(muc))).fetchone()
        return r is not None

    def danh_dau_bao(self, tuan: str, muc: str) -> None:
        with self._khoa:
            self._db.execute("INSERT OR IGNORE INTO da_bao (tuan, muc) VALUES (?, ?)", (tuan, str(muc)))
            self._db.commit()

    def ghi_dong_bo(self, ok: bool, loi: str, luc: float) -> None:
        with self._khoa:
            cu = self._doc("dong_bo") or {"luc_ok": None, "loi": "", "luc_thu": None}
            moi = {"luc_ok": float(luc) if ok else cu.get("luc_ok"), "loi": "" if ok else str(loi),
                   "luc_thu": float(luc)}
            self._ghi("dong_bo", moi)
            self._db.commit()

    def trang_thai_dong_bo(self) -> dict:
        with self._khoa:
            return self._doc("dong_bo") or {"luc_ok": None, "loi": "", "luc_thu": None}

    def dong(self) -> None:
        with self._khoa:
            try:
                self._db.close()
            except sqlite3.Error:
                pass
