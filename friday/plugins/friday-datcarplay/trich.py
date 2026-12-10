"""Tách thông tin từ tin nhắn BẰNG MÃ (không gọi AI): VIN, dòng xe, năm xe, khách báo đã có USB, khách lăn tăn,
và mã anh Đạt gửi anh Luyện.

Thận trọng là chính: chỉ điền khi chắc. Ô máy điền có dấu "tự điền" trên trang, anh Đạt sửa được, và sửa tay rồi
thì máy không ghi đè.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Optional

# VIN: 17 ký tự, không có I, O, Q.
_VIN = re.compile(r"(?<![A-Z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])")
_VIN_DU = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")


def chuan_hoa(text: str) -> str:
    return unicodedata.normalize("NFC", str(text or ""))


def _hop_le_vin(s: str) -> bool:
    # Có cả chữ lẫn số: chặn chuỗi toàn số (số tài khoản, mã đơn) và chuỗi toàn chữ.
    return bool(_VIN_DU.match(s)) and sum(c.isdigit() for c in s) >= 3 and sum(c.isalpha() for c in s) >= 2


def tim_vin(text: str) -> str:
    """VIN đầu tiên trong tin, hoặc "". Nhận cả khi khách gõ cách hay gạch giữa (cả dòng ghép lại đúng 17 ký tự)."""
    up = chuan_hoa(text).upper()
    for m in _VIN.finditer(up):
        if _hop_le_vin(m.group(0)):
            return m.group(0)
    # Khách gõ tách đoạn ("JM7 BN32 7101 234567", "JM7-BN327-..."): ghép các cụm chữ-số liền kề trên cùng dòng.
    for dong in up.splitlines():
        cum = [re.sub(r"[\-.]", "", c) for c in re.findall(r"[A-Z0-9][A-Z0-9\-.]*", dong)]
        for i in range(len(cum)):
            gop = ""
            for j in range(i, min(len(cum), i + 6)):
                gop += cum[j]
                if len(gop) >= 17:
                    break
            if _hop_le_vin(gop):
                return gop
    return ""


_DONG = [
    (re.compile(r"\bcx[\s\-]?([34589])\b", re.I), lambda m: f"CX-{m.group(1)}"),
    (re.compile(r"\b(?:mx[\s\-]?5|miata)\b", re.I), lambda m: "MX-5"),
    (re.compile(r"\bmazda[\s\-]?([236])\b", re.I), lambda m: f"Mazda {m.group(1)}"),
    (re.compile(r"\bmaz[\s\-]?([236])\b", re.I), lambda m: f"Mazda {m.group(1)}"),
]


def tim_dong_xe(text: str) -> str:
    """Dòng xe nếu tin nhắc đúng MỘT dòng, ngược lại "" (nhắc hai dòng là đang so sánh, không đoán)."""
    t = chuan_hoa(text)
    thay = set()
    for rx, ra in _DONG:
        for m in rx.finditer(t):
            thay.add(ra(m))
    return thay.pop() if len(thay) == 1 else ""


_NAM = re.compile(r"(?<!\d)(20[01]\d|202[0-6])(?!\d)")


def tim_nam(text: str) -> Optional[int]:
    """Năm xe 2000-2026 nếu tin có đúng MỘT năm. Bỏ qua số dính vào VIN hay số điện thoại (đã chặn bằng ranh giới số)."""
    t = chuan_hoa(text)
    t = _VIN.sub(" ", t.upper())
    ds = {int(x) for x in _NAM.findall(t)}
    return ds.pop() if len(ds) == 1 else None


_PHU_DINH = re.compile(r"\b(chưa|chua|ko|k|không|khong|hông|hong|đéo|chẳng|chang|hết|het)\b", re.I)
_CO_USB = re.compile(r"\b(có|co|đã|da|rồi|roi|sẵn|san|mua|format|chuẩn bị|chuan bi|xong)\b", re.I)


def tim_usb(text: str) -> str:
    """"san_sang" khi khách báo đã có USB, "dang_tim" khi khách nói đang đi mua/tìm, "" khi không rõ."""
    t = chuan_hoa(text).lower()
    if "usb" not in t:
        return ""
    if re.search(r"(đang|dang)\s+(tìm|tim|mua|kiếm|kiem)|(đi|di)\s+(mua|tìm|tim)|mai\s+(mua|tìm)", t):
        return "dang_tim"
    if _PHU_DINH.search(t):
        return ""
    return "san_sang" if _CO_USB.search(t) else ""


_LAN_TAN = re.compile(
    r"(an toàn|an toan|có sao|co sao|bảo hành|bao hanh|lỗi|hỏng|hong xe|sợ|liệu có|lieu co|có chắc|co chac|"
    r"uy tín|uy tin|mất zin|mat zin|có ổn|co on|lừa|lua dao|rủi ro|rui ro|để suy nghĩ|de suy nghi|để em xem|"
    r"chưa tin|chua tin|feedback|review|ai cài chưa|ai cai chua)", re.I)


def lan_tan(text: str) -> bool:
    return bool(_LAN_TAN.search(chuan_hoa(text)))


_SDT = re.compile(r"(?<![\d+])(?:\+?84|0)(?:[\s.\-]?\d){9}(?!\d)")


def tim_sdt(text: str) -> str:
    """Số di động Việt Nam đầu tiên trong tin (0xxxxxxxxx, đầu 03/05/07/08/09), hoặc "". Chấp nhận +84, dấu cách, chấm, gạch."""
    t = chuan_hoa(text)
    for m in _SDT.finditer(t):
        so = re.sub(r"[\s.\-+]", "", m.group(0))
        if so.startswith("84"):
            so = "0" + so[2:]
        if re.match(r"^0[35789]\d{8}$", so):
            return so
    return ""


def doc_tin_khach(text: str) -> Dict[str, object]:
    """Những gì đọc được từ MỘT tin khách: {dong_xe, nam_xe, vin, usb}, chỉ gồm khoá tìm thấy."""
    ra: Dict[str, object] = {}
    vin = tim_vin(text)
    if vin:
        ra["vin"] = vin
    d = tim_dong_xe(text)
    if d:
        ra["dong_xe"] = d
    n = tim_nam(text)
    if n:
        ra["nam_xe"] = n
    u = tim_usb(text)
    if u:
        ra["usb"] = u
    so = tim_sdt(text)
    if so:
        ra["sdt"] = so
    return ra


# ---------- mã gửi anh Luyện ----------
# Danh sách kiểu có sẵn (không cho gõ biểu thức tự do: biểu thức xấu có thể treo máy chủ).
KIEU_MA = {
    "vin": "Mã VIN 17 ký tự",
    "chu_so_8_20": "Chuỗi chữ và số liền nhau, 8-20 ký tự, có cả chữ lẫn số",
    "dong_rieng": "Mỗi dòng là một mã (một chuỗi liền, 6-40 ký tự, có số)",
}
_CHU_SO = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{8,20}(?![A-Za-z0-9])")
_DONG_MA = re.compile(r"^[A-Za-z0-9\-_.]{6,40}$")


def tach_ma(text: str, kieu: str) -> List[str]:
    """Các mã (viết hoa, không trùng, giữ thứ tự) trong một tin theo kiểu đã chọn."""
    t = chuan_hoa(text)
    ra: List[str] = []
    if kieu == "vin":
        up = t.upper()
        ra = [m.group(0) for m in _VIN.finditer(up) if _hop_le_vin(m.group(0))]
        if not ra:
            v = tim_vin(t)
            ra = [v] if v else []
    elif kieu == "chu_so_8_20":
        ra = [m.group(0).upper() for m in _CHU_SO.finditer(t)
              if any(c.isdigit() for c in m.group(0)) and any(c.isalpha() for c in m.group(0))]
    elif kieu == "dong_rieng":
        for dong in t.splitlines():
            s = dong.strip()
            if _DONG_MA.match(s) and any(c.isdigit() for c in s):
                ra.append(s.upper())
    out, thay = [], set()
    for m in ra:
        if m not in thay:
            thay.add(m)
            out.append(m)
    return out
