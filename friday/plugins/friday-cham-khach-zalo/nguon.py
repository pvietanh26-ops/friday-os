"""Nguồn khách cho chiến dịch và bước xem trước.

Phương án A: tệp Excel/CSV (cần tra số ra Zalo).
Phương án B: không cần tra số (Zalo không chặn kiểu tra số):
  - thành viên một nhóm Zalo mà tài khoản đang ở trong;
  - khách đã từng nhắn riêng với tài khoản (có trong Hộp thư FRIDAY);
  - người đang gửi lời mời kết bạn cho tài khoản (khách quét mã QR, tự tìm).

Bản xem trước được cất tạm trong thư mục dữ liệu plugin (`nhap/<mã>.json`, giữ 2 ngày). Anh xem, sửa lời, rồi mới tạo
chiến dịch; tạo xong vẫn là NHÁP, phải bấm "Duyệt và chạy" thì máy mới gửi.
"""
from __future__ import annotations

import json
import re
import secrets
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .doc_tep import doan_xung_ho, dung_danh_sach, doc_tep
from .kho import LY_DO_HET_GIO, Kho, LoiKho

GIU_NHAP_GIAY = 2 * 86400
_MA_RE = re.compile(r"^[a-f0-9]{24}$")


def _thu_muc(data_dir) -> Path:
    d = Path(data_dir) / "nhap"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _don_cu(data_dir) -> None:
    for f in _thu_muc(data_dir).glob("*.json"):
        try:
            if time.time() - f.stat().st_mtime > GIU_NHAP_GIAY:
                f.unlink()
        except OSError:
            pass


def cat_nhap(data_dir, ban: dict) -> str:
    _don_cu(data_dir)
    ma = secrets.token_hex(12)
    (_thu_muc(data_dir) / f"{ma}.json").write_text(json.dumps(ban, ensure_ascii=False), encoding="utf-8")
    return ma


def lay_nhap(data_dir, ma: str) -> dict:
    if not _MA_RE.match(str(ma or "")):
        raise LoiKho("Mã bản xem trước không hợp lệ.")
    f = _thu_muc(data_dir) / f"{ma}.json"
    if not f.exists():
        raise LoiKho("Bản xem trước đã hết hạn. Tải danh sách lên lại.")
    return json.loads(f.read_text(encoding="utf-8"))


def bo_nhap(data_dir, ma: str) -> None:
    try:
        (_thu_muc(data_dir) / f"{ma}.json").unlink()
    except OSError:
        pass


# ============================================================
# Khách đã liên hệ ở nơi khác
# ============================================================
def so_trong_hang_doi_cu(vault_root: str) -> Dict[str, str]:
    """Số điện thoại đã nằm trong hàng đợi của các chiến dịch cũ do AI chạy (`.../chien-dich-*/hang-doi.json` trong não).
    Bất kể trạng thái: khách đã ở hàng đợi cũ thì để luồng cũ lo, tránh hai nơi cùng nhắn một người."""
    ra: Dict[str, str] = {}
    if not vault_root:
        return ra
    goc = Path(vault_root)
    for f in list(goc.glob("*/chien-dich-*/hang-doi.json")) + list(goc.glob("chien-dich-*/hang-doi.json")):
        try:
            ds = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for x in ds if isinstance(ds, list) else []:
            so = re.sub(r"\D", "", str((x or {}).get("sdt") or ""))
            if len(so) >= 9:
                ra.setdefault("0" + so[-9:], f.parent.name)
    return ra


def uid_da_lien_he(kho: Kho, conn_id: str, uids: Iterable[str]) -> Dict[str, str]:
    uids = [u for u in uids if u]
    ra: Dict[str, str] = {}
    for i in range(0, len(uids), 500):
        phan = uids[i:i + 500]
        for r in kho._nhieu(
                "SELECT k.uid, c.ten FROM khach k JOIN chien_dich c ON c.id=k.cd_id WHERE k.conn_id=? AND k.uid IN (%s) "
                "AND c.trang_thai != 'huy' AND (k.da_gui > 0 OR k.trang_thai NOT IN ('cho_tra', 'cho_gui', 'bo'))"
                % ",".join("?" * len(phan)), [conn_id] + phan):
            ra.setdefault(r["uid"], r["ten"])
    return ra


# ============================================================
# Xem trước
# ============================================================
def xem_truoc_tep(kho: Kho, vault_root: str, ten_tep: str, du_lieu: bytes) -> dict:
    hang = doc_tep(ten_tep, du_lieu)
    ds = dung_danh_sach(hang)
    cu = so_trong_hang_doi_cu(vault_root)
    da = kho.da_lien_he([k["sdt"] for k in ds["khach"]])
    moi, bo = [], []
    for k in ds["khach"]:
        if k["sdt"] in da:
            bo.append({**k, "ly_do": f"Đã liên hệ trong chiến dịch \"{da[k['sdt']]}\""})
        elif k["sdt"] in cu:
            bo.append({**k, "ly_do": f"Đã có trong hàng đợi cũ \"{cu[k['sdt']]}\""})
        else:
            moi.append(k)
    return {"nguon": "tep", "ten_nguon": ten_tep, "khach": moi, "bo": bo, "sai": ds["sai"],
            "trung_trong_tep": ds["trung_trong_tep"], "cot": ds["cot"], "tong_dong": max(0, len(hang) - 1)}


def xem_truoc_uid(kho: Kho, conn_id: str, nguon: str, ten_nguon: str, nguoi: List[dict], bo_kiem_cu: bool) -> dict:
    """Danh sách đã có uid (nguồn B). `nguoi`: [{uid, ten}]."""
    da = uid_da_lien_he(kho, conn_id, [n["uid"] for n in nguoi])
    moi, bo, co = [], [], set()
    for n in nguoi:
        uid = str(n.get("uid") or "")
        if not uid or uid in co:
            continue
        co.add(uid)
        xh, tg = doan_xung_ho(n.get("ten") or "")
        k = {"uid": uid, "conn_id": conn_id, "zalo_ten": str(n.get("ten") or ""), "ten": str(n.get("ten") or ""),
             "xung_ho": xh, "ten_goi": tg, "sdt": "", "trang_thai": "cho_gui", "bo_kiem_cu": int(bool(bo_kiem_cu))}
        if uid in da:
            bo.append({**k, "ly_do": f"Đã liên hệ trong chiến dịch \"{da[uid]}\""})
        else:
            moi.append(k)
    return {"nguon": nguon, "ten_nguon": ten_nguon, "conn_id": conn_id, "khach": moi, "bo": bo, "sai": [],
            "trung_trong_tep": 0, "cot": {}, "tong_dong": len(nguoi)}


def loc_nguoi(nguoi: List[dict], bo_uid: Iterable[str] = ()) -> List[dict]:
    bo = set(bo_uid)
    return [n for n in nguoi if n.get("uid") and n["uid"] not in bo]


# ============================================================
# Tạo chiến dịch từ bản xem trước
# ============================================================
def kiem_buoc(buoc: list) -> List[dict]:
    from .mau import LoiMau, kiem_mau
    if not isinstance(buoc, list) or not buoc:
        raise LoiKho("Chiến dịch cần ít nhất một bước tin.")
    if len(buoc) > 10:
        raise LoiKho("Tối đa 10 bước.")
    ra, truoc = [], -1
    for i, b in enumerate(buoc):
        b = b if isinstance(b, dict) else {}
        noi_dung = str(b.get("noi_dung") or "").strip()
        try:
            kiem_mau(noi_dung)
        except LoiMau as e:
            raise LoiKho(f"Bước {i + 1}: {e}")
        try:
            sau = int(b.get("sau_ngay") or 0)
        except (TypeError, ValueError):
            raise LoiKho(f"Bước {i + 1}: số ngày không hợp lệ.")
        if i == 0:
            sau = 0
        if sau < 0 or sau > 60 or (i > 0 and sau <= truoc):
            raise LoiKho(f"Bước {i + 1}: phải gửi sau bước trước ít nhất 1 ngày (tính từ ngày nhận tin đầu).")
        truoc = sau
        gio = str(b.get("gio") or "").strip()
        if gio and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", gio):
            raise LoiKho(f"Bước {i + 1}: giờ gửi viết dạng 19:00.")
        anh = [str(a).strip() for a in (b.get("anh") or []) if str(a).strip()]
        if len(anh) > 5:
            raise LoiKho(f"Bước {i + 1}: tối đa 5 ảnh.")
        for a in anh:
            if (".." in Path(a).parts or Path(a).is_absolute() or a.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", a)
                    or not re.search(r"\.(jpe?g|png|webp)$", a, re.I)):
                raise LoiKho(f"Bước {i + 1}: ảnh phải là tệp .jpg, .png hoặc .webp trong não, ghi đường dẫn tính từ "
                             f"thư mục não (ví dụ Thiên Phúc - PTM/anh/a.jpg): {a}")
        ra.append({"sau_ngay": sau, "gio": gio, "noi_dung": noi_dung, "anh": anh})
    return ra


def kiem_anh_ton_tai(vault_root: str, buoc: List[dict]) -> List[str]:
    """Ảnh không có, hoặc nằm ngoài thư mục não (kể cả qua liên kết): máy gửi cũng sẽ không gửi được."""
    thieu = []
    goc = Path(vault_root).resolve() if vault_root else None
    for b in buoc:
        for a in b["anh"]:
            try:
                p = (goc / a).resolve() if goc is not None and not Path(a).is_absolute() else None
            except OSError:
                p = None
            if p is None or goc not in p.parents or not p.is_file():
                thieu.append(a)
    return thieu


def mo_lai_khach(kho: Kho, khach_id: int, da_kiem_zalo: bool = False) -> dict:
    """Anh cho gửi một khách đang "chờ anh xem" mà máy chưa gửi tin nào.
    Khách mà lần gửi trước quá giờ chờ thì tin có thể đã tới: chỉ mở lại khi anh xác nhận đã xem Zalo."""
    k = kho.khach(int(khach_id))
    if k["trang_thai"] != "cho_anh" or int(k["da_gui"] or 0) > 0:
        raise LoiKho("Chỉ mở lại được khách đang chờ anh xem mà máy chưa gửi tin nào.")
    if str(k["ly_do"] or "").startswith(LY_DO_HET_GIO) and not da_kiem_zalo:
        raise LoiKho("Lần gửi trước quá giờ chờ nên có thể khách ĐÃ nhận tin. Anh mở Zalo của tài khoản gửi, xem cuộc "
                     "chat với khách này; chắc chắn tin chưa tới thì mới cho gửi lại.")
    return kho.sua_khach(k["id"], bo_kiem_cu=1, ly_do="Anh cho gửi",
                         trang_thai="cho_gui" if k["uid"] else "cho_tra")


def tao_tu_nhap(kho: Kho, ban: dict, ten: str, tai_khoan: List[str], ket_ban: bool, loi_moi: str, kiem_cu: bool,
                buoc: List[dict]) -> int:
    ten = re.sub(r"\s+", " ", str(ten or "")).strip()[:120]
    if not ten:
        raise LoiKho("Đặt tên chiến dịch.")
    if not tai_khoan:
        raise LoiKho("Chọn ít nhất một tài khoản Zalo gửi.")
    if ban.get("nguon") != "tep":
        tai_khoan = [ban["conn_id"]]          # nguồn B: uid chỉ dùng được với đúng tài khoản đã thấy người đó
    if len(str(loi_moi or "")) > 150:
        raise LoiKho("Lời nhắn kèm lời mời kết bạn tối đa 150 ký tự.")
    cd_id = kho.tao_chien_dich(ten, tai_khoan, ket_ban, str(loi_moi or "").strip(), kiem_cu, buoc,
                               ghi_chu=f"Nguồn: {ban.get('nguon')} {ban.get('ten_nguon') or ''}".strip())
    kho.them_khach(cd_id, ban.get("khach") or [], str(ban.get("nguon") or "tep"))
    return cd_id
