"""Kho dữ liệu riêng của CRM DatCarPlay: một file SQLite trong thư mục dữ liệu plugin (không nằm trong não).

Bảng:
- `khach`       hồ sơ một khách (một cuộc chat riêng trên nick Zalo của anh Đạt): xe, VIN, USB, kết quả, tiền.
- `ma_code`     mã anh Đạt gửi anh Luyện, tách từ tin nhắn; mỗi (mã, tin) một dòng.
- `doi_soat`    mỗi ngày một dòng: đã đối chiếu chưa, có thể thiếu tin không.
- `nguoi_dung`, `phien`, `dang_nhap_sai`: đăng nhập riêng của trang CRM (không dùng tài khoản FRIDAY).
- `cai_dat`     khoá/giá trị (JSON).
- `nhat_ky`     mỗi lần gửi tin / soạn nháp, khoá `req_id` để bấm đúp không gửi hai lần.
- `media`       video, ảnh feedback anh tải lên trang quản trị.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


class LoiKho(Exception):
    """Lỗi nghiệp vụ, câu chữ đưa thẳng cho người dùng."""


class KhongThay(LoiKho):
    """Không có, hoặc không được xem (trang web trả 404)."""


# Giá trị hợp lệ của các ô chọn.
DONG_XE = ("Mazda 2", "Mazda 3", "Mazda 6", "CX-3", "CX-4", "CX-5", "CX-8", "CX-9", "MX-5")
USB = {"chua": "Chưa có", "dang_tim": "Đang tìm", "san_sang": "Sẵn sàng"}
KET_QUA = {"dang_lam": "Đang làm", "da_cai": "Đã cài", "that_bai": "Không cài được"}

# Ô hồ sơ khách anh Đạt sửa được trên trang.
O_SUA = ("dong_xe", "nam_xe", "vin", "usb", "ket_qua", "so_tien", "da_thu", "ngay_thu", "ngay_cai", "ghi_chu", "sdt", "ten")
# Khách anh Đạt thêm tay (khách đã chốt trước khi nối Zalo): chat = "tay:<mã>", không có cuộc chat Zalo.
TIEN_TO_TAY = "tay:"
# Ô máy tự điền từ tin khách (sửa tay rồi thì máy không ghi đè).
O_TU_DIEN = ("dong_xe", "nam_xe", "vin", "usb", "sdt")

CAI_DAT_MAC_DINH: Dict[str, Any] = {
    "conn_id": "",              # id kết nối Zalo "Đạt Carplay" (trang Kết nối của FRIDAY)
    "luyen_chat": "",           # id chat riêng với anh Luyện
    "bo_qua_chat": [],          # chat riêng khác không phải khách (người nhà, bạn bè)
    "link_nhom": "",            # link nhóm Zalo hỗ trợ khách
    "kieu_ma": "vin",           # kiểu mã gửi anh Luyện (xem trich.KIEU_MA)
    "tinh_phi_theo": "ma_khac_nhau",   # ma_khac_nhau | moi_lan_gui
    "gia_moi_ma": None,         # VND; None = chưa có (chi phí, lợi nhuận hiện "?")
    "gia_ban": None,            # VND mỗi ca, điền sẵn khi đánh dấu đã cài
    "doanh_thu_theo": "ngay_thu",      # ngay_thu | ngay_cai
    "gio_doi_soat": "22:00",
    "nhac_sau_gio": 24,         # khách im bao nhiêu giờ thì đưa vào "Cần nhắc USB"
    "nhac_cach_ngay": 2,        # cách lần nhắc trước bao nhiêu ngày
    "ai_tu_tra_loi": True,      # bot của nick tự trả lời khách (anh chốt 27/11/2026); False = AI chỉ soạn nháp
    "tu_soan": True,            # (khi AI chỉ soạn nháp) tự soạn nháp khi khách nhắn
    "tran_nhap_moi_gio": 20,
    # Bot mã (anh tự tạo mã, 10/12/2026): đủ tên, SĐT, VIN, đời xe là nick Đạt Carplay nhắn cho bot mã, bot mã trả mã,
    # CRM ghi mã vào hồ sơ và nhắn lên nhóm Zalo nhận mã. Chưa chọn chat bot mã thì không chạy.
    "bot_ma_chat": "",          # id chat với bot mã (riêng hoặc nhóm)
    "bot_ma_nhom": False,       # chat bot mã là nhóm
    "mau_xin_ma": "{vin}",
    "nhom_nhan_ma": "",         # id nhóm Zalo nhận mã
    "mau_tra_ma": "Mã kích hoạt cho {ten} - {sdt} - {xe} - VIN {vin}: {ma}",
    "xin_ma_tu_dong": True,
    "tran_ma_moi_ngay": 50,     # chặn chạy lố (khách gửi hàng loạt VIN...)
    "cho_ma_giay": 120,
    "xin_ma_tu_luc": 0,         # lúc anh bật bot mã: chỉ tự xin cho khách có hoạt động từ lúc này (không xin hàng loạt khách cũ)
    "loi_nhac_usb": ("Nhắc khách nhẹ nhàng chuẩn bị một USB định dạng FAT32, dung lượng dưới 64GB để cài, "
                     "hỏi khách đã tìm được chưa. Ngắn gọn, lễ phép."),
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS khach (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tk TEXT NOT NULL, chat TEXT NOT NULL, conv_id INTEGER NOT NULL DEFAULT 0, ten TEXT NOT NULL DEFAULT '',
  dong_xe TEXT NOT NULL DEFAULT '', nam_xe INTEGER, vin TEXT NOT NULL DEFAULT '',
  usb TEXT NOT NULL DEFAULT 'chua', ket_qua TEXT NOT NULL DEFAULT 'dang_lam',
  so_tien INTEGER, da_thu INTEGER NOT NULL DEFAULT 0, ngay_thu TEXT NOT NULL DEFAULT '', ngay_cai TEXT NOT NULL DEFAULT '',
  ghi_chu TEXT NOT NULL DEFAULT '', an INTEGER NOT NULL DEFAULT 0,
  lan_nhac_cuoi REAL, so_lan_nhac INTEGER NOT NULL DEFAULT 0,
  tay TEXT NOT NULL DEFAULT '[]', tu_dong TEXT NOT NULL DEFAULT '[]',
  quet_den INTEGER NOT NULL DEFAULT 0, ai_da_soan_cho INTEGER NOT NULL DEFAULT 0,
  tao_luc REAL NOT NULL, cap_nhat_luc REAL NOT NULL,
  UNIQUE(tk, chat)
);
CREATE INDEX IF NOT EXISTS khach_conv ON khach(conv_id);
CREATE INDEX IF NOT EXISTS khach_vin ON khach(vin);
CREATE TABLE IF NOT EXISTS ma_code (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ma TEXT NOT NULL, msg_key TEXT NOT NULL, gui_luc REAL NOT NULL, ngay TEXT NOT NULL,
  khach_id INTEGER, ghep_tay INTEGER NOT NULL DEFAULT 0,
  UNIQUE(ma, msg_key)
);
CREATE INDEX IF NOT EXISTS ma_ngay ON ma_code(ngay);
CREATE TABLE IF NOT EXISTS doi_soat (
  ngay TEXT PRIMARY KEY, trang_thai TEXT NOT NULL DEFAULT 'chua', dang_chay_luc REAL, xong_luc REAL,
  so_tin INTEGER NOT NULL DEFAULT 0, so_ma INTEGER NOT NULL DEFAULT 0, so_anh INTEGER NOT NULL DEFAULT 0,
  thieu INTEGER NOT NULL DEFAULT 0, loi TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS nguoi_dung (
  ten TEXT PRIMARY KEY, bam TEXT NOT NULL, tao_luc REAL NOT NULL, doi_luc REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS phien (
  bam_token TEXT PRIMARY KEY, ten TEXT NOT NULL, tao_luc REAL NOT NULL, het_han REAL NOT NULL,
  dung_luc REAL NOT NULL, ip TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS dang_nhap_sai (
  khoa TEXT PRIMARY KEY, so INTEGER NOT NULL DEFAULT 0, dau REAL NOT NULL, khoa_den REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cai_dat (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nhat_ky (
  id INTEGER PRIMARY KEY AUTOINCREMENT, req_id TEXT UNIQUE, luc REAL NOT NULL, ai TEXT NOT NULL DEFAULT '',
  viec TEXT NOT NULL, conv_id INTEGER NOT NULL DEFAULT 0, chi_tiet TEXT NOT NULL DEFAULT '',
  ket_qua TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS nhat_ky_viec ON nhat_ky(viec, luc);
CREATE TABLE IF NOT EXISTS media (
  id INTEGER PRIMARY KEY AUTOINCREMENT, loai TEXT NOT NULL, ten TEXT NOT NULL, tep TEXT NOT NULL, tao_luc REAL NOT NULL
);
"""


class Kho:
    def __init__(self, duong: Path, now=time.time):
        self.duong = Path(duong)
        self.duong.parent.mkdir(parents=True, exist_ok=True)
        self.now = now
        self._lock = threading.RLock()
        self._db = sqlite3.connect(str(self.duong), timeout=5, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA busy_timeout=5000")
        self._db.executescript(_SCHEMA)
        # Nâng cấp kho cũ: cột số điện thoại (thêm 27/11/2026).
        cot = {r[1] for r in self._db.execute("PRAGMA table_info(khach)").fetchall()}
        for ten_cot, kieu in (("sdt", "TEXT NOT NULL DEFAULT ''"), ("ma", "TEXT NOT NULL DEFAULT ''"),
                              ("ma_tt", "TEXT NOT NULL DEFAULT ''"), ("ma_xin_luc", "REAL"), ("ma_luc", "REAL"),
                              ("ma_moc", "INTEGER NOT NULL DEFAULT 0"), ("ma_loi", "TEXT NOT NULL DEFAULT ''"),
                              ("ma_nhom", "INTEGER NOT NULL DEFAULT 0")):
            if ten_cot not in cot:
                self._db.execute(f"ALTER TABLE khach ADD COLUMN {ten_cot} {kieu}")

    # ---------- tiện ích ----------
    def _q(self, sql: str, args: Iterable = ()) -> List[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, tuple(args)).fetchall()]

    def _x(self, sql: str, args: Iterable = ()) -> sqlite3.Cursor:
        with self._lock:
            return self._db.execute(sql, tuple(args))

    def dong(self) -> None:
        with self._lock:
            try:
                self._db.close()
            except sqlite3.Error:
                pass

    # ---------- cài đặt ----------
    def cai_dat(self) -> Dict[str, Any]:
        d = dict(CAI_DAT_MAC_DINH)
        for r in self._q("SELECT k, v FROM cai_dat"):
            if r["k"] in d:
                try:
                    d[r["k"]] = json.loads(r["v"])
                except ValueError:
                    pass
        return d

    def luu_cai_dat(self, moi: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            for k, v in moi.items():
                if k in CAI_DAT_MAC_DINH:
                    self._x("INSERT INTO cai_dat(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                            (k, json.dumps(v, ensure_ascii=False)))
        return self.cai_dat()

    # ---------- khách ----------
    @staticmethod
    def _khach_ra(r: Optional[dict]) -> Optional[dict]:
        if not r:
            return None
        d = dict(r)
        for k in ("tay", "tu_dong"):
            try:
                d[k] = json.loads(d.get(k) or "[]")
            except ValueError:
                d[k] = []
        d["da_thu"] = bool(d.get("da_thu"))
        d["an"] = bool(d.get("an"))
        return d

    def khach_theo_chat(self, tk: str, chat: str) -> Optional[dict]:
        r = self._q("SELECT * FROM khach WHERE tk=? AND chat=?", (tk, chat))
        return self._khach_ra(r[0] if r else None)

    def khach_theo_id(self, kid: int) -> Optional[dict]:
        r = self._q("SELECT * FROM khach WHERE id=?", (int(kid),))
        return self._khach_ra(r[0] if r else None)

    def dam_bao_khach(self, tk: str, chat: str, conv_id: int, ten: str = "") -> dict:
        """Hồ sơ của một chat, tạo mới nếu chưa có. Cập nhật id hội thoại và tên hiển thị."""
        t = self.now()
        with self._lock:
            self._x("INSERT INTO khach(tk, chat, conv_id, ten, tao_luc, cap_nhat_luc) VALUES(?,?,?,?,?,?)"
                    " ON CONFLICT(tk, chat) DO UPDATE SET conv_id=excluded.conv_id,"
                    " ten=CASE WHEN excluded.ten != '' THEN excluded.ten ELSE khach.ten END",
                    (tk, chat, int(conv_id or 0), str(ten or "")[:120], t, t))
            return self.khach_theo_chat(tk, chat)

    def them_khach_tay(self, tk: str, ten: str) -> dict:
        import uuid
        t = self.now()
        chat = TIEN_TO_TAY + uuid.uuid4().hex[:12]
        self._x("INSERT INTO khach(tk, chat, conv_id, ten, tao_luc, cap_nhat_luc) VALUES(?,?,?,?,?,?)",
                (tk, chat, 0, str(ten)[:120], t, t))
        return self.khach_theo_chat(tk, chat)

    def ds_khach(self, tk: str) -> List[dict]:
        return [self._khach_ra(r) for r in self._q("SELECT * FROM khach WHERE tk=?", (tk,))]

    def sua_khach(self, kid: int, thay: Dict[str, Any], tay: bool) -> dict:
        """Ghi các ô đã kiểm. `tay=True`: anh Đạt sửa (đánh dấu ô là sửa tay, máy thôi tự điền ô đó).
        `tay=False`: máy tự điền, bỏ qua ô đã sửa tay."""
        with self._lock:
            k = self.khach_theo_id(kid)
            if not k:
                raise KhongThay("không có khách này")
            ds_tay, ds_tu = set(k["tay"]), set(k["tu_dong"])
            cot, gia_tri = [], []
            for o, v in thay.items():
                if o not in O_SUA:
                    continue
                if not tay and o in ds_tay:
                    continue
                cot.append(f"{o}=?")
                gia_tri.append(int(v) if o == "da_thu" else v)
                if tay:
                    ds_tay.add(o)
                    ds_tu.discard(o)
                elif o in O_TU_DIEN:
                    ds_tu.add(o)
            if not cot:
                return k
            cot += ["tay=?", "tu_dong=?", "cap_nhat_luc=?"]
            gia_tri += [json.dumps(sorted(ds_tay)), json.dumps(sorted(ds_tu)), self.now(), int(kid)]
            self._x(f"UPDATE khach SET {', '.join(cot)} WHERE id=?", gia_tri)
            return self.khach_theo_id(kid)

    def dat_cot(self, kid: int, **cot) -> None:
        """Cột nội bộ (không phải ô hồ sơ): an, quet_den, ai_da_soan_cho, lan_nhac_cuoi, so_lan_nhac."""
        cho_phep = {"an", "quet_den", "ai_da_soan_cho", "lan_nhac_cuoi", "so_lan_nhac", "ma", "ma_tt", "ma_xin_luc",
                    "ma_luc", "ma_moc", "ma_loi", "ma_nhom"}
        cot = {k: v for k, v in cot.items() if k in cho_phep}
        if not cot:
            return
        self._x(f"UPDATE khach SET {', '.join(f'{k}=?' for k in cot)}, cap_nhat_luc=? WHERE id=?",
                [*cot.values(), self.now(), int(kid)])

    def khach_theo_vin(self, tk: str, vin: str) -> List[dict]:
        return [self._khach_ra(r) for r in self._q("SELECT * FROM khach WHERE tk=? AND vin=? AND vin!=''", (tk, vin))]

    # ---------- mã code ----------
    def them_ma(self, ma: str, msg_key: str, gui_luc: float, ngay: str) -> bool:
        cur = self._x("INSERT OR IGNORE INTO ma_code(ma, msg_key, gui_luc, ngay) VALUES(?,?,?,?)",
                      (ma, msg_key, float(gui_luc), ngay))
        return cur.rowcount > 0

    def ds_ma(self, tu_ngay: str = "", den_ngay: str = "") -> List[dict]:
        sql, a = "SELECT * FROM ma_code WHERE 1=1", []
        if tu_ngay:
            sql += " AND ngay>=?"; a.append(tu_ngay)
        if den_ngay:
            sql += " AND ngay<=?"; a.append(den_ngay)
        return self._q(sql + " ORDER BY gui_luc", a)

    def ma_dau_tien(self) -> Dict[str, str]:
        """Ngày gửi ĐẦU TIÊN của mỗi mã (tính phí 'mỗi mã khác nhau' một lần, vào ngày đó)."""
        return {r["ma"]: r["ngay"] for r in self._q("SELECT ma, MIN(ngay) AS ngay FROM ma_code GROUP BY ma")}

    def ghep_ma(self, ma_id: int, khach_id: Optional[int], tay: bool) -> None:
        r = self._q("SELECT ma FROM ma_code WHERE id=?", (int(ma_id),))
        if not r:
            raise KhongThay("không có mã này")
        # Mọi lần gửi của cùng một mã đi chung một ca.
        self._x("UPDATE ma_code SET khach_id=?, ghep_tay=? WHERE ma=?",
                (int(khach_id) if khach_id else None, 1 if tay else 0, r[0]["ma"]))

    def ghep_tu_dong(self, ma: str, khach_id: int) -> None:
        self._x("UPDATE ma_code SET khach_id=? WHERE ma=? AND ghep_tay=0 AND khach_id IS NULL", (int(khach_id), ma))

    def khach_co_ma(self) -> set:
        return {r["khach_id"] for r in self._q("SELECT DISTINCT khach_id FROM ma_code WHERE khach_id IS NOT NULL")}

    # ---------- đối soát ----------
    def doi_soat(self, ngay: str) -> Optional[dict]:
        r = self._q("SELECT * FROM doi_soat WHERE ngay=?", (ngay,))
        return r[0] if r else None

    def ds_doi_soat(self, tu_ngay: str, den_ngay: str) -> List[dict]:
        return self._q("SELECT * FROM doi_soat WHERE ngay>=? AND ngay<=? ORDER BY ngay", (tu_ngay, den_ngay))

    def nhan_doi_soat(self, ngay: str, het_han_giay: float = 600) -> bool:
        """Giữ quyền đối soát một ngày (khoá thuê có hạn). False nếu lượt khác đang chạy."""
        t = self.now()
        with self._lock:
            self._x("INSERT OR IGNORE INTO doi_soat(ngay) VALUES(?)", (ngay,))
            cur = self._x("UPDATE doi_soat SET dang_chay_luc=? WHERE ngay=? AND"
                          " (dang_chay_luc IS NULL OR dang_chay_luc < ?)", (t, ngay, t - het_han_giay))
            return cur.rowcount > 0

    def xong_doi_soat(self, ngay: str, so_tin: int, so_ma: int, so_anh: int, thieu: bool, loi: str = "") -> None:
        self._x("UPDATE doi_soat SET trang_thai=?, dang_chay_luc=NULL, xong_luc=?, so_tin=?, so_ma=?, so_anh=?,"
                " thieu=?, loi=? WHERE ngay=?",
                ("loi" if loi else "xong", self.now(), so_tin, so_ma, so_anh, 1 if thieu else 0, loi[:300], ngay))

    # ---------- nhật ký gửi ----------
    def giu_req(self, req_id: str, ai: str, viec: str, conv_id: int, chi_tiet: str = "") -> bool:
        """Ghi trước khi gửi. False nếu req_id này đã có (bấm đúp, mạng gửi lại): KHÔNG gửi lần hai."""
        cur = self._x("INSERT OR IGNORE INTO nhat_ky(req_id, luc, ai, viec, conv_id, chi_tiet, ket_qua)"
                      " VALUES(?,?,?,?,?,?,'dang_gui')",
                      (req_id, self.now(), ai, viec, int(conv_id), chi_tiet[:500]))
        return cur.rowcount > 0

    def ket_qua_req(self, req_id: str) -> str:
        r = self._q("SELECT ket_qua FROM nhat_ky WHERE req_id=?", (req_id,))
        return r[0]["ket_qua"] if r else ""

    def xong_req(self, req_id: str, ket_qua: str) -> None:
        self._x("UPDATE nhat_ky SET ket_qua=? WHERE req_id=?", (ket_qua[:300], req_id))

    def ghi_viec(self, viec: str, conv_id: int = 0, chi_tiet: str = "", ket_qua: str = "") -> None:
        self._x("INSERT INTO nhat_ky(luc, viec, conv_id, chi_tiet, ket_qua) VALUES(?,?,?,?,?)",
                (self.now(), viec, int(conv_id), chi_tiet[:500], ket_qua[:300]))

    def dem_viec(self, viec: str, tu_luc: float) -> int:
        return int(self._q("SELECT COUNT(*) AS n FROM nhat_ky WHERE viec=? AND luc>=?", (viec, tu_luc))[0]["n"])

    # ---------- media ----------
    def them_media(self, loai: str, ten: str, tep: str) -> int:
        return int(self._x("INSERT INTO media(loai, ten, tep, tao_luc) VALUES(?,?,?,?)",
                           (loai, ten[:120], tep, self.now())).lastrowid)

    def ds_media(self) -> List[dict]:
        return self._q("SELECT id, loai, ten, tep, tao_luc FROM media ORDER BY loai, id")

    def media(self, mid: int) -> Optional[dict]:
        r = self._q("SELECT * FROM media WHERE id=?", (int(mid),))
        return r[0] if r else None

    def xoa_media(self, mid: int) -> Optional[dict]:
        m = self.media(mid)
        if m:
            self._x("DELETE FROM media WHERE id=?", (int(mid),))
        return m
