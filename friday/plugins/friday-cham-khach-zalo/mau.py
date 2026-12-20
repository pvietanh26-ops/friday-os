"""Điền mẫu tin cho từng khách.

Chỗ thay trong mẫu:
  {xung_ho}   anh / chị / cô / chú / bác / anh chị (đúng như ghi ở khách)
  {Xung_ho}   như trên, viết hoa chữ đầu
  {ten}       tên gọi (rỗng khi xưng "anh chị": "Chào {xung_ho} {ten} ạ" thành "Chào anh chị ạ")
  {ho_ten}    họ tên đầy đủ trong danh sách
  {rieng}     nội dung riêng của khách (cột "Nội dung" trong tệp), dùng khi mỗi khách một lời chào soạn sẵn

Sau khi thay: gộp khoảng trắng thừa và viết hoa chữ đầu câu, để "{xung_ho} đang tìm..." đứng đầu câu thành "Anh đang tìm...".
"""
from __future__ import annotations

import re

CHO_THAY = ("xung_ho", "Xung_ho", "ten", "ho_ten", "rieng")
_CHO = re.compile(r"\{([A-Za-z_]+)\}")


class LoiMau(Exception):
    pass


def kiem_mau(mau: str) -> None:
    """Báo lỗi nếu mẫu có chỗ thay lạ hoặc trống."""
    if not str(mau or "").strip():
        raise LoiMau("Nội dung tin đang trống.")
    la = sorted({m for m in _CHO.findall(mau) if m not in CHO_THAY})
    if la:
        raise LoiMau("Mẫu có chỗ thay không hiểu: " + ", ".join("{" + x + "}" for x in la)
                     + ". Chỉ dùng {xung_ho}, {Xung_ho}, {ten}, {ho_ten}, {rieng}.")
    if len(mau) > 2000:
        raise LoiMau("Tin dài quá 2000 ký tự.")


def _hoa_dau(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def dien(mau: str, khach: dict) -> str:
    xh = str(khach.get("xung_ho") or "anh chị").strip() or "anh chị"
    ten = "" if xh == "anh chị" else str(khach.get("ten_goi") or "").strip()
    gia_tri = {"xung_ho": xh, "Xung_ho": _hoa_dau(xh), "ten": ten,
               "ho_ten": str(khach.get("ten") or "").strip(), "rieng": str(khach.get("noi_dung_rieng") or "").strip()}
    s = _CHO.sub(lambda m: gia_tri.get(m.group(1), m.group(0)), str(mau or ""))
    dong = []
    for d in s.split("\n"):
        d = re.sub(r"[ \t]{2,}", " ", d).strip()
        d = re.sub(r"\s+([,.!?ạ])(?=\s|$)", r" \1", d)          # "anh chị  ạ" -> "anh chị ạ"
        d = re.sub(r"\s+([,.!?])", r"\1", d)                    # "Sơn ," -> "Sơn,"
        dong.append(d)
    s = "\n".join(dong).strip()
    s = re.sub(r"\n{3,}", "\n\n", s)
    # Viết hoa chữ đầu đoạn và chữ đầu câu.
    s = re.sub(r"(^|[.!?]\s+|\n)([a-zà-ỹđ])", lambda m: m.group(1) + m.group(2).upper(), s)
    return s
