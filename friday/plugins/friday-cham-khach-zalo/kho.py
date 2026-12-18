"""Kho dữ liệu của mục Friday Zalo Auto (SQLite trong thư mục dữ liệu riêng của plugin).

Bảng:
  cai_dat     cài đặt chung (giờ chạy, nhịp, công tắc dừng tất cả)
  tai_khoan   tài khoản Zalo được dùng để gửi: trần mỗi ngày, đang nghỉ tới lúc nào và vì sao
  chien_dich  mỗi chiến dịch: tên, tài khoản gửi, kết bạn, trạng thái (nhap, chay, tam_dung, xong, huy)
  buoc        các bước tin của chiến dịch: sau bao nhiêu ngày, giờ gửi, nội dung, ảnh
  khach       khách trong chiến dịch và tiến độ của từng người
  so_zalo     số điện thoại đã tra ra tài khoản Zalo nào (theo từng tài khoản gửi), để không tra lại
  su_kien     nhật ký: tra số, gửi tin, gửi ảnh, kết bạn, tài khoản phải nghỉ, lỗi
  mau_duyet   mẫu tin anh đã duyệt (các bước, ảnh, kết bạn): trợ lý FRIDAY chỉ được cho chạy chiến dịch theo mẫu này
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

# Trạng thái của khách. Trạng thái "kết thúc" không bao giờ được máy tự gửi tiếp.
TRANG_THAI = {
    "cho_tra": "Chờ tra Zalo",
    "cho_gui": "Chờ gửi tin đầu",
    "dang_cham": "Đang chăm (còn bước sau)",
    "xong": "Đã gửi đủ các bước",
    "tra_loi": "Khách đã trả lời (dừng chuỗi)",
    "khong_zalo": "Số không có Zalo",
    "chan_la": "Khách chặn tin người lạ",
    "tu_choi": "Khách không nhận tin",
    "cho_anh": "Chờ anh xem",
    "loi": "Lỗi, không gửi tiếp",
    "bo": "Anh đã bỏ",
}
KET_THUC = ("xong", "tra_loi", "khong_zalo", "chan_la", "tu_choi", "cho_anh", "loi", "bo")
TT_CHIEN_DICH = {"nhap": "Nháp, chưa chạy", "chay": "Đang chạy", "tam_dung": "Tạm dừng", "xong": "Đã xong",
                 "huy": "Đã dừng hẳn"}

CAI_DAT_MAC_DINH = {
    "dung_tat_ca": 0,          # 1 = không gửi, không tra gì cả
    "gio_bat_dau": "08:00",
    "gio_ket_thuc": "20:30",
    "nghi_chu_nhat": 1,
    "cach_tin_min": 90,        # giây tối thiểu giữa hai tin của MỘT tài khoản
    "cach_tin_max": 180,
    "lo_tra": 5,               # số điện thoại tra một lần
    "cach_tra_phut": 90,       # phút tối thiểu giữa hai lần tra của một tài khoản
}
TAI_KHOAN_MAC_DINH = {"tran_tra": 10, "tran_gui": 40}


# Lý do khi lệnh gửi quá giờ chờ: tin có thể đã tới khách. Mở lại khách này phải có anh xác nhận đã xem Zalo.
LY_DO_HET_GIO = "Gửi quá giờ chờ, không rõ tin đã tới chưa. Máy không gửi lại."


class LoiKho(Exception):
    """Lỗi người dùng hiểu được (400)."""


class KhongThay(LoiKho):
    """Không có bản ghi (404)."""


LUOC_DO = """
CREATE TABLE IF NOT EXISTS cai_dat (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tai_khoan (
    conn_id TEXT PRIMARY KEY, ten TEXT NOT NULL DEFAULT '', dung INTEGER NOT NULL DEFAULT 0,
    tran_tra INTEGER NOT NULL DEFAULT 10, tran_gui INTEGER NOT NULL DEFAULT 40,
    nghi_tra_den REAL NOT NULL DEFAULT 0, nghi_gui_den REAL NOT NULL DEFAULT 0, nghi_kb_den REAL NOT NULL DEFAULT 0,
    ly_do TEXT NOT NULL DEFAULT '',
    gui_tiep REAL NOT NULL DEFAULT 0, tra_cuoi REAL NOT NULL DEFAULT 0, loi_lien_tiep INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS chien_dich (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ten TEXT NOT NULL, trang_thai TEXT NOT NULL DEFAULT 'nhap',
    tai_khoan TEXT NOT NULL DEFAULT '[]', ket_ban INTEGER NOT NULL DEFAULT 0, loi_moi TEXT NOT NULL DEFAULT '',
    kiem_cu INTEGER NOT NULL DEFAULT 1, ghi_chu TEXT NOT NULL DEFAULT '',
    tao_luc REAL NOT NULL, duyet_luc REAL NOT NULL DEFAULT 0, sua_luc REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS buoc (
    id INTEGER PRIMARY KEY AUTOINCREMENT, cd_id INTEGER NOT NULL, thu_tu INTEGER NOT NULL,
    sau_ngay INTEGER NOT NULL DEFAULT 0, gio TEXT NOT NULL DEFAULT '', noi_dung TEXT NOT NULL,
    anh TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS buoc_cd ON buoc(cd_id, thu_tu);
CREATE TABLE IF NOT EXISTS khach (
    id INTEGER PRIMARY KEY AUTOINCREMENT, cd_id INTEGER NOT NULL, thu_tu INTEGER NOT NULL DEFAULT 0,
    sdt TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '', xung_ho TEXT NOT NULL DEFAULT 'anh chị',
    ten_goi TEXT NOT NULL DEFAULT '', noi_dung_rieng TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '',
    nguon TEXT NOT NULL DEFAULT 'tep', uid TEXT NOT NULL DEFAULT '', conn_id TEXT NOT NULL DEFAULT '',
    zalo_ten TEXT NOT NULL DEFAULT '', trang_thai TEXT NOT NULL, ly_do TEXT NOT NULL DEFAULT '',
    da_gui INTEGER NOT NULL DEFAULT 0, gui_dau REAL NOT NULL DEFAULT 0, gui_cuoi REAL NOT NULL DEFAULT 0,
    ket_ban TEXT NOT NULL DEFAULT '', bo_kiem_cu INTEGER NOT NULL DEFAULT 0, cap_nhat REAL NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS khach_cd ON khach(cd_id, trang_thai, thu_tu);
CREATE INDEX IF NOT EXISTS khach_sdt ON khach(sdt);
CREATE INDEX IF NOT EXISTS khach_uid ON khach(conn_id, uid);
CREATE TABLE IF NOT EXISTS so_zalo (
    conn_id TEXT NOT NULL, sdt TEXT NOT NULL, uid TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '',
    luc REAL NOT NULL, PRIMARY KEY (conn_id, sdt));
CREATE TABLE IF NOT EXISTS su_kien (
    id INTEGER PRIMARY KEY AUTOINCREMENT, luc REAL NOT NULL, conn_id TEXT NOT NULL DEFAULT '',
    loai TEXT NOT NULL, cd_id INTEGER NOT NULL DEFAULT 0, khach_id INTEGER NOT NULL DEFAULT 0,
    buoc INTEGER NOT NULL DEFAULT 0, ok INTEGER NOT NULL DEFAULT 1, so INTEGER NOT NULL DEFAULT 0,
    chi_tiet TEXT NOT NULL DEFAULT '', message_id TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS su_kien_luc ON su_kien(luc);
CREATE INDEX IF NOT EXISTS su_kien_khach ON su_kien(khach_id);
CREATE INDEX IF NOT EXISTS su_kien_cd ON su_kien(cd_id, loai, luc);
CREATE TABLE IF NOT EXISTS mau_duyet (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ten TEXT NOT NULL UNIQUE, tai_khoan TEXT NOT NULL DEFAULT '[]',
    ket_ban INTEGER NOT NULL DEFAULT 0, loi_moi TEXT NOT NULL DEFAULT '', kiem_cu INTEGER NOT NULL DEFAULT 1,
    buoc TEXT NOT NULL DEFAULT '[]', nguon TEXT NOT NULL DEFAULT '', tao_luc REAL NOT NULL);
"""


def _buoc_chuan(b: dict) -> dict:
    return {"sau_ngay": int(b.get("sau_ngay") or 0), "gio": str(b.get("gio") or ""),
            "noi_dung": str(b.get("noi_dung") or "").strip(), "anh": [str(a) for a in (b.get("anh") or [])]}


def _dau_van(buoc: List[dict], ket_ban, loi_moi) -> str:
    """Dấu vân của nội dung đi ra ngoài: hai chiến dịch, mẫu cùng dấu vân thì khách nhận đúng những tin giống nhau."""
    return json.dumps([[_buoc_chuan(b) for b in buoc], int(bool(ket_ban)), str(loi_moi or "").strip() if ket_ban else ""],
                      ensure_ascii=False, sort_keys=True)


def _dict(r) -> dict:
    return dict(r) if r is not None else {}


class Kho:
    def __init__(self, duong: Path):
        self.duong = Path(duong)
        self.duong.parent.mkdir(parents=True, exist_ok=True)
        self._khoa = threading.RLock()
        self.db = sqlite3.connect(str(self.duong), check_same_thread=False, timeout=30)
        self.db.row_factory = sqlite3.Row
        with self._khoa:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA busy_timeout=30000")
            self.db.executescript(LUOC_DO)
            self.db.commit()

    def dong(self) -> None:
        try:
            self.db.close()
        except Exception:  # noqa: BLE001
            pass

    # ---------------- tiện ích ----------------
    def _chay(self, sql: str, tham: Iterable = ()) -> sqlite3.Cursor:
        with self._khoa:
            cur = self.db.execute(sql, tuple(tham))
            self.db.commit()
            return cur

    def _mot(self, sql: str, tham: Iterable = ()) -> dict:
        with self._khoa:
            return _dict(self.db.execute(sql, tuple(tham)).fetchone())

    def _nhieu(self, sql: str, tham: Iterable = ()) -> List[dict]:
        with self._khoa:
            return [dict(r) for r in self.db.execute(sql, tuple(tham)).fetchall()]

    # ---------------- cài đặt ----------------
    def cai_dat(self) -> dict:
        d = dict(CAI_DAT_MAC_DINH)
        for r in self._nhieu("SELECT k, v FROM cai_dat"):
            try:
                d[r["k"]] = json.loads(r["v"])
            except ValueError:
                d[r["k"]] = r["v"]
        return d

    def luu_cai_dat(self, moi: dict) -> dict:
        with self._khoa:
            for k, v in moi.items():
                self.db.execute("INSERT INTO cai_dat(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                                (k, json.dumps(v, ensure_ascii=False)))
            self.db.commit()
        return self.cai_dat()

    # ---------------- tài khoản ----------------
    def tai_khoan(self, conn_id: str) -> dict:
        return self._mot("SELECT * FROM tai_khoan WHERE conn_id=?", (conn_id,))

    def ds_tai_khoan(self) -> List[dict]:
        return self._nhieu("SELECT * FROM tai_khoan ORDER BY ten")

    def dam_bao_tai_khoan(self, conn_id: str, ten: str) -> dict:
        with self._khoa:
            self.db.execute("INSERT INTO tai_khoan(conn_id, ten, tran_tra, tran_gui) VALUES(?, ?, ?, ?) "
                            "ON CONFLICT(conn_id) DO UPDATE SET ten=excluded.ten",
                            (conn_id, ten, TAI_KHOAN_MAC_DINH["tran_tra"], TAI_KHOAN_MAC_DINH["tran_gui"]))
            self.db.commit()
        return self.tai_khoan(conn_id)

    def sua_tai_khoan(self, conn_id: str, **moi) -> dict:
        cho = {"dung", "tran_tra", "tran_gui", "nghi_tra_den", "nghi_gui_den", "nghi_kb_den", "ly_do", "gui_tiep",
               "tra_cuoi", "loi_lien_tiep"}
        moi = {k: v for k, v in moi.items() if k in cho}
        if moi:
            self._chay("UPDATE tai_khoan SET " + ", ".join(f"{k}=?" for k in moi) + " WHERE conn_id=?",
                       list(moi.values()) + [conn_id])
        return self.tai_khoan(conn_id)

    # ---------------- chiến dịch ----------------
    def tao_chien_dich(self, ten: str, tai_khoan: List[str], ket_ban: bool, loi_moi: str, kiem_cu: bool,
                       buoc: List[dict], ghi_chu: str = "") -> int:
        bay_gio = time.time()
        with self._khoa:
            cur = self.db.execute(
                "INSERT INTO chien_dich(ten, tai_khoan, ket_ban, loi_moi, kiem_cu, ghi_chu, tao_luc, sua_luc) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                (ten, json.dumps(list(tai_khoan)), int(bool(ket_ban)), loi_moi, int(bool(kiem_cu)), ghi_chu,
                 bay_gio, bay_gio))
            cd_id = int(cur.lastrowid)
            self._ghi_buoc(cd_id, buoc)
            self.db.commit()
        return cd_id

    def _ghi_buoc(self, cd_id: int, buoc: List[dict]) -> None:
        self.db.execute("DELETE FROM buoc WHERE cd_id=?", (cd_id,))
        for i, b in enumerate(buoc):
            self.db.execute("INSERT INTO buoc(cd_id, thu_tu, sau_ngay, gio, noi_dung, anh) VALUES(?, ?, ?, ?, ?, ?)",
                            (cd_id, i, int(b.get("sau_ngay") or 0), str(b.get("gio") or ""), str(b["noi_dung"]),
                             json.dumps(list(b.get("anh") or []), ensure_ascii=False)))

    def sua_chien_dich(self, cd_id: int, **moi) -> dict:
        cd = self.chien_dich(cd_id)
        with self._khoa:
            if "buoc" in moi:
                self._ghi_buoc(cd_id, moi.pop("buoc"))
            cho = {"ten", "trang_thai", "tai_khoan", "ket_ban", "loi_moi", "kiem_cu", "ghi_chu", "duyet_luc"}
            moi = {k: (json.dumps(v) if k == "tai_khoan" else v) for k, v in moi.items() if k in cho}
            moi["sua_luc"] = time.time()
            self.db.execute("UPDATE chien_dich SET " + ", ".join(f"{k}=?" for k in moi) + " WHERE id=?",
                            list(moi.values()) + [cd["id"]])
            self.db.commit()
        return self.chien_dich(cd_id)

    def chien_dich(self, cd_id: int) -> dict:
        cd = self._mot("SELECT * FROM chien_dich WHERE id=?", (int(cd_id),))
        if not cd:
            raise KhongThay("Không có chiến dịch này.")
        cd["tai_khoan"] = json.loads(cd["tai_khoan"] or "[]")
        cd["buoc"] = self.ds_buoc(cd["id"])
        return cd

    def ds_chien_dich(self, trang_thai: Optional[Iterable[str]] = None) -> List[dict]:
        if trang_thai:
            tt = list(trang_thai)
            rows = self._nhieu("SELECT id FROM chien_dich WHERE trang_thai IN (%s) ORDER BY id DESC"
                               % ",".join("?" * len(tt)), tt)
        else:
            rows = self._nhieu("SELECT id FROM chien_dich ORDER BY id DESC")
        return [self.chien_dich(r["id"]) for r in rows]

    def ds_buoc(self, cd_id: int) -> List[dict]:
        ra = self._nhieu("SELECT * FROM buoc WHERE cd_id=? ORDER BY thu_tu", (cd_id,))
        for b in ra:
            b["anh"] = json.loads(b["anh"] or "[]")
        return ra

    # ---------------- khách ----------------
    def them_khach(self, cd_id: int, ds: List[dict], nguon: str) -> int:
        """Thêm khách vào chiến dịch, bỏ người đã có trong chính chiến dịch đó (cùng số, hoặc cùng tài khoản và uid)."""
        bay_gio = time.time()
        n = 0
        with self._khoa:
            thu_tu = int(self.db.execute("SELECT COALESCE(MAX(thu_tu), 0) FROM khach WHERE cd_id=?",
                                         (cd_id,)).fetchone()[0])
            for k in ds:
                sdt, uid, conn = str(k.get("sdt") or ""), str(k.get("uid") or ""), str(k.get("conn_id") or "")
                if sdt and self.db.execute("SELECT 1 FROM khach WHERE cd_id=? AND sdt=?", (cd_id, sdt)).fetchone():
                    continue
                if uid and self.db.execute("SELECT 1 FROM khach WHERE cd_id=? AND conn_id=? AND uid=?",
                                           (cd_id, conn, uid)).fetchone():
                    continue
                thu_tu += 1
                tt = k.get("trang_thai") or ("cho_gui" if uid else "cho_tra")
                self.db.execute(
                    "INSERT INTO khach(cd_id, thu_tu, sdt, ten, xung_ho, ten_goi, noi_dung_rieng, ghi_chu, nguon, uid,"
                    " conn_id, zalo_ten, trang_thai, ly_do, da_gui, gui_dau, gui_cuoi, ket_ban, bo_kiem_cu, cap_nhat)"
                    " VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cd_id, thu_tu, sdt, str(k.get("ten") or ""), str(k.get("xung_ho") or "anh chị"),
                     str(k.get("ten_goi") or ""), str(k.get("noi_dung_rieng") or ""), str(k.get("ghi_chu") or ""),
                     nguon, uid, conn, str(k.get("zalo_ten") or ""), tt, str(k.get("ly_do") or ""),
                     int(k.get("da_gui") or 0), float(k.get("gui_dau") or 0), float(k.get("gui_cuoi") or 0),
                     str(k.get("ket_ban") or ""), int(k.get("bo_kiem_cu") or 0), bay_gio))
                n += 1
            self.db.commit()
        return n

    def khach(self, khach_id: int) -> dict:
        k = self._mot("SELECT * FROM khach WHERE id=?", (int(khach_id),))
        if not k:
            raise KhongThay("Không có khách này.")
        return k

    def sua_khach(self, khach_id: int, **moi) -> dict:
        cho = {"uid", "conn_id", "zalo_ten", "trang_thai", "ly_do", "da_gui", "gui_dau", "gui_cuoi", "ket_ban",
               "bo_kiem_cu", "xung_ho", "ten_goi"}
        moi = {k: v for k, v in moi.items() if k in cho}
        moi["cap_nhat"] = time.time()
        self._chay("UPDATE khach SET " + ", ".join(f"{k}=?" for k in moi) + " WHERE id=?",
                   list(moi.values()) + [int(khach_id)])
        return self.khach(khach_id)

    def ds_khach(self, cd_id: int, trang_thai: str = "", q: str = "", gioi_han: int = 500, sau: int = 0) -> List[dict]:
        sql, tham = "SELECT * FROM khach WHERE cd_id=? AND id>?", [int(cd_id), int(sau)]
        if trang_thai:
            sql += " AND trang_thai=?"
            tham.append(trang_thai)
        if q:
            sql += " AND (sdt LIKE ? OR ten LIKE ? OR zalo_ten LIKE ?)"
            tham += [f"%{q}%"] * 3
        sql += " ORDER BY thu_tu LIMIT ?"
        tham.append(int(gioi_han))
        return self._nhieu(sql, tham)

    def dem_khach(self, cd_id: int) -> Dict[str, int]:
        return {r["trang_thai"]: r["n"] for r in
                self._nhieu("SELECT trang_thai, COUNT(*) n FROM khach WHERE cd_id=? GROUP BY trang_thai", (cd_id,))}

    def cho_tra(self, cd_id: int, gioi_han: int) -> List[dict]:
        return self._nhieu("SELECT * FROM khach WHERE cd_id=? AND trang_thai='cho_tra' ORDER BY thu_tu LIMIT ?",
                           (cd_id, int(gioi_han)))

    def ung_vien_gui(self, cd_id: int, conn_id: str) -> List[dict]:
        """Khách của tài khoản này đang chờ bước kế (chưa xét giờ hẹn): khách đang chăm trước, khách mới sau."""
        return self._nhieu(
            "SELECT * FROM khach WHERE cd_id=? AND conn_id=? AND trang_thai IN ('dang_cham', 'cho_gui') "
            "ORDER BY CASE trang_thai WHEN 'dang_cham' THEN 0 ELSE 1 END, gui_cuoi, cap_nhat, thu_tu LIMIT 200",
            (cd_id, conn_id))

    def so_lan_loi_gui(self, khach_id: int, buoc: int) -> int:
        """Số lần gửi bước này cho khách này hỏng vì lỗi lạ (không rõ nguyên nhân)."""
        r = self._mot("SELECT COUNT(*) n FROM su_kien WHERE khach_id=? AND buoc=? AND loai='gui' AND ok=0 "
                      "AND chi_tiet LIKE '[khac]%'", (int(khach_id), int(buoc)))
        return int(r.get("n") or 0)

    def loi_khac_lien_tiep(self, conn_id: str, toi_da: int = 50) -> int:
        """Số lần gửi gần nhất liền nhau của tài khoản này hỏng vì lỗi lạ (gặp một lần gửi được hay lỗi khác thì dừng đếm)."""
        n = 0
        for r in self._nhieu("SELECT ok, chi_tiet FROM su_kien WHERE conn_id=? AND loai='gui' ORDER BY id DESC LIMIT ?",
                             (conn_id, int(toi_da))):
            if int(r["ok"]) or not str(r["chi_tiet"] or "").startswith("[khac]"):
                break
            n += 1
        return n

    def da_lien_he(self, cac_so: List[str]) -> Dict[str, str]:
        """Số nào đã có ở chiến dịch khác chưa huỷ: đã nhắn, đã kết luận, hoặc đang chờ nhắn (kể cả chiến dịch nháp).
        Máy gửi không kiểm trùng giữa các chiến dịch, nên chặn ngay lúc nhập để khách không bị nhắn hai lần
        (anh hoặc trợ lý nhập lại cùng tệp). {sdt: tên chiến dịch}."""
        ra: Dict[str, str] = {}
        cac_so = [s for s in cac_so if s]
        for i in range(0, len(cac_so), 500):
            phan = cac_so[i:i + 500]
            for r in self._nhieu(
                    "SELECT k.sdt, c.ten FROM khach k JOIN chien_dich c ON c.id=k.cd_id WHERE k.sdt IN (%s) "
                    "AND c.trang_thai != 'huy' AND (k.da_gui > 0 OR k.trang_thai != 'bo')"
                    % ",".join("?" * len(phan)), phan):
                ra.setdefault(r["sdt"], r["ten"])
        return ra

    # ---------------- số đã tra ----------------
    def so_da_tra(self, conn_id: str, cac_so: List[str]) -> Dict[str, dict]:
        if not cac_so:
            return {}
        return {r["sdt"]: r for r in self._nhieu(
            "SELECT * FROM so_zalo WHERE conn_id=? AND sdt IN (%s)" % ",".join("?" * len(cac_so)),
            [conn_id] + list(cac_so))}

    def ghi_so(self, conn_id: str, sdt: str, uid: str, ten: str) -> None:
        self._chay("INSERT INTO so_zalo(conn_id, sdt, uid, ten, luc) VALUES(?, ?, ?, ?, ?) "
                   "ON CONFLICT(conn_id, sdt) DO UPDATE SET uid=excluded.uid, ten=excluded.ten, luc=excluded.luc",
                   (conn_id, sdt, uid, ten, time.time()))

    # ---------------- nhật ký ----------------
    def ghi(self, loai: str, conn_id: str = "", cd_id: int = 0, khach_id: int = 0, buoc: int = 0, ok: bool = True,
            so: int = 0, chi_tiet: str = "", message_id: str = "", luc: Optional[float] = None) -> None:
        self._chay("INSERT INTO su_kien(luc, conn_id, loai, cd_id, khach_id, buoc, ok, so, chi_tiet, message_id)"
                   " VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (luc or time.time(), conn_id, loai, int(cd_id), int(khach_id), int(buoc), int(bool(ok)), int(so),
                    str(chi_tiet)[:2000], str(message_id)))

    def dem_trong_ngay(self, conn_id: str, loai: str, tu_luc: float) -> int:
        r = self._mot("SELECT COALESCE(SUM(CASE WHEN so > 0 THEN so ELSE 1 END), 0) n FROM su_kien "
                      "WHERE conn_id=? AND loai=? AND luc>=?", (conn_id, loai, tu_luc))
        return int(r.get("n") or 0)

    def su_kien(self, gioi_han: int = 100, khach_id: int = 0, cd_id: int = 0, chi_loi: bool = False) -> List[dict]:
        sql, tham = "SELECT * FROM su_kien WHERE 1=1", []
        if khach_id:
            sql += " AND khach_id=?"
            tham.append(int(khach_id))
        if cd_id:
            sql += " AND cd_id=?"
            tham.append(int(cd_id))
        if chi_loi:
            sql += " AND (ok=0 OR loai='nghi')"
        sql += " ORDER BY id DESC LIMIT ?"
        tham.append(int(gioi_han))
        return self._nhieu(sql, tham)

    def tom_tat_khach(self, cd_id: int) -> Dict[str, dict]:
        """{trạng thái: {"n": số khách, "tin": tổng số bước đã gửi}} để tính tiến độ."""
        return {r["trang_thai"]: {"n": int(r["n"]), "tin": int(r["tin"] or 0)} for r in self._nhieu(
            "SELECT trang_thai, COUNT(*) n, SUM(da_gui) tin FROM khach WHERE cd_id=? GROUP BY trang_thai", (int(cd_id),))}

    def gui_cua_chien_dich(self, cd_id: int, tu_luc: float) -> int:
        r = self._mot("SELECT COUNT(*) n FROM su_kien WHERE cd_id=? AND loai='gui' AND ok=1 AND luc>=?",
                      (int(cd_id), tu_luc))
        return int(r.get("n") or 0)

    # ---------------- mẫu tin anh đã duyệt ----------------
    def _mau(self, r: dict) -> dict:
        r["tai_khoan"] = json.loads(r["tai_khoan"] or "[]")
        r["buoc"] = json.loads(r["buoc"] or "[]")
        return r

    def ds_mau(self) -> List[dict]:
        return [self._mau(r) for r in self._nhieu("SELECT * FROM mau_duyet ORDER BY id")]

    def mau_duyet(self, mau_id: int) -> dict:
        r = self._mot("SELECT * FROM mau_duyet WHERE id=?", (int(mau_id),))
        if not r:
            raise KhongThay("Không có mẫu này.")
        return self._mau(r)

    def tim_mau(self, chu) -> dict:
        """Tìm mẫu theo số thứ tự hoặc tên (không phân biệt hoa thường, chỉ cần một phần tên nếu chỉ khớp một mẫu)."""
        ds = self.ds_mau()
        if not ds:
            raise LoiKho("Chưa có mẫu tin nào được duyệt. Anh duyệt lời tin trước (trên trang hoặc trong chat).")
        g = " ".join(str(chu or "").split()).lower()
        if g.isdigit():
            for m in ds:
                if m["id"] == int(g):
                    return m
        for m in ds:
            if m["ten"].lower() == g:
                return m
        khop = [m for m in ds if g and g in m["ten"].lower()]
        if len(khop) == 1:
            return khop[0]
        ten = "; ".join(f"{m['id']}. {m['ten']}" for m in ds)
        if not g:
            raise LoiKho("Chưa nói dùng mẫu nào. Các mẫu đã duyệt: " + ten)
        raise LoiKho(f"Không xác định được mẫu \"{chu}\". Các mẫu đã duyệt: " + ten)

    def luu_mau(self, ten: str, tai_khoan: List[str], ket_ban: bool, loi_moi: str, kiem_cu: bool, buoc: List[dict],
                nguon: str) -> int:
        ten = " ".join(str(ten or "").split())[:120]
        if not ten:
            raise LoiKho("Đặt tên mẫu.")
        if self._mot("SELECT id FROM mau_duyet WHERE lower(ten)=lower(?)", (ten,)):
            raise LoiKho(f"Đã có mẫu tên \"{ten}\". Đặt tên khác.")
        cur = self._chay(
            "INSERT INTO mau_duyet(ten, tai_khoan, ket_ban, loi_moi, kiem_cu, buoc, nguon, tao_luc) "
            "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
            (ten, json.dumps(list(tai_khoan)), int(bool(ket_ban)), str(loi_moi or ""), int(bool(kiem_cu)),
             json.dumps([_buoc_chuan(b) for b in buoc], ensure_ascii=False), str(nguon or ""), time.time()))
        return int(cur.lastrowid)

    def xoa_mau(self, mau_id: int) -> None:
        self.mau_duyet(mau_id)
        self._chay("DELETE FROM mau_duyet WHERE id=?", (int(mau_id),))

    def mau_khop(self, cd: dict) -> dict:
        """Mẫu đã duyệt có đúng lời tin, ảnh, giờ, kết bạn của chiến dịch này ({} nếu không có)."""
        dau = _dau_van(cd["buoc"], cd["ket_ban"], cd["loi_moi"])
        for m in self.ds_mau():
            if _dau_van(m["buoc"], m["ket_ban"], m["loi_moi"]) == dau:
                return m
        return {}

    def gui_thanh_cong_sau(self, sau_id: int, gioi_han: int = 200) -> List[dict]:
        """Các tin đã gửi được (để chép sang Notion Lịch sử liên hệ), kèm thông tin khách."""
        return self._nhieu(
            "SELECT s.*, k.sdt, k.ten, k.zalo_ten, k.xung_ho, k.ten_goi, c.ten AS ten_cd FROM su_kien s "
            "JOIN khach k ON k.id=s.khach_id JOIN chien_dich c ON c.id=s.cd_id "
            "WHERE s.loai='gui' AND s.ok=1 AND s.id>? ORDER BY s.id LIMIT ?", (int(sau_id), int(gioi_han)))
