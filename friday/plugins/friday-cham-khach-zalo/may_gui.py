"""Bộ máy gửi của mục Friday Zalo Auto. Chạy máy, không dùng AI cho từng tin.

Mỗi nhịp (khoảng 20 giây một lần), với từng tài khoản Zalo đang được chiến dịch dùng, máy làm NHIỀU NHẤT một việc:
  1. Gửi bước kế cho một khách đã tới hẹn (khách đang chăm trước, khách mới sau), nếu tài khoản đã qua khoảng nghỉ giữa
     hai tin và chưa chạm trần tin của ngày.
  2. Nếu không gửi gì: tra một lô nhỏ số điện thoại ra tài khoản Zalo (số đã tra rồi thì lấy lại, không tra nữa).

Luật an toàn (anh Việt Anh chốt qua chiến dịch VDM SAPA 16 đến 18/12/2026):
  - Chỉ gửi trong khung giờ cài đặt, nghỉ Chủ nhật; mỗi tài khoản cách 90 đến 180 giây giữa hai tin; trần tin và trần tra mỗi ngày.
  - Zalo báo tra hay gửi quá nhiều: tài khoản đó nghỉ việc ấy tới sáng hôm sau, báo anh.
  - Zalo báo tài khoản bị hạn chế, khoá: tài khoản đó dừng hẳn, chỉ anh bật lại được, báo anh.
  - "Chặn tin người lạ", "không muốn nhận tin" là chuyện của riêng khách đó: ghi lại, làm khách sau.
  - Gửi quá giờ chờ: KHÔNG rõ tin đã tới chưa, nên không bao giờ gửi lại; khách chuyển sang "Chờ anh xem".
  - Khách đã trả lời (thấy trong Hộp thư FRIDAY) thì dừng chuỗi; Trợ lý Thiên Phúc và anh trả lời như bình thường.
  - Khách đã từng nhắn với tài khoản đó từ trước: không gửi, chuyển "Chờ anh xem" (khi chiến dịch bật kiểm khách cũ).
"""
from __future__ import annotations

import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from .kho import KET_THUC, LY_DO_HET_GIO, Kho
from .mau import dien

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
HAN_BO_NHO_SO = 90 * 86400          # số đã tra giữ 90 ngày
QUET_TRA_LOI_GIAY = 300             # mỗi 5 phút xem khách nào đã trả lời
LOI_KHAC_MOT_KHACH = 3              # một khách gặp lỗi lạ 3 lần ở cùng một bước thì thôi gửi khách đó
LOI_KHAC_DUNG_TAI_KHOAN = 6        # sáu lần gửi liền nhau đều lỗi lạ: máy hay Zalo hỏng, dừng tài khoản chờ anh
LOI_KHAC_TOI_DA = 2                 # hai lỗi lạ liên tiếp ở một tài khoản thì cho tài khoản nghỉ
NGHI_LOI_KHAC_GIAY = 2 * 3600
ANH_HOP_LE = {".jpg", ".jpeg", ".png", ".webp"}


# ============================================================
# Đọc lỗi Zalo
# ============================================================
def loai_loi(err: Any, la_het_gio: bool = False) -> str:
    """khong_ro | chan_la | tu_choi | gioi_han | khoa | phien | khac"""
    if la_het_gio:
        return "khong_ro"
    e = str(err or "").lower()
    if "người lạ" in e or "stranger" in e:
        return "chan_la"
    if "không muốn nhận tin" in e:
        return "tu_choi"
    if any(k in e for k in ("bị khóa", "bị khoá", "khóa tài khoản", "khoá tài khoản", "hạn chế", "locked", "banned",
                            "restricted", "spam")):
        return "khoa"
    if any(k in e for k in ("quá nhiều", "bất thường", "too many", "rate limit", "vượt quá", "giới hạn", "limit")):
        return "gioi_han"
    if any(k in e for k in ("not logged", "chưa đăng nhập", "đăng nhập lại", "login", "phiên", "session", "cookie")):
        return "phien"
    return "khac"


def lay_msg_id(data: Any) -> str:
    """Tìm msgId trong kết quả `msg send` (zca-js lồng khác nhau tuỳ bản)."""
    if isinstance(data, dict):
        for k in ("msgId", "msg_id", "messageId", "message_id"):
            if data.get(k):
                return str(data[k])
        for v in data.values():
            r = lay_msg_id(v)
            if r:
                return r
    if isinstance(data, list):
        for v in data:
            r = lay_msg_id(v)
            if r:
                return r
    return ""


# ============================================================
# Giờ giấc
# ============================================================
def _dt(ts: float) -> datetime:
    return datetime.fromtimestamp(ts, TZ)


def _hhmm(s: str, mac_dinh: Tuple[int, int]) -> Tuple[int, int]:
    try:
        h, m = str(s).split(":")
        h, m = int(h), int(m)
        if 0 <= h <= 23 and 0 <= m <= 59:
            return h, m
    except (ValueError, AttributeError):
        pass
    return mac_dinh


def dau_ngay(ts: float) -> float:
    d = _dt(ts)
    return d.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def sang_mai(ts: float, gio_bat_dau: str = "08:00") -> float:
    h, m = _hhmm(gio_bat_dau, (8, 0))
    d = _dt(ts) + timedelta(days=1)
    return d.replace(hour=h, minute=m, second=0, microsecond=0).timestamp()


def ngoai_gio(ts: float, cd: dict) -> str:
    """"" nếu đang trong giờ gửi, ngược lại là lý do."""
    d = _dt(ts)
    if int(cd.get("nghi_chu_nhat") or 0) and d.weekday() == 6:
        return "chu_nhat"
    bd = _hhmm(cd.get("gio_bat_dau"), (8, 0))
    kt = _hhmm(cd.get("gio_ket_thuc"), (20, 30))
    if (d.hour, d.minute) < bd or (d.hour, d.minute) >= kt:
        return "ngoai_gio"
    return ""


def toi_hen(khach: dict, buoc: dict, ts: float) -> bool:
    """Bước này của khách đã tới lúc gửi chưa. Bước đầu: ngay. Bước sau: đủ `sau_ngay` NGÀY LỊCH kể từ ngày nhận tin đầu
    (giờ Việt Nam) và đã qua giờ hẹn của bước (nếu có)."""
    if int(khach.get("da_gui") or 0) == 0:
        return True
    goc = float(khach.get("gui_dau") or 0)
    if not goc:
        return False
    ngay_goc = _dt(goc).date()
    hom_nay = _dt(ts).date()
    if (hom_nay - ngay_goc).days < int(buoc.get("sau_ngay") or 0):
        return False
    if buoc.get("gio"):
        d = _dt(ts)
        if (d.hour, d.minute) < _hhmm(buoc["gio"], (0, 0)):
            return False
    return True


# ============================================================
# Bộ máy
# ============================================================
class MayGui:
    """`zalo`: đối tượng có ket_noi(), tra_so(), gui_chu(), gui_anh(), ket_ban() (bản thật ở cong_zalo.py, bản giả trong
    kiểm thử). `hop_thu`: da_tra_loi(conn_id, uid, sau_luc) và da_tung_chat(conn_id, uid). `bao(chu)`: báo anh."""

    def __init__(self, kho: Kho, zalo, hop_thu, bao: Callable[[str], None], vault_root: str = "",
                 gio: Callable[[], float] = time.time, ngau_nhien: Optional[random.Random] = None):
        self.kho, self.zalo, self.hop_thu, self.bao = kho, zalo, hop_thu, bao
        self.vault_root = vault_root           # chuỗi, hoặc hàm trả thư mục não (trang web không gắn với não nào)
        self.gio = gio
        self.rd = ngau_nhien or random.Random()
        self._quet_cuoi = 0.0

    def _ghi(self, *a, **kw) -> None:
        kw.setdefault("luc", self.gio())
        self.kho.ghi(*a, **kw)

    # ---------------- nhịp ----------------
    async def mot_nhip(self) -> str:
        cd = self.kho.cai_dat()
        if int(cd.get("dung_tat_ca") or 0):
            return "dung_tat_ca"
        bay_gio = self.gio()
        ly_do = ngoai_gio(bay_gio, cd)
        if ly_do:
            return ly_do
        chay = self.kho.ds_chien_dich(["chay"])
        if not chay:
            return "khong_co_chien_dich"
        ket_noi = {c["id"]: c for c in (self.zalo.ket_noi() or [])}
        if bay_gio - self._quet_cuoi >= QUET_TRA_LOI_GIAY:
            self._quet_cuoi = bay_gio
            self.quet_tra_loi(self.kho.ds_chien_dich(["chay", "tam_dung", "xong"]))
        lam = []
        thu_tu_tk: List[str] = []
        for c in sorted(chay, key=lambda x: x["id"]):
            for t in c["tai_khoan"]:
                if t not in thu_tu_tk:
                    thu_tu_tk.append(t)
        for tid in thu_tu_tk:
            conn = ket_noi.get(tid)
            if not conn:
                continue
            tk = self.kho.dam_bao_tai_khoan(tid, conn.get("label") or tid)
            if int(tk.get("dung") or 0):
                continue
            cua_tk = [c for c in sorted(chay, key=lambda x: x["id"]) if tid in c["tai_khoan"]]
            r = await self._nhip_tai_khoan(tk, conn, cua_tk, cd, bay_gio)
            if r:
                lam.append(r)
        self._kiem_xong(chay)
        return "; ".join(lam) or "cho"

    async def _nhip_tai_khoan(self, tk: dict, conn: dict, ds_cd: List[dict], cd: dict, bay_gio: float) -> str:
        tid = tk["conn_id"]
        for c in ds_cd:
            self._dung_bo_nho(c, tid, bay_gio)
        hom_nay = dau_ngay(bay_gio)
        if bay_gio >= float(tk["gui_tiep"] or 0) and bay_gio >= float(tk["nghi_gui_den"] or 0):
            if self.kho.dem_trong_ngay(tid, "gui", hom_nay) < int(tk["tran_gui"]):
                viec = self._chon_viec_gui(tid, ds_cd, bay_gio)
                if viec:
                    return await self._gui(tk, conn, *viec, cd=cd, bay_gio=bay_gio)
        if bay_gio >= float(tk["nghi_tra_den"] or 0) \
                and bay_gio - float(tk["tra_cuoi"] or 0) >= int(cd.get("cach_tra_phut") or 90) * 60:
            con_lai = int(tk["tran_tra"]) - self.kho.dem_trong_ngay(tid, "tra", hom_nay)
            lo = min(int(cd.get("lo_tra") or 5), con_lai, 20)
            if lo > 0:
                for c in ds_cd:
                    cho = self.kho.cho_tra(c["id"], lo)
                    if cho:
                        return await self._tra(tk, conn, c, cho, cd, bay_gio)
        return ""

    # ---------------- chọn việc ----------------
    def _chon_viec_gui(self, tid: str, ds_cd: List[dict], bay_gio: float):
        """(chiến dịch, khách, chỉ số bước) tới hẹn đầu tiên, hoặc None."""
        for c in ds_cd:
            buoc = c["buoc"]
            if not buoc:
                continue
            for k in self.kho.ung_vien_gui(c["id"], tid):
                i = int(k["da_gui"] or 0)
                if i >= len(buoc):
                    self.kho.sua_khach(k["id"], trang_thai="xong")
                    continue
                if not toi_hen(k, buoc[i], bay_gio):
                    continue
                if i == 0 and k["uid"] and k["uid"] == self._uid_minh(tid):
                    self.kho.sua_khach(k["id"], trang_thai="bo", ly_do="Chính tài khoản gửi, không tự nhắn cho mình")
                    continue
                if (i == 0 and k["uid"] and int(c.get("kiem_cu") or 0) and not int(k.get("bo_kiem_cu") or 0)
                        and self.hop_thu.da_tung_chat(tid, k["uid"])):
                    self.kho.sua_khach(k["id"], trang_thai="cho_anh",
                                       ly_do="Đã từng nhắn với tài khoản này từ trước, anh xem trước khi gửi")
                    continue
                if i > 0 and self.hop_thu.da_tra_loi(tid, k["uid"], float(k["gui_dau"] or 0)):
                    self.kho.sua_khach(k["id"], trang_thai="tra_loi", ly_do="Khách đã trả lời, dừng chuỗi")
                    continue
                return c, k, i
        return None

    def _uid_minh(self, tid: str) -> str:
        f = getattr(self.zalo, "uid_minh", None)
        try:
            return str(f(tid) or "") if f else ""
        except Exception:  # noqa: BLE001
            return ""

    def _dung_bo_nho(self, c: dict, tid: str, bay_gio: float) -> None:
        """Khách chờ tra mà số đã tra rồi (với tài khoản này, trong 90 ngày): dùng lại, khỏi hỏi Zalo."""
        cho = self.kho.cho_tra(c["id"], 200)
        if not cho:
            return
        biet = self.kho.so_da_tra(tid, [k["sdt"] for k in cho if k["sdt"]])
        for k in cho:
            r = biet.get(k["sdt"])
            if not r or bay_gio - float(r["luc"]) > HAN_BO_NHO_SO:
                continue
            self._ket_luan_tra(c, k, tid, r["uid"], r["ten"])

    def _ket_luan_tra(self, c: dict, k: dict, tid: str, uid: str, ten: str) -> None:
        if not uid:
            self.kho.sua_khach(k["id"], trang_thai="khong_zalo", conn_id=tid, ly_do="Số không có Zalo")
            return
        if int(c.get("kiem_cu") or 0) and not int(k.get("bo_kiem_cu") or 0) and self.hop_thu.da_tung_chat(tid, uid):
            self.kho.sua_khach(k["id"], uid=uid, conn_id=tid, zalo_ten=ten, trang_thai="cho_anh",
                               ly_do="Đã từng nhắn với tài khoản này từ trước, anh xem trước khi gửi")
            return
        self.kho.sua_khach(k["id"], uid=uid, conn_id=tid, zalo_ten=ten, trang_thai="cho_gui", ly_do="")

    # ---------------- tra số ----------------
    async def _tra(self, tk: dict, conn: dict, c: dict, ds: List[dict], cd: dict, bay_gio: float) -> str:
        tid = tk["conn_id"]
        so = [k["sdt"] for k in ds]
        ok, kq, err, het_gio = await self.zalo.tra_so(conn, so)
        self.kho.sua_tai_khoan(tid, tra_cuoi=bay_gio)
        if ok:
            theo_duoi = {str(p)[-9:]: u for p, u in (kq or {}).items()}
            for k in ds:
                u = theo_duoi.get(k["sdt"][-9:]) or {}
                uid, ten = str(u.get("uid") or ""), str(u.get("ten") or "")
                self.kho.ghi_so(tid, k["sdt"], uid, ten)
                self._ket_luan_tra(c, k, tid, uid, ten)
            self._ghi("tra", tid, c["id"], so=len(so), chi_tiet=f"{len(theo_duoi)}/{len(so)} số có Zalo")
            self.kho.sua_tai_khoan(tid, loi_lien_tiep=0)
            return f"tra {len(so)} số ({tk['ten']})"
        loai = loai_loi(err, het_gio)
        self._ghi("tra", tid, c["id"], ok=False, so=len(so), chi_tiet=f"[{loai}] {err}")
        self._xu_ly_loi_tai_khoan(tk, loai, err, "tra", cd, bay_gio)
        return f"tra lỗi {loai} ({tk['ten']})"

    # ---------------- gửi ----------------
    def _duong_anh(self, ds: List[str]) -> Tuple[List[str], List[str]]:
        tot, thieu = [], []
        vr = self.vault_root() if callable(self.vault_root) else self.vault_root
        goc = Path(str(vr)) if vr else None
        for a in ds or []:
            p = Path(a)
            if not p.is_absolute() and goc is not None:
                p = goc / a
            try:
                p = p.resolve()
                if goc is not None and goc.resolve() not in p.parents:
                    thieu.append(a)
                    continue
            except OSError:
                thieu.append(a)
                continue
            if p.suffix.lower() in ANH_HOP_LE and p.is_file():
                tot.append(str(p))
            else:
                thieu.append(a)
        return tot, thieu

    async def _gui(self, tk: dict, conn: dict, c: dict, k: dict, i: int, cd: dict, bay_gio: float) -> str:
        tid, uid = tk["conn_id"], k["uid"]
        buoc = c["buoc"][i]
        chu = dien(buoc["noi_dung"], k)
        anh, thieu = self._duong_anh(buoc.get("anh") or [])
        if thieu:
            # Thiếu ảnh mà vẫn gửi chữ là gửi lệch nội dung đã duyệt: dừng chiến dịch, báo anh.
            self.kho.sua_chien_dich(c["id"], trang_thai="tam_dung")
            self.bao(f"Friday Zalo Auto: chiến dịch \"{c['ten']}\" tạm dừng vì không thấy ảnh của bước {i + 1}: "
                     + ", ".join(thieu[:3]))
            return f"dung {c['ten']}: thieu anh"
        # Đặt lịch tin kế TRƯỚC khi gửi: lỗi giữa chừng cũng không làm tài khoản gửi dồn.
        cach = self.rd.uniform(float(cd.get("cach_tin_min") or 90), float(cd.get("cach_tin_max") or 180))
        self.kho.sua_tai_khoan(tid, gui_tiep=bay_gio + max(30.0, cach))
        ok, msg_id, err, het_gio = await self.zalo.gui_chu(conn, uid, chu)
        if not ok:
            loai = loai_loi(err, het_gio)
            self._ghi("gui", tid, c["id"], k["id"], i, ok=False, chi_tiet=f"[{loai}] {err}")
            if loai == "khong_ro":
                self.kho.sua_khach(k["id"], trang_thai="cho_anh", ly_do=LY_DO_HET_GIO)
            elif loai == "chan_la":
                self.kho.sua_khach(k["id"], trang_thai="chan_la", ly_do=str(err)[:300])
            elif loai == "tu_choi":
                self.kho.sua_khach(k["id"], trang_thai="tu_choi", ly_do=str(err)[:300])
            elif loai == "khac":
                # Lỗi lạ thường do máy, mạng hay Zalo chứ không do khách: giữ khách lại (xếp xuống cuối hàng),
                # chỉ thôi gửi khách đó khi cùng một bước hỏng 3 lần.
                n_loi = self.kho.so_lan_loi_gui(k["id"], i)
                if n_loi >= LOI_KHAC_MOT_KHACH:
                    self.kho.sua_khach(k["id"], trang_thai="loi", ly_do=f"Gửi hỏng {n_loi} lần: {str(err)[:250]}")
                else:
                    self.kho.sua_khach(k["id"], ly_do=f"Gửi hỏng lần {n_loi}/{LOI_KHAC_MOT_KHACH}, máy thử lại sau: "
                                                      f"{str(err)[:200]}")
            self._xu_ly_loi_tai_khoan(tk, loai, err, "gui", cd, bay_gio)
            return f"gui lỗi {loai} ({tk['ten']})"
        so_anh_toi = 0
        loi_anh = ""
        if anh:
            ok_a, err_a, het_gio_a = await self.zalo.gui_anh(conn, uid, anh)
            if ok_a:
                so_anh_toi = len(anh)
            else:
                loi_anh = ("[không rõ] " if het_gio_a else "") + str(err_a)[:300]
        da_gui = i + 1
        het = da_gui >= len(c["buoc"])
        self.kho.sua_khach(k["id"], da_gui=da_gui, gui_dau=float(k["gui_dau"] or 0) or bay_gio, gui_cuoi=bay_gio,
                           trang_thai="xong" if het else "dang_cham",
                           ly_do=("Ảnh chưa tới: " + loi_anh) if loi_anh else "")
        self._ghi("gui", tid, c["id"], k["id"], i, chi_tiet=chu[:500] + (f" (+{so_anh_toi} ảnh)" if anh else ""),
                     message_id=msg_id)
        if loi_anh:
            self._ghi("anh", tid, c["id"], k["id"], i, ok=False, chi_tiet=loi_anh)
        self.kho.sua_tai_khoan(tid, loi_lien_tiep=0)
        if i == 0 and int(c.get("ket_ban") or 0):
            await self._ket_ban(tk, conn, c, k, bay_gio, cd)
        return f"gui buoc {da_gui} cho khach {k['id']} ({tk['ten']})"

    async def _ket_ban(self, tk: dict, conn: dict, c: dict, k: dict, bay_gio: float, cd: dict) -> None:
        tid = tk["conn_id"]
        if bay_gio < float(self.kho.tai_khoan(tid).get("nghi_kb_den") or 0):
            return
        ok, err, het_gio = await self.zalo.ket_ban(conn, k["uid"], (c.get("loi_moi") or "")[:150])
        if ok:
            self.kho.sua_khach(k["id"], ket_ban="da_gui_loi_moi")
            self._ghi("ket_ban", tid, c["id"], k["id"])
            return
        loai = loai_loi(err, het_gio)
        self.kho.sua_khach(k["id"], ket_ban=f"loi: {str(err)[:200]}")
        self._ghi("ket_ban", tid, c["id"], k["id"], ok=False, chi_tiet=f"[{loai}] {err}")
        if loai in ("gioi_han", "khoa"):
            # Lời mời kết bạn quá giới hạn: ngừng kết bạn tới mai, vẫn gửi tin (luật anh duyệt 16/12/2026).
            self.kho.sua_tai_khoan(tid, nghi_kb_den=sang_mai(bay_gio, cd.get("gio_bat_dau") or "08:00"))
            self.bao(f"Friday Zalo Auto: tài khoản {tk['ten']} ngừng gửi lời mời kết bạn tới sáng mai (Zalo báo: "
                     f"{str(err)[:200]}). Tin nhắn vẫn gửi bình thường.")

    # ---------------- lỗi của tài khoản ----------------
    def _xu_ly_loi_tai_khoan(self, tk: dict, loai: str, err: Any, viec: str, cd: dict, bay_gio: float) -> None:
        tid, ten = tk["conn_id"], tk["ten"]
        if loai in ("chan_la", "tu_choi", "khong_ro"):
            return
        if loai == "khoa":
            self.kho.sua_tai_khoan(tid, dung=1, ly_do=f"Zalo báo hạn chế hoặc khoá: {str(err)[:200]}")
            self.bao(f"Friday Zalo Auto: DỪNG HẲN tài khoản {ten}. Zalo báo: {str(err)[:300]}. "
                     "Máy không gửi, không tra gì ở tài khoản này cho tới khi anh bật lại trên trang Friday Zalo Auto.")
            return
        if loai == "gioi_han":
            den = sang_mai(bay_gio, cd.get("gio_bat_dau") or "08:00")
            if viec == "tra":
                self.kho.sua_tai_khoan(tid, nghi_tra_den=den, ly_do=f"Zalo chặn tra số: {str(err)[:200]}")
                self.bao(f"Friday Zalo Auto: tài khoản {ten} bị Zalo chặn tra số, nghỉ tra tới sáng mai. "
                         "Khách đã tra xong vẫn được gửi tin.")
            else:
                self.kho.sua_tai_khoan(tid, nghi_gui_den=den, nghi_tra_den=den,
                                       ly_do=f"Zalo báo gửi quá nhiều: {str(err)[:200]}")
                self.bao(f"Friday Zalo Auto: tài khoản {ten} nghỉ gửi tới sáng mai. Zalo báo: {str(err)[:300]}")
            return
        if loai == "phien":
            den = bay_gio + 1800
            self.kho.sua_tai_khoan(tid, nghi_gui_den=den, nghi_tra_den=den, ly_do=f"Phiên Zalo lỗi: {str(err)[:200]}")
            self.bao(f"Friday Zalo Auto: phiên Zalo của tài khoản {ten} có vấn đề ({str(err)[:200]}). "
                     "Máy nghỉ 30 phút rồi thử lại; anh xem trang Kết nối nếu cần đăng nhập lại.")
            return
        if viec == "gui" and self.kho.loi_khac_lien_tiep(tid) >= LOI_KHAC_DUNG_TAI_KHOAN:
            self.kho.sua_tai_khoan(tid, dung=1, loi_lien_tiep=0,
                                   ly_do=f"{LOI_KHAC_DUNG_TAI_KHOAN} lần gửi liền nhau đều lỗi: {str(err)[:200]}")
            self.bao(f"Friday Zalo Auto: DỪNG tài khoản {ten} vì {LOI_KHAC_DUNG_TAI_KHOAN} lần gửi liền nhau đều lỗi "
                     f"({str(err)[:200]}). Có thể máy FRIDAY hay phiên Zalo đang hỏng. Khách chưa bị bỏ; anh xem lại "
                     "rồi bấm Bật lại trên trang Friday Zalo Auto.")
            return
        n = int(self.kho.tai_khoan(tid).get("loi_lien_tiep") or 0) + 1
        self.kho.sua_tai_khoan(tid, loi_lien_tiep=n)
        if n >= LOI_KHAC_TOI_DA:
            den = bay_gio + NGHI_LOI_KHAC_GIAY
            self.kho.sua_tai_khoan(tid, nghi_gui_den=den, nghi_tra_den=den, loi_lien_tiep=0,
                                   ly_do=f"{n} lỗi liên tiếp: {str(err)[:200]}")
            self.bao(f"Friday Zalo Auto: tài khoản {ten} gặp {n} lỗi liên tiếp, nghỉ 2 tiếng. Lỗi cuối: {str(err)[:300]}")

    # ---------------- trả lời, kết thúc ----------------
    def quet_tra_loi(self, chay: List[dict]) -> int:
        """Khách đã nhận tin mà nhắn lại thì đánh dấu "đã trả lời" (dừng chuỗi, báo cáo đúng)."""
        n = 0
        for c in chay:
            for tt in ("dang_cham", "xong"):
                for k in self.kho.ds_khach(c["id"], tt, gioi_han=2000):
                    if k["uid"] and float(k["gui_dau"] or 0) and \
                            self.hop_thu.da_tra_loi(k["conn_id"], k["uid"], float(k["gui_dau"])):
                        self.kho.sua_khach(k["id"], trang_thai="tra_loi", ly_do="Khách đã trả lời")
                        n += 1
        return n

    def _kiem_xong(self, chay: List[dict]) -> None:
        for c in chay:
            dem = self.kho.dem_khach(c["id"])
            if dem and not any(dem.get(t) for t in ("cho_tra", "cho_gui", "dang_cham")):
                self.kho.sua_chien_dich(c["id"], trang_thai="xong")
                self.bao(f"Friday Zalo Auto: chiến dịch \"{c['ten']}\" đã chạy xong. "
                         + ", ".join(f"{v} {k}" for k, v in sorted(dem.items())))


assert set(KET_THUC) >= {"xong", "tra_loi"}
