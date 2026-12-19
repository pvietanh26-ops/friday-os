"""Đọc danh sách khách từ tệp Excel (.xlsx) hoặc CSV, làm sạch số điện thoại, đoán cách xưng hô.

Không cần thư viện ngoài: .xlsx là một tệp zip chứa XML, đọc thẳng bằng `zipfile` (máy chủ FRIDAY không cài openpyxl).
Chỉ đọc trang tính đầu tiên có dữ liệu. Không chạy công thức, không đọc macro.
"""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
from typing import Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

TRAN_DONG = 20000                      # trần số dòng một tệp
TRAN_TEP = 15 * 1024 * 1024            # trần dung lượng tệp tải lên
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
NS_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

XUNG_HO = ("anh", "chị", "cô", "chú", "bác", "em", "ông", "bà", "anh chị")


class LoiTep(Exception):
    """Tệp không đọc được; câu lỗi người đọc hiểu được."""


# ============================================================
# Số điện thoại
# ============================================================
def chuan_so(v) -> str:
    """Số di động Việt Nam dạng 0xxxxxxxxx, hoặc "" nếu không phải số hợp lệ.

    Excel hay làm mất số 0 đầu (989068989) hoặc đổi thành số thực (989068989.0, 9.89068989E8)."""
    s = str(v if v is not None else "").strip()
    if not s:
        return ""
    if re.fullmatch(r"\d+(\.0+)?", s):
        s = s.split(".")[0]
    elif re.fullmatch(r"\d(\.\d+)?[eE]\+?\d+", s):
        try:
            s = str(int(float(s)))
        except ValueError:
            return ""
    so = re.sub(r"\D", "", s)
    if so.startswith("0084"):
        so = "0" + so[4:]
    elif so.startswith("84") and len(so) == 11:
        so = "0" + so[2:]
    elif len(so) == 9 and so[0] in "35789":
        so = "0" + so
    if re.fullmatch(r"0[35789]\d{8}", so):
        return so
    return ""


def tach_nhieu_so(v) -> List[str]:
    """Một ô có thể ghi hai số ("0989 068 989 / 0912345678"). Trả các số hợp lệ, giữ thứ tự."""
    s = str(v if v is not None else "")
    phan = re.split(r"[/;,|\n]+|\s-\s|\s{2,}", s)
    ra = []
    for p in phan:
        so = chuan_so(p)
        if so and so not in ra:
            ra.append(so)
    if not ra:
        so = chuan_so(s)
        if so:
            ra.append(so)
    return ra


# ============================================================
# Tên và xưng hô
# ============================================================
def _bo_dau(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def chuan_ten(v) -> str:
    """Viết hoa đầu mỗi chữ, bỏ khoảng trắng thừa. Tên có chữ số hay ký hiệu lạ thì coi như không có tên."""
    s = re.sub(r"\s+", " ", str(v if v is not None else "")).strip()
    if not s or re.search(r"[\d@#$%^&*_=+<>{}\[\]\\|]", s) or len(s) > 60:
        return ""
    return " ".join(w[:1].upper() + w[1:].lower() for w in s.split(" "))


def chuan_xung_ho(v) -> str:
    s = re.sub(r"\s+", " ", str(v if v is not None else "")).strip().lower()
    return s if s in XUNG_HO else ""


def doan_xung_ho(ten: str) -> Tuple[str, str]:
    """(xưng hô, tên gọi) đoán từ họ tên. Chỉ đoán khi có dấu hiệu rõ: "Thị" là chị, "Văn" là anh.
    Không chắc thì "anh chị" và không gọi tên (anh Việt Anh cho phép cách chào này ngày 18/12/2026)."""
    t = chuan_ten(ten)
    if not t:
        return "anh chị", ""
    chu = t.split(" ")
    ten_goi = chu[-1]
    giua = [_bo_dau(w).lower() for w in chu[:-1]]
    if "thi" in giua:
        return "chị", ten_goi
    if "van" in giua:
        return "anh", ten_goi
    return "anh chị", ""


# ============================================================
# Đọc tệp
# ============================================================
def _cot_so(ref: str) -> int:
    chu = re.match(r"[A-Z]+", ref or "")
    n = 0
    for c in (chu.group(0) if chu else "A"):
        n = n * 26 + (ord(c) - 64)
    return n - 1


def doc_xlsx(du_lieu: bytes) -> List[List[str]]:
    try:
        z = zipfile.ZipFile(io.BytesIO(du_lieu))
    except zipfile.BadZipFile:
        raise LoiTep("Tệp không phải Excel .xlsx hợp lệ. Lưu lại dạng .xlsx hoặc .csv rồi tải lên.")
    ten = set(z.namelist())
    chuoi: List[str] = []
    if "xl/sharedStrings.xml" in ten:
        goc = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in goc.findall("m:si", NS):
            chuoi.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    trang = []
    try:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        dich = {r.get("Id"): r.get("Target") for r in rels}
        for s in wb.findall("m:sheets/m:sheet", NS):
            t = dich.get(s.get(NS_R)) or ""
            t = t.lstrip("/")
            trang.append(t if t.startswith("xl/") else "xl/" + t)
    except (KeyError, ET.ParseError):
        trang = sorted(n for n in ten if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    for duong in trang:
        if duong not in ten:
            continue
        hang = _doc_trang(z.read(duong), chuoi)
        if any(any(o.strip() for o in h) for h in hang):
            return hang
    raise LoiTep("Tệp Excel không có dữ liệu.")


def _doc_trang(xml: bytes, chuoi: List[str]) -> List[List[str]]:
    hang: List[List[str]] = []
    for _ev, el in ET.iterparse(io.BytesIO(xml)):
        if el.tag != "{%s}row" % NS["m"]:
            continue
        dong: Dict[int, str] = {}
        for c in el.findall("m:c", NS):
            kieu, v = c.get("t"), c.find("m:v", NS)
            if kieu == "s" and v is not None:
                try:
                    gt = chuoi[int(v.text)]
                except (ValueError, IndexError):
                    gt = ""
            elif kieu == "inlineStr":
                gt = "".join(t.text or "" for t in c.iter("{%s}t" % NS["m"]))
            else:
                gt = v.text if v is not None and v.text else ""
            dong[_cot_so(c.get("r") or "")] = gt
        el.clear()
        if dong:
            hang.append([dong.get(i, "") for i in range(max(dong) + 1)])
        if len(hang) > TRAN_DONG + 1:
            raise LoiTep(f"Tệp quá {TRAN_DONG} dòng. Chia nhỏ rồi tải lên từng phần.")
    return hang


def doc_csv(du_lieu: bytes) -> List[List[str]]:
    # utf-16 chỉ khi có BOM: giải mã utf-16 không BOM "thành công" với gần như mọi chuỗi byte độ dài chẵn,
    # nên tệp CSV Excel tiếng Việt kiểu ANSI (cp1258) sẽ thành chữ rác.
    cac_ma = ("utf-16",) if du_lieu[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1258", "latin-1")
    for ma in cac_ma:
        try:
            chu = du_lieu.decode(ma)
            break
        except UnicodeDecodeError:
            continue
    chu = unicodedata.normalize("NFC", chu)
    try:
        kieu = csv.Sniffer().sniff(chu[:4096], delimiters=",;\t")
    except csv.Error:
        kieu = csv.excel
    hang = [list(h) for h in csv.reader(io.StringIO(chu), kieu)]
    if len(hang) > TRAN_DONG + 1:
        raise LoiTep(f"Tệp quá {TRAN_DONG} dòng. Chia nhỏ rồi tải lên từng phần.")
    return hang


def doc_tep(ten_tep: str, du_lieu: bytes) -> List[List[str]]:
    if len(du_lieu) > TRAN_TEP:
        raise LoiTep("Tệp lớn quá 15 MB.")
    duoi = (ten_tep or "").lower().rsplit(".", 1)[-1]
    if duoi == "xlsx" or du_lieu[:2] == b"PK":
        return doc_xlsx(du_lieu)
    if duoi in ("csv", "txt"):
        return doc_csv(du_lieu)
    if duoi == "xls":
        raise LoiTep("Tệp .xls (Excel đời cũ) chưa đọc được. Mở bằng Excel, lưu thành .xlsx rồi tải lên.")
    raise LoiTep("Chỉ nhận tệp .xlsx hoặc .csv.")


# ============================================================
# Nhận cột và dựng danh sách
# ============================================================
_MAU_COT = {
    "sdt": r"(sđt|sdt|đt|dt|điện thoại|dien thoai|phone|mobile|tel|số đt|so dt|di động|di dong|zalo)",
    "xung_ho": r"(xưng hô|xung ho|danh xưng|danh xung|giới tính|gioi tinh|^gt$|^g/t$|^phái$|^phai$)",
    "ten_goi": r"(tên gọi|ten goi)",
    "noi_dung_rieng": r"(nội dung|noi dung|lời chào|loi chao|tin nhắn|tin nhan)",
    "ghi_chu": r"(ghi chú|ghi chu|note|tình trạng|tinh trang)",
    "ten": r"(họ tên|ho ten|họ và tên|ho va ten|tên|ten|khách|khach|name)",
}


def _diem_tieu_de(dong: List[str]) -> int:
    """Số vai cột nhận ra được trong một dòng; 0 nếu dòng trống hoặc có số điện thoại (là dòng dữ liệu)."""
    dau = [str(x or "").strip().lower() for x in dong]
    if not any(dau) or any(tach_nhieu_so(x) for x in dau):
        return 0
    return sum(1 for vai in _MAU_COT if any(x and re.search(_MAU_COT[vai], x) for x in dau))


def nhan_cot(hang: List[List[str]]) -> Tuple[Dict[str, int], int]:
    """({vai: chỉ số cột}, số dòng bỏ qua ở đầu tệp: các dòng tiêu đề và dòng tên cột).
    Tên cột tìm trong 20 dòng đầu (tệp data hay có vài dòng tiêu đề phía trên): dòng đầu tiên nhận ra
    ít nhất 2 vai cột. Không có thì xét dòng đầu như trước: có số điện thoại hợp lệ là không có tiêu đề."""
    if not hang:
        return {}, 0
    vi_tri = next((i for i, h in enumerate(hang[:20]) if _diem_tieu_de(h) >= 2), None)
    if vi_tri is None:
        vi_tri = 0
        dau0 = [str(x or "").strip() for x in hang[0]]
        co_tieu_de = not any(tach_nhieu_so(x) for x in dau0) and any(dau0)
    else:
        co_tieu_de = True
    dau = [str(x or "").strip() for x in hang[vi_tri]]
    cot: Dict[str, int] = {}
    if co_tieu_de:
        for i, t in enumerate(dau):
            tl = t.lower()
            for vai in ("sdt", "xung_ho", "ten_goi", "noi_dung_rieng", "ghi_chu", "ten"):
                if vai not in cot and re.search(_MAU_COT[vai], tl):
                    if vai == "ten" and re.search(_MAU_COT["sdt"], tl):
                        continue
                    if vai == "sdt" and re.search(r"(tên|ten)\s*zalo", tl):
                        continue
                    cot[vai] = i
                    break
    bo = vi_tri + 1 if co_tieu_de else 0
    du_lieu = hang[bo:]
    mau = du_lieu[:300]
    so_cot = max((len(h) for h in mau), default=0)
    if "sdt" not in cot and so_cot:
        diem = [sum(1 for h in mau if i < len(h) and tach_nhieu_so(h[i])) for i in range(so_cot)]
        tot = max(range(so_cot), key=lambda i: diem[i])
        if diem[tot] >= max(1, len(mau) // 3):
            cot["sdt"] = tot
    if "ten" not in cot and so_cot:
        def la_ten(x):
            x = str(x or "").strip()
            return bool(chuan_ten(x)) and len(x.split()) >= 2 and not tach_nhieu_so(x)
        diem = [sum(1 for h in mau if i < len(h) and la_ten(h[i])) if i != cot.get("sdt") else -1
                for i in range(so_cot)]
        tot = max(range(so_cot), key=lambda i: diem[i])
        if diem[tot] >= max(1, len(mau) // 3):
            cot["ten"] = tot
    return cot, bo


def dung_danh_sach(hang: List[List[str]], cot: Optional[Dict[str, int]] = None) -> dict:
    """Dựng danh sách khách từ các dòng đã đọc. Trả {khach: [...], sai: [...], trung_trong_tep: n, cot: {...}}.
    Mỗi khách: sdt, ten, xung_ho, ten_goi, noi_dung_rieng, ghi_chu, dong (số dòng trong tệp, tính từ 1)."""
    tu_dong, bo = nhan_cot(hang)
    cot = cot or tu_dong
    if "sdt" not in cot:
        raise LoiTep("Không thấy cột số điện thoại. Đặt tên cột là 'Số điện thoại' hoặc 'SĐT' rồi tải lại.")

    def o(h, vai):
        i = cot.get(vai)
        return str(h[i]).strip() if i is not None and i < len(h) and h[i] is not None else ""

    khach, sai, da_co, trung = [], [], set(), 0
    for i, h in enumerate(hang[bo:], start=bo + 1):
        if not any(str(x or "").strip() for x in h):
            continue
        cac_so = tach_nhieu_so(o(h, "sdt"))
        if not cac_so:
            sai.append({"dong": i, "gia_tri": o(h, "sdt")[:40], "ly_do": "số không hợp lệ hoặc không phải di động"})
            continue
        so = cac_so[0]
        if so in da_co:
            trung += 1
            continue
        da_co.add(so)
        ten = chuan_ten(o(h, "ten"))
        xh = chuan_xung_ho(o(h, "xung_ho"))
        if xh in ("nam",):
            xh = "anh"
        tg = chuan_ten(o(h, "ten_goi"))
        if not xh:
            gt = o(h, "xung_ho").lower()
            if gt in ("nam", "male"):
                xh = "anh"
            elif gt in ("nữ", "nu", "female"):
                xh = "chị"
        # Tên viết không dấu ("NGO NAM HAI") không đoán được tên gọi đúng dấu: chỉ chào theo xưng hô.
        khong_dau = bool(ten) and ten.isascii()
        if xh and not tg and ten and xh != "anh chị" and not khong_dau:
            tg = ten.split(" ")[-1]
        if not xh:
            xh, tg2 = doan_xung_ho(ten)
            tg = tg or ("" if khong_dau else tg2)
        if xh == "anh chị":
            tg = ""
        khach.append({"dong": i, "sdt": so, "ten": ten, "xung_ho": xh, "ten_goi": tg,
                      "noi_dung_rieng": o(h, "noi_dung_rieng")[:2000], "ghi_chu": o(h, "ghi_chu")[:300]})
    return {"khach": khach, "sai": sai, "trung_trong_tep": trung, "cot": cot}
