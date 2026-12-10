"""Tách thông tin từ tin sales (nhắn ZaloBot hoặc gửi trong nhóm nhận mã) BẰNG MÃ, không gọi AI: tên khách, số điện thoại, VIN, dòng xe, đời xe; và mã kích hoạt trong tin bot trả.

Sales nhắn tự do, một tin hay nhiều tin, có nhãn hay không:
    Anh Hùng 0912345678
    VIN JM7BN327101234567
    Mazda 3 2016
Thận trọng là chính: chỉ lấy khi chắc. Thiếu gì bot hỏi lại phần đó; anh Đạt sửa được mọi ô trên trang CRM.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, Optional

# VIN: 17 ký tự, không có I, O, Q.
_VIN = re.compile(r"(?<![A-Z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Z0-9])")
_VIN_DU = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")


def chuan_hoa(text: str) -> str:
    return unicodedata.normalize("NFC", str(text or ""))


def hop_le_vin(s: str) -> bool:
    # Có cả chữ lẫn số: chặn chuỗi toàn số (số tài khoản, mã đơn) và chuỗi toàn chữ.
    s = str(s or "")
    return bool(_VIN_DU.match(s)) and sum(c.isdigit() for c in s) >= 3 and sum(c.isalpha() for c in s) >= 2


def tim_vin(text: str) -> str:
    """VIN đầu tiên trong tin, hoặc "". Nhận cả khi gõ cách hay gạch giữa (các cụm liền nhau ghép lại đúng 17 ký tự)."""
    up = chuan_hoa(text).upper()
    for m in _VIN.finditer(up):
        if hop_le_vin(m.group(0)):
            return m.group(0)
    # VIN gõ tách cụm ("JM7 BN327 101234567"): chỉ ghép những TỪ liền nhau toàn chữ số Latinh, không phải số điện
    # thoại, và mỗi cụm có chữ số (tên người không có số), trừ khi dòng có nhãn VIN / số khung. Không thì "khách Lan
    # 0901234567" thành VIN giả.
    for dong in up.splitlines():
        co_nhan = bool(re.search(r"(?<![A-Z0-9])(VIN|KHUNG|SỐ KHUNG|SO KHUNG)(?![A-Z0-9])", dong))
        tu = [re.sub(r"[\-.]", "", t) for t in re.split(r"[\s,;:]+", dong) if t]
        for i in range(len(tu)):
            gop = ""
            for j in range(i, min(len(tu), i + 6)):
                t = tu[j]
                if not re.fullmatch(r"[A-Z0-9]+", t) or chuan_sdt(t) or t in ("VIN", "KHUNG"):
                    break
                if not co_nhan and not any(c.isdigit() for c in t):
                    break
                gop += t
                if len(gop) >= 17:
                    break
            if hop_le_vin(gop):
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
_DOI_2SO = re.compile(r"(?i)(?<!\w)(?:đời|doi|năm)\s*(\d{2})(?!\d)")


def tim_nam(text: str) -> Optional[int]:
    """Đời xe 2000-2026 nếu tin có đúng MỘT năm ("2016", "đời 16"). Bỏ qua số dính vào VIN hay số điện thoại."""
    t = _VIN.sub(" ", chuan_hoa(text).upper()).lower()
    ds = {int(x) for x in _NAM.findall(t)}
    for m in _DOI_2SO.finditer(t):
        n = int(m.group(1))
        if n <= 26:
            ds.add(2000 + n)
    return ds.pop() if len(ds) == 1 else None


_SDT = re.compile(r"(?<![\d+])(?:\+?84|0)(?:[\s.\-]?\d){9}(?!\d)")


def tim_sdt(text: str) -> str:
    """Số di động Việt Nam đầu tiên trong tin (0xxxxxxxxx, đầu 03/05/07/08/09), hoặc "". Chấp nhận +84, dấu cách, chấm, gạch."""
    for m in _SDT.finditer(chuan_hoa(text)):
        so = chuan_sdt(m.group(0))
        if so:
            return so
    return ""


def chuan_sdt(s: str) -> str:
    so = re.sub(r"[\s.\-+]", "", str(s or ""))
    if so.startswith("84"):
        so = "0" + so[2:]
    return so if re.match(r"^0[35789]\d{8}$", so) else ""


# ---------- tên khách ----------
# Nhãn sales hay gõ trước giá trị. Không có "nam" không dấu: trùng tên người ("Nam 0912...").
_NHAN = re.compile(
    r"(?i)(?<!\w)(họ và tên|họ tên|ho ten|tên khách hàng|ten khach hang|tên khách|ten khach|tên|ten|khách hàng|"
    r"khach hang|khách|khach|kh|số điện thoại|so dien thoai|điện thoại|dien thoai|số đt|so dt|sđt|sdt|đt|dt|phone|"
    r"số khung|so khung|vin|đời xe|doi xe|đời|doi|năm sản xuất|năm sx|năm|dòng xe|dong xe|xe|mazda)(?!\w)\s*[:=.]?")
_XIN_MA = re.compile(r"(?i)(?<!\w)((cho\s+)?(em|mình|minh|tôi|toi|anh|chị|chi)\s+)?(xin|lấy|lay|cấp|cap|làm|lam|tạo|tao)"
                     r"\s+(mã|ma|code|key)(\s+(cho|giúp|giup|kích hoạt|kich hoat))*(?!\w)")
_DUOI = re.compile(r"(?i)(?<!\w)(ạ|nhé|nhe|nha|nhá|ơi|oi|với|voi|giúp|giup|em nhé|nhé em)(?!\w)\s*$")
_TACH = re.compile(r"\n|\+|,|;|\||\s[-–]\s|\s/\s")


def _bo_vin(text: str, vin: str) -> str:
    if not vin:
        return text
    rx = re.compile(r"[\s\-.]*".join(re.escape(c) for c in vin), re.I)
    return rx.sub(" ", text)


def _lam_sach_ten(s: str) -> str:
    s = _XIN_MA.sub(" ", s)
    s = _NHAN.sub(" ", s)
    s = re.sub(r"[^\w\s'.]", " ", s)
    s = re.sub(r"[\d_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" .'")
    for _ in range(3):
        moi = _DUOI.sub("", s).strip(" .'")
        if moi == s:
            break
        s = moi
    return s


def la_ten(s: str) -> bool:
    chu = sum(c.isalpha() for c in s)
    return chu >= 2 and len(s.split()) <= 6 and len(s) <= 60


def ten_tu_tin(text: str) -> str:
    """Cả tin chỉ là tên (bot vừa hỏi tên khách): làm sạch nhãn, trả "" nếu không giống tên."""
    s = _lam_sach_ten(chuan_hoa(text))
    return s if la_ten(s) else ""


def doc_tin_sales(text: str) -> Dict[str, object]:
    """Những gì đọc được từ MỘT tin sales: {ten, sdt, vin, dong_xe, nam_xe}, chỉ gồm khoá tìm thấy.

    Tên chỉ lấy khi tin có ít nhất một ô khác (SĐT, VIN, xe): một tin chỉ có chữ ("alo", "chào em") không phải tên.
    """
    goc = chuan_hoa(text)
    ra: Dict[str, object] = {}
    vin = tim_vin(goc)
    t = _bo_vin(goc, vin)
    if vin:
        ra["vin"] = vin
    so = tim_sdt(t)
    if so:
        ra["sdt"] = so
    t2 = _SDT.sub(" ", t)
    d = tim_dong_xe(t2)
    if d:
        ra["dong_xe"] = d
    n = tim_nam(t2)
    if n:
        ra["nam_xe"] = n
    if not ra:
        return ra
    # Bỏ mọi giá trị đã đọc, phần chữ còn lại của từng đoạn là ứng viên tên.
    con = t2
    for rx, _f in _DONG:
        con = rx.sub(" ", con)
    con = _NAM.sub(" ", con)
    con = _DOI_2SO.sub(" ", con)
    for doan in _TACH.split(con):
        s = _lam_sach_ten(doan)
        if la_ten(s):
            ra["ten"] = s
            break
    return ra


# ---------- mã kích hoạt trong tin ZaloBot trả trong nhóm ----------
# Mẫu tin bot chưa chốt (bot là chương trình riêng): đọc thận trọng. Có nhãn ("Mã:", "Mã kích hoạt:", "Code =") thì lấy
# phần sau nhãn, hoặc dòng kế tiếp nếu nhãn đứng một mình. Không có nhãn thì chỉ nhận khi đúng MỘT dòng là một chuỗi chữ
# số liền (có ít nhất một chữ số), không phải VIN, số điện thoại hay năm. Câu báo lỗi không bao giờ thành mã.
_NHAN_MA = re.compile(
    r"(?i)(?<!\w)(?:mã\s*kích\s*hoạt|ma\s*kich\s*hoat|mã\s*code|mã\s*carplay|mã|ma|activation\s*code|active\s*code|"
    r"code|key|serial)(?:\s*(?:của\s*bạn|cua\s*ban|cho\s*xe|là|la))?\s*[:：=]\s*(.*)$")
_DONG_MA = re.compile(r"^[`'\"*_\s]*([A-Za-z0-9][A-Za-z0-9\-_.]{5,})[`'\"*_\s.]*$")
_CAU_LOI = re.compile(r"(?i)(?<!\w)(không|khong|lỗi|loi|sai|chưa|chua|error|invalid|thất bại|that bai|"
                      r"vui lòng|vui long|kiểm tra|kiem tra)(?!\w)")


def _sach_ma(s: str) -> str:
    s = re.split(r"\s+\(|\s+[-–|]\s+|,\s", str(s or ""), maxsplit=1)[0]     # "M1 (dùng 1 lần)", "M1 - khách A"
    return re.sub(r"^[`'\"*_\s]+|[`'\"*_\s]+$", "", s).rstrip(".").strip()


def _khong_phai_ma(g: str, vin: str) -> bool:
    g2 = g.upper()
    return (not g or (vin and g2 == vin.upper()) or bool(chuan_sdt(g)) or bool(re.fullmatch(r"(19|20)\d\d", g))
            or (bool(_CAU_LOI.search(g)) and (" " in g.strip() or not any(c.isdigit() for c in g))))


def tach_ma(text: str, vin: str = "") -> str:
    """Mã kích hoạt trong một tin bot trả, hoặc "" khi không chắc."""
    dong = [d.strip() for d in chuan_hoa(text).splitlines() if d.strip()]
    for i, d in enumerate(dong):
        m = _NHAN_MA.search(d)
        if not m:
            continue
        g = _sach_ma(m.group(1))
        if not g and i + 1 < len(dong):
            g = _sach_ma(dong[i + 1])
        if not _khong_phai_ma(g, vin):
            return g[:500]
    ung = []
    for d in dong:
        m = _DONG_MA.match(d)
        if not m:
            continue
        g = m.group(1).rstrip(".")
        if _khong_phai_ma(g, vin) or hop_le_vin(g.upper()) or not any(c.isdigit() for c in g):
            continue
        ung.append(g)
    return ung[0] if len(ung) == 1 else ""


def la_cau_loi(text: str) -> bool:
    return bool(_CAU_LOI.search(chuan_hoa(text)))


# ---------- nhóm nhận mã: cách nhóm làm thật (anh em test 10/12/2026 tối) ----------
# Sales tag bot rồi gửi một dòng:  "@Bot Quản lí Odin anh Đạt - 0541234325- Hanoi - mazda 3 - lm123432"
# Bot nhắc lại:                    "⏳ Đang tạo gói cho VIN: LM123432 (Bản: AUTO) - yêu cầu bởi Hùngnq Agc..."
# rồi gửi FILE gói:                "dist_hub_LM123432_AUTO.zip"   (gói này chính là "mã" của khách)
# VIN sales gửi có thể là VIN ngắn (6-16 ký tự chữ và số), không chỉ VIN đủ 17 ký tự.
_VIN_NGAN = re.compile(r"^[A-Z0-9]{6,16}$")
_DOAN_YC = re.compile(r"\n|;|,|\||\s+[-–]\s*|\s*[-–]\s+|\s/\s")
_BOT_VIN = re.compile(r"(?i)(?<![A-Za-z0-9])VIN\s*[:：]?\s*([A-Za-z0-9]{6,17})(?![A-Za-z0-9])")
_BOT_BAN = re.compile(r"(?i)\(\s*(?:bản|ban)\s*[:：]\s*([^)]+?)\s*\)")
_BOT_YEU_CAU = re.compile(r"(?i)yêu\s+cầu\s+bởi\s+(.+?)\s*(?:\.{2,}|…)?\s*$")
_BOT_DANG_TAO = re.compile(r"(?i)(đang\s+tạo|dang\s+tao|tạo\s+gói|tao\s+goi)")
_TEP_GOI = re.compile(r"(?i)^(?:.*?_)?([A-Za-z0-9]{6,17})_([A-Za-z0-9]+)\.(?:zip|rar|7z|tar|gz|bin)$")


def chuan_vin(s: str) -> str:
    """VIN đủ 17 ký tự hợp lệ, hoặc VIN ngắn 6-16 ký tự (có cả chữ và số, không phải số điện thoại). Viết hoa. "" nếu không phải."""
    v = re.sub(r"[\s\-.]", "", chuan_hoa(s)).upper()
    if hop_le_vin(v):
        return v
    if (_VIN_NGAN.match(v) and sum(c.isdigit() for c in v) >= 2 and any(c.isalpha() for c in v)
            and not chuan_sdt(v)):
        return v
    return ""


def bo_goi_ten(text: str, ten_bot: str = "") -> str:
    """Bỏ phần tag bot ("@Bot Quản lí Odin") khỏi tin."""
    t = chuan_hoa(text)
    if ten_bot:
        t = re.sub(r"(?i)@\s*" + re.escape(chuan_hoa(ten_bot).strip()), " ", t)
    return re.sub(r"(?i)@bot\b", " ", t)


def co_goi_bot(text: str, ten_bot: str = "") -> bool:
    t = chuan_hoa(text).lower()
    return bool(re.search(r"@\s*bot", t)) or bool(ten_bot and "@" + chuan_hoa(ten_bot).strip().lower() in t)


def doc_tin_yeu_cau(text: str, ten_bot: str = "") -> Dict[str, object]:
    """Tin sales tag bot xin gói: {ten, sdt, vin, dong_xe, nam_xe, khac}. Mỗi đoạn (cách nhau bởi " - ", dấu phẩy, xuống
    dòng...) là một ô; đoạn tên người đầu tiên là tên khách, đoạn chữ còn lại (địa chỉ...) vào `khac`."""
    ra: Dict[str, object] = {}
    khac = []
    for doan in _DOAN_YC.split(bo_goi_ten(text, ten_bot)):
        s = doan.strip(" .:")
        if not s:
            continue
        v = tim_vin(s) or (chuan_vin(s) if len(s.split()) == 1 else "")
        if v and "vin" not in ra:
            ra["vin"] = v
            continue
        so = tim_sdt(s)
        if so and "sdt" not in ra:
            ra["sdt"] = so
            continue
        d, n = tim_dong_xe(s), tim_nam(s)
        if d or n:
            if d and "dong_xe" not in ra:
                ra["dong_xe"] = d
            if n and "nam_xe" not in ra:
                ra["nam_xe"] = n
            continue
        ten = _lam_sach_ten(s)
        if "ten" not in ra and la_ten(ten) and not any(c.isdigit() for c in ten):
            ra["ten"] = ten
        else:
            khac.append(s[:80])
    if khac:
        ra["khac"] = ", ".join(khac)[:200]
    return ra


def doc_tin_bot_tao_goi(text: str) -> Dict[str, str]:
    """"Đang tạo gói cho VIN: X (Bản: AUTO) - yêu cầu bởi Y..." -> {vin, ban, nguoi}. {} nếu không phải tin này."""
    t = chuan_hoa(text)
    m = _BOT_VIN.search(t)
    if not m or not _BOT_DANG_TAO.search(t):
        return {}
    ra = {"vin": m.group(1).upper()}
    b = _BOT_BAN.search(t)
    if b:
        ra["ban"] = b.group(1).strip()[:40]
    y = _BOT_YEU_CAU.search(t)
    if y:
        ra["nguoi"] = y.group(1).strip()[:80]
    return ra


def vin_trong_tin_bot(text: str) -> str:
    t = chuan_hoa(text)
    v = tim_vin(t)
    if v:
        return v
    m = _BOT_VIN.search(t)
    return m.group(1).upper() if m else ""


def doc_ten_tep_goi(ten_tep: str) -> Dict[str, str]:
    """"dist_hub_LM123432_AUTO.zip" -> {vin: LM123432, ban: AUTO, tep}. {} nếu không đúng dạng."""
    t = chuan_hoa(ten_tep).strip()
    m = _TEP_GOI.match(t)
    if not m or not chuan_vin(m.group(1)):
        return {}
    return {"vin": m.group(1).upper(), "ban": m.group(2), "tep": t[:200]}
