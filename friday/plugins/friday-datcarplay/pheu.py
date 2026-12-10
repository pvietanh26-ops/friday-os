"""Tiến độ của một khách (tính từ dữ liệu, không lưu riêng), điều kiện "Cần nhắc USB", và dòng gợi ý cho AI soạn.

Thứ tự: Mới → Chờ VIN (đã có xe + năm) → Chờ USB (đã có VIN) → Chờ cài (USB sẵn) → Đã cài → Đã thu tiền.
"""
from __future__ import annotations

from typing import Optional

from .kho import DONG_XE

GIAI_DOAN = {
    "moi": "Mới",
    "cho_vin": "Chờ VIN",
    "cho_usb": "Chờ USB",
    "cho_cai": "Chờ cài",
    "da_cai": "Đã cài, chưa thu",
    "da_thu": "Đã thu tiền",
    "that_bai": "Không cài được",
}


def giai_doan(k: dict) -> str:
    if k.get("ket_qua") == "that_bai":
        return "that_bai"
    if k.get("da_thu"):
        return "da_thu"
    if k.get("ket_qua") == "da_cai":
        return "da_cai"
    if k.get("vin"):
        return "cho_cai" if k.get("usb") == "san_sang" else "cho_usb"
    if k.get("dong_xe") and k.get("nam_xe"):
        return "cho_vin"
    return "moi"


def du_thong_tin(k: dict) -> bool:
    """Đủ 4 thông tin để xin mã: tên, số điện thoại, VIN, đời xe (dòng xe + năm)."""
    return bool(str(k.get("ten") or "").strip() and k.get("sdt") and k.get("vin") and k.get("dong_xe") and k.get("nam_xe"))


def can_nhac_usb(k: dict, lan_cuoi_ai_nhan: float, now: float, cd: dict) -> bool:
    """Đã có VIN, USB chưa sẵn, chưa cài; cả hai bên im quá `nhac_sau_gio`; lần nhắc trước cách quá `nhac_cach_ngay`."""
    if giai_doan(k) != "cho_usb":
        return False
    if now - float(lan_cuoi_ai_nhan or 0) < float(cd.get("nhac_sau_gio") or 24) * 3600:
        return False
    lan = k.get("lan_nhac_cuoi")
    return not lan or now - float(lan) >= float(cd.get("nhac_cach_ngay") or 2) * 86400


def dong_goi_y(k: Optional[dict], khach_lan_tan: bool, co_link_nhom: bool) -> str:
    """Một dòng (dưới 300 ký tự) cho AI biết khách đang ở đâu và bước kế tiếp. Chỉ ghép từ giá trị đã kiểm:
    không chép chữ khách gõ vào đây (chữ khách đã có trong lượt chat)."""
    k = k or {}
    xe = k.get("dong_xe") if k.get("dong_xe") in DONG_XE else ""
    nam = k.get("nam_xe") if isinstance(k.get("nam_xe"), int) and 2000 <= k["nam_xe"] <= 2030 else None
    gd = giai_doan(k)
    phan = ["Hồ sơ khách DatCarPlay:"]
    phan.append(f"xe {xe}" if xe else "chưa rõ dòng xe")
    phan.append(f"năm {nam}" if nam else "chưa rõ năm")
    phan.append("đã có VIN" if k.get("vin") else "chưa có VIN")
    phan.append({"chua": "chưa có USB", "dang_tim": "khách đang tìm USB", "san_sang": "USB đã sẵn"}.get(k.get("usb") or "chua",
                                                                                                         "chưa có USB"))
    phan.append("đã có số điện thoại" if k.get("sdt") else "chưa có số điện thoại")
    phan.append(f"tiến độ: {GIAI_DOAN[gd]}.")
    buoc = {
        "moi": "Bước kế: hỏi dòng xe và năm sản xuất.",
        "cho_vin": "Bước kế: xin khách mã VIN của xe.",
        "cho_usb": "Bước kế: nhắc khách chuẩn bị USB FAT32 dưới 64GB.",
        "cho_cai": "Bước kế: hẹn khách cài.",
        "da_cai": "Khách đã cài: hỏi thăm trải nghiệm.",
        "da_thu": "Khách đã xong: hỏi thăm, cảm ơn.",
        "that_bai": "Ca này không cài được: không hứa hẹn, để anh Đạt xử lý.",
    }[gd]
    if gd in ("cho_usb", "cho_cai") and not k.get("sdt"):
        buoc = "Bước kế: xin số điện thoại của khách để bên em liên hệ khi cài."
    elif gd in ("cho_usb", "cho_cai") and k.get("ma"):
        buoc = "Mã kích hoạt cho xe này đã được cấp. " + buoc
    phan.append(buoc)
    if khach_lan_tan and gd in ("moi", "cho_vin", "cho_usb"):
        phan.append("Khách đang lăn tăn: mời xem video, ảnh feedback" + (" hoặc vào nhóm Zalo hỗ trợ." if co_link_nhom else "."))
    s = " ".join(phan)
    return s[:300]
