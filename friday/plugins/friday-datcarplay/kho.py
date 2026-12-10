"""Kho dữ liệu riêng của CRM DatCarPlay: một file SQLite trong thư mục dữ liệu plugin (không nằm trong não).

Bản 2.1 (10/12/2026 tối, anh Việt Anh chốt): CRM đọc nhóm Zalo "DatCarplay - Nhận mã" qua nick "Đạt Carplay". Sales gửi
tên khách, số điện thoại, VIN, đời xe vào nhóm; ZaloBot (chương trình riêng của anh, KHÔNG chạy trong FRIDAY) trả mã
trong nhóm. CRM chỉ đọc: ghi khách từ tin sales, ghép mã bot trả vào đúng khách theo VIN. Không nhắn gì vào nhóm.
Đường cũ của bản 2 (FRIDAY tự chạy ZaloBot bằng token, tính mã bằng `tinh_ma.py`) vẫn còn, chỉ chạy khi có token.

Bảng:
- `ca`          một khách một dòng: thông tin xe, mã kích hoạt, sales lấy mã, đã cài, đã thu tiền.
- `sales`       người gửi khách (trong nhóm, hoặc nhắn ZaloBot): chờ duyệt, đã duyệt, bị chặn (CRM bỏ qua tin).
- `nhap_sales`  thông tin sales đang nhắn dở (thiếu SĐT, thiếu VIN...), hết hạn sau ít phút.
- `tin_bot`     mỗi tin đã xử lý (ZaloBot, hoặc tin nhóm "nhom:<id>"; "zmsg:<msgId Zalo>" trỏ tin sales sang khách).
- `thu_cho_gui` tin bot cần nhắn cho sales (báo đã được duyệt...), luồng ZaloBot gửi giúp.
- `trang_thai`  trạng thái chạy của ZaloBot (tên bot, lỗi cuối, lần nhận tin cuối) cho trang quản trị.
- `cai_dat`     khoá/giá trị (JSON).
- `nhat_ky`     việc đáng ghi (cấp mã, sửa khách, duyệt sales).

Kho của bản 1 (bảng `khach`, `ma_code`, `doi_soat`, `media`, tài khoản đăng nhập `nguoi_dung`, `phien`) vẫn nằm nguyên trong file nếu có, bản 2 không đọc, không xoá.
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


DONG_XE = ("Mazda 2", "Mazda 3", "Mazda 6", "CX-3", "CX-4", "CX-5", "CX-8", "CX-9", "MX-5")
KET_QUA = {"chua_cai": "Chưa cài", "da_cai": "Đã cài", "that_bai": "Không cài được"}
MA_TT = {"cho": "Chờ mã", "co": "Có mã", "loi": "Lỗi mã"}
SALES_TT = {"cho": "Chờ duyệt", "duyet": "Được lấy mã", "chan": "Đã chặn"}

# Ô hồ sơ khách sửa được trên trang.
O_SUA = ("ten", "sdt", "dong_xe", "nam_xe", "vin", "ket_qua", "so_tien", "da_thu", "ngay_thu", "ngay_cai", "ghi_chu")

CAI_DAT_MAC_DINH: Dict[str, Any] = {
    "zalo_bot_token": "",       # token ZaloBot (Zalo Bot Creator). Không bao giờ trả về trình duyệt.
    # Nhóm Zalo nhận mã (id hội thoại trong Hộp thư FRIDAY, nick Đạt Carplay). 0 = không đọc nhóm nào.
    "nhom_conv": 0,
    # Id Zalo của bot trả mã trong nhóm. Trống = tự nhận: người gửi có tên bắt đầu bằng "Bot" (Zalo bắt tên bot như vậy).
    "bot_ma_id": "",
    # Không đăng nhập (anh chốt 10/12/2026: ai có link đều xem được). Link mang một khoá dài ngẫu nhiên sau dấu "#":
    # khoá sửa (anh Đạt, xem và sửa), khoá xem (gửi cho đội, chỉ xem). Đổi khoá ở trang quản trị là link cũ hết tác dụng.
    "khoa_sua": "",
    "khoa_xem": "",
    # Link Zalo của bot (zalo.me/...) để anh Đạt gửi cho sales. Anh Việt Anh gửi 10/12/2026.
    "link_bot": "https://zalo.me/506073808841996239",
    "gia_ban": None,            # VND mỗi ca, điền sẵn khi đánh dấu đã thu tiền
    "doanh_thu_theo": "ngay_thu",      # ngay_thu | ngay_cai
    "tran_ma_moi_ngay": 50,     # mỗi sales tối đa bao nhiêu khách mới mỗi ngày (chặn lộ bot, nhắn hàng loạt)
    "nhap_het_han_phut": 30,    # thông tin nhắn dở giữ bao lâu
    "mau_tra_ma": "Mã kích hoạt: {ma}\nKhách: {ten} - {sdt}\nXe: {xe} - VIN {vin}",
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS ca (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ten TEXT NOT NULL DEFAULT '', sdt TEXT NOT NULL DEFAULT '', dong_xe TEXT NOT NULL DEFAULT '', nam_xe INTEGER,
  vin TEXT NOT NULL DEFAULT '',
  ma TEXT NOT NULL DEFAULT '', ma_tt TEXT NOT NULL DEFAULT 'cho', ma_loi TEXT NOT NULL DEFAULT '', ma_luc REAL,
  ma_cu TEXT NOT NULL DEFAULT '',
  nguon TEXT NOT NULL DEFAULT 'bot', sales_id TEXT NOT NULL DEFAULT '', sales_ten TEXT NOT NULL DEFAULT '',
  sales_chat TEXT NOT NULL DEFAULT '', da_bao_sales INTEGER NOT NULL DEFAULT 0, so_lan_bao INTEGER NOT NULL DEFAULT 0,
  ket_qua TEXT NOT NULL DEFAULT 'chua_cai', so_tien INTEGER, da_thu INTEGER NOT NULL DEFAULT 0,
  ngay_thu TEXT NOT NULL DEFAULT '', ngay_cai TEXT NOT NULL DEFAULT '', ghi_chu TEXT NOT NULL DEFAULT '',
  an INTEGER NOT NULL DEFAULT 0, tao_luc REAL NOT NULL, cap_nhat_luc REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ca_vin ON ca(vin);
CREATE INDEX IF NOT EXISTS ca_sales ON ca(sales_id, tao_luc);
CREATE TABLE IF NOT EXISTS sales (
  user_id TEXT PRIMARY KEY, ten_zalo TEXT NOT NULL DEFAULT '', ten TEXT NOT NULL DEFAULT '',
  trang_thai TEXT NOT NULL DEFAULT 'cho', chat TEXT NOT NULL DEFAULT '', bao_cho_luc REAL NOT NULL DEFAULT 0,
  tao_luc REAL NOT NULL, cap_nhat_luc REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS nhap_sales (user_id TEXT PRIMARY KEY, du_lieu TEXT NOT NULL, cap_nhat_luc REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tin_bot (
  message_id TEXT PRIMARY KEY, user_id TEXT NOT NULL DEFAULT '', luc REAL NOT NULL, text TEXT NOT NULL DEFAULT '',
  ket_qua TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS trang_thai (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS thu_cho_gui (
  id INTEGER PRIMARY KEY AUTOINCREMENT, chat TEXT NOT NULL, text TEXT NOT NULL, tao_luc REAL NOT NULL,
  so_lan INTEGER NOT NULL DEFAULT 0, da_gui INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cai_dat (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS nhat_ky (
  id INTEGER PRIMARY KEY AUTOINCREMENT, req_id TEXT UNIQUE, luc REAL NOT NULL, ai TEXT NOT NULL DEFAULT '',
  viec TEXT NOT NULL, conv_id INTEGER NOT NULL DEFAULT 0, chi_tiet TEXT NOT NULL DEFAULT '',
  ket_qua TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS nhat_ky_viec ON nhat_ky(viec, luc);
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

    # ---------- trạng thái chạy ----------
    def dat_trang_thai(self, **kv) -> None:
        with self._lock:
            for k, v in kv.items():
                self._x("INSERT INTO trang_thai(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                        (k, json.dumps(v, ensure_ascii=False)))

    def trang_thai(self) -> Dict[str, Any]:
        ra = {}
        for r in self._q("SELECT k, v FROM trang_thai"):
            try:
                ra[r["k"]] = json.loads(r["v"])
            except ValueError:
                pass
        return ra

    # ---------- ca (khách) ----------
    @staticmethod
    def _ca_ra(r: Optional[dict]) -> Optional[dict]:
        if not r:
            return None
        d = dict(r)
        d["da_thu"] = bool(d.get("da_thu"))
        d["an"] = bool(d.get("an"))
        d["da_bao_sales"] = bool(d.get("da_bao_sales"))
        return d

    def ca(self, cid: int) -> Optional[dict]:
        r = self._q("SELECT * FROM ca WHERE id=?", (int(cid),))
        return self._ca_ra(r[0] if r else None)

    def ds_ca(self) -> List[dict]:
        return [self._ca_ra(r) for r in self._q("SELECT * FROM ca ORDER BY tao_luc DESC, id DESC")]

    def ca_theo_vin(self, vin: str) -> List[dict]:
        return [self._ca_ra(r) for r in self._q("SELECT * FROM ca WHERE vin=? AND vin!='' ORDER BY id", (vin,))]

    def them_ca(self, **cot) -> dict:
        t = self.now()
        tao = cot.pop("tao_luc", None)      # khách từ nhóm: giờ sales gửi tin (đọc bù tin cũ vẫn đúng giờ)
        cho_phep = set(O_SUA) | {"ma", "ma_tt", "ma_loi", "ma_luc", "nguon", "sales_id", "sales_ten", "sales_chat",
                                 "da_bao_sales"}
        cot = {k: v for k, v in cot.items() if k in cho_phep}
        cot["tao_luc"] = float(tao) if tao else t
        cot["cap_nhat_luc"] = t
        for k in ("da_thu", "da_bao_sales"):
            if k in cot:
                cot[k] = int(bool(cot[k]))
        ten_cot = list(cot)
        cid = self._x(f"INSERT INTO ca({', '.join(ten_cot)}) VALUES({', '.join('?' for _ in ten_cot)})",
                      [cot[k] for k in ten_cot]).lastrowid
        return self.ca(cid)

    def sua_ca(self, cid: int, **cot) -> dict:
        cho_phep = set(O_SUA) | {"ma", "ma_tt", "ma_loi", "ma_luc", "ma_cu", "an", "da_bao_sales", "so_lan_bao",
                                 "sales_id", "sales_ten", "sales_chat"}
        cot = {k: v for k, v in cot.items() if k in cho_phep}
        for k in ("da_thu", "an", "da_bao_sales"):
            if k in cot:
                cot[k] = int(bool(cot[k]))
        if cot:
            self._x(f"UPDATE ca SET {', '.join(f'{k}=?' for k in cot)}, cap_nhat_luc=? WHERE id=?",
                    [*cot.values(), self.now(), int(cid)])
        ca = self.ca(cid)
        if not ca:
            raise KhongThay("Không có khách này.")
        return ca

    def dem_ca_cua_sales(self, sales_id: str, tu_luc: float) -> int:
        return int(self._q("SELECT COUNT(*) AS n FROM ca WHERE sales_id=? AND tao_luc>=?",
                           (sales_id, tu_luc))[0]["n"])

    def ca_can_tinh_ma(self, gioi_han: int = 20) -> List[dict]:
        # Khách từ nhóm: mã do bot trong nhóm trả, FRIDAY không tự tính (tránh hai mã khác nhau cho một khách).
        return [self._ca_ra(r) for r in self._q(
            "SELECT * FROM ca WHERE ma_tt='cho' AND vin!='' AND nguon!='nhom' ORDER BY id LIMIT ?", (int(gioi_han),))]

    def ca_moi_nhat_cua_sales(self, sales_id: str, nguon: str, tu_luc: float) -> Optional[dict]:
        r = self._q("SELECT * FROM ca WHERE sales_id=? AND nguon=? AND tao_luc>=? ORDER BY tao_luc DESC, id DESC LIMIT 1",
                    (str(sales_id), nguon, float(tu_luc)))
        return self._ca_ra(r[0] if r else None)

    def ca_nhom_cho_ma(self, tu_luc: float) -> List[dict]:
        return [self._ca_ra(r) for r in self._q(
            "SELECT * FROM ca WHERE nguon='nhom' AND ma_tt='cho' AND an=0 AND tao_luc>=? ORDER BY id", (float(tu_luc),))]

    def ca_can_bao_sales(self, toi_da_lan: int, gioi_han: int = 20) -> List[dict]:
        return [self._ca_ra(r) for r in self._q(
            "SELECT * FROM ca WHERE nguon='bot' AND ma_tt='co' AND da_bao_sales=0 AND sales_chat!='' AND so_lan_bao<?"
            " ORDER BY id LIMIT ?", (int(toi_da_lan), int(gioi_han)))]

    # ---------- sales ----------
    def sales(self, user_id: str) -> Optional[dict]:
        r = self._q("SELECT * FROM sales WHERE user_id=?", (str(user_id),))
        return r[0] if r else None

    def ds_sales(self) -> List[dict]:
        return self._q("SELECT * FROM sales ORDER BY CASE trang_thai WHEN 'cho' THEN 0 WHEN 'duyet' THEN 1 ELSE 2 END,"
                       " tao_luc")

    def dam_bao_sales(self, user_id: str, ten_zalo: str, chat: str, trang_thai_moi: str = "cho") -> dict:
        """Thêm sales nếu chưa có (trạng thái `trang_thai_moi`), cập nhật tên Zalo. Không đổi trạng thái người đã có."""
        t = self.now()
        self._x("INSERT INTO sales(user_id, ten_zalo, chat, trang_thai, tao_luc, cap_nhat_luc) VALUES(?,?,?,?,?,?)"
                " ON CONFLICT(user_id) DO UPDATE SET ten_zalo=CASE WHEN excluded.ten_zalo!='' THEN excluded.ten_zalo"
                " ELSE sales.ten_zalo END, chat=CASE WHEN excluded.chat!='' THEN excluded.chat ELSE sales.chat END",
                (str(user_id), str(ten_zalo or "")[:80], str(chat or "")[:80],
                 trang_thai_moi if trang_thai_moi in ("cho", "duyet") else "cho", t, t))
        return self.sales(user_id)

    def sua_sales(self, user_id: str, **cot) -> dict:
        cot = {k: v for k, v in cot.items() if k in ("ten", "trang_thai", "bao_cho_luc")}
        if cot:
            self._x(f"UPDATE sales SET {', '.join(f'{k}=?' for k in cot)}, cap_nhat_luc=? WHERE user_id=?",
                    [*cot.values(), self.now(), str(user_id)])
        s = self.sales(user_id)
        if not s:
            raise KhongThay("Không có sales này.")
        return s

    def xoa_sales(self, user_id: str) -> None:
        self._x("DELETE FROM sales WHERE user_id=?", (str(user_id),))
        self._x("DELETE FROM nhap_sales WHERE user_id=?", (str(user_id),))

    # ---------- tin nhắn dở của sales ----------
    def nhap(self, user_id: str, het_han_giay: float) -> Dict[str, Any]:
        r = self._q("SELECT du_lieu, cap_nhat_luc FROM nhap_sales WHERE user_id=?", (str(user_id),))
        if not r or self.now() - float(r[0]["cap_nhat_luc"]) > het_han_giay:
            return {}
        try:
            d = json.loads(r[0]["du_lieu"])
        except ValueError:
            return {}
        return d if isinstance(d, dict) else {}

    def luu_nhap(self, user_id: str, d: Dict[str, Any]) -> None:
        if not d:
            self._x("DELETE FROM nhap_sales WHERE user_id=?", (str(user_id),))
            return
        self._x("INSERT INTO nhap_sales(user_id, du_lieu, cap_nhat_luc) VALUES(?,?,?) ON CONFLICT(user_id)"
                " DO UPDATE SET du_lieu=excluded.du_lieu, cap_nhat_luc=excluded.cap_nhat_luc",
                (str(user_id), json.dumps(d, ensure_ascii=False), self.now()))

    # ---------- tin ZaloBot ----------
    def nhan_tin(self, message_id: str, user_id: str, text: str) -> bool:
        """Ghi một tin trước khi xử lý. False nếu tin này đã xử lý rồi (Zalo gửi lại, khởi động lại)."""
        if not message_id:
            return True
        cur = self._x("INSERT OR IGNORE INTO tin_bot(message_id, user_id, luc, text) VALUES(?,?,?,?)",
                      (str(message_id), str(user_id), self.now(), str(text or "")[:500]))
        return cur.rowcount > 0

    def ket_qua_tin(self, message_id: str, ket_qua: str) -> None:
        if message_id:
            self._x("UPDATE tin_bot SET ket_qua=? WHERE message_id=?", (str(ket_qua)[:200], str(message_id)))

    def tra_tin(self, message_id: str) -> Optional[dict]:
        r = self._q("SELECT * FROM tin_bot WHERE message_id=?", (str(message_id),))
        return r[0] if r else None

    def quen_tin(self, tien_to: str) -> int:
        """Xoá dấu "đã xử lý" của các tin có tiền tố này (đọc lại nhóm từ đầu). Không xoá khách nào."""
        n = self._x("DELETE FROM tin_bot WHERE message_id LIKE ?", (tien_to + "%",)).rowcount
        self._x("DELETE FROM nhap_sales WHERE user_id LIKE ?", (tien_to + "%",))
        return n

    def tin_gan_day(self, tien_to: str, gioi_han: int = 30) -> List[dict]:
        return self._q("SELECT * FROM tin_bot WHERE message_id LIKE ? ORDER BY luc DESC LIMIT ?",
                       (tien_to + "%", int(gioi_han)))

    # ---------- tin chờ ZaloBot gửi ----------
    def them_thu(self, chat: str, text: str) -> None:
        self._x("INSERT INTO thu_cho_gui(chat, text, tao_luc) VALUES(?,?,?)", (str(chat), str(text)[:3000], self.now()))

    def thu_can_gui(self, toi_da_lan: int, gioi_han: int = 20) -> List[dict]:
        return self._q("SELECT * FROM thu_cho_gui WHERE da_gui=0 AND so_lan<? ORDER BY id LIMIT ?",
                       (int(toi_da_lan), int(gioi_han)))

    def xong_thu(self, tid: int, ok: bool) -> None:
        if ok:
            self._x("UPDATE thu_cho_gui SET da_gui=1, so_lan=so_lan+1 WHERE id=?", (int(tid),))
        else:
            self._x("UPDATE thu_cho_gui SET so_lan=so_lan+1 WHERE id=?", (int(tid),))

    # ---------- nhật ký ----------
    def ghi_viec(self, viec: str, chi_tiet: str = "", ket_qua: str = "", ai: str = "") -> None:
        self._x("INSERT INTO nhat_ky(luc, ai, viec, chi_tiet, ket_qua) VALUES(?,?,?,?,?)",
                (self.now(), ai[:60], viec, chi_tiet[:500], ket_qua[:300]))
