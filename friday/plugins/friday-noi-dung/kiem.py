"""Lớp kiểm BẰNG MÃ, chạy trước mọi lượt chấm của AI.

Luật lấy từ trang DNA của anh (dna.py) và từ 10 điều cấm, không tự đặt thêm. Hai mức:
- `nang`: bài bị cờ đỏ, không bao giờ được tự duyệt (hứa thu nhập, nêu tên cấm, trộn nhận diện,
  số tiền không có trong giá đã chốt mà không ghi "giả định"...).
- `nhe`: cần anh xem (gạch ngang dài, emoji, độ dài, hashtag, chữ đậm markdown...). Tự duyệt
  cũng không áp cho bài còn lỗi nhẹ: thà để anh xem thêm một bài còn hơn đăng nhầm.

Hàm thuần, không đọc đĩa, không gọi mạng: test được trọn vẹn.
"""
from __future__ import annotations

import re
import unicodedata

NANG = "nang"
NHE = "nhe"

_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001F5FF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F1E6-\U0001F1FF]")
_TIEN_RE = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d+)?)\s*(đồng|đ|vnđ|vnd|k|nghìn|ngàn|triệu|tr|tỷ|tỉ)(?!\w)",
    re.I)
_HASHTAG_RE = re.compile(r"(?<![\w&])#\w+")
_LINK_RE = re.compile(r"https?://|www\.", re.I)
_DAM_RE = re.compile(r"\*\*[^*\n]+\*\*|__[^_\n]+__")
_GACH_DAI = "—"
_CUA_SO_GIA_DINH = 600     # số ký tự nhìn ngược lại để tìm chữ "giả định" cho một con số tiền


def chuan(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def _thap(s: str) -> str:
    return chuan(s).lower()


def _vi_tri_dong(text: str, i: int) -> int:
    return text.count("\n", 0, i) + 1


def _tim_cum(text_thap: str, cum: str):
    """Mọi vị trí xuất hiện của `cum` (đã hạ chữ), không tính khi dính liền chữ cái hai bên."""
    c = _thap(cum).strip()
    if not c:
        return
    start = 0
    while True:
        i = text_thap.find(c, start)
        if i < 0:
            return
        truoc = text_thap[i - 1] if i > 0 else " "
        sau = text_thap[i + len(c)] if i + len(c) < len(text_thap) else " "
        if not truoc.isalnum() and not sau.isalnum():
            yield i
        start = i + max(1, len(c))


def _chuan_tien(s: str) -> str:
    return re.sub(r"\s+", "", _thap(s))


def dem_tu(text: str) -> int:
    """Số chữ (tách theo khoảng trắng), bỏ hashtag và link."""
    n = 0
    for tok in chuan(text).split():
        if tok.startswith("#") or _LINK_RE.match(tok):
            continue
        if any(ch.isalnum() for ch in tok):
            n += 1
    return n


def kiem(text: str, trang: str = "", cfg: dict | None = None, loai: str = "bai-fanpage") -> dict:
    """Kiểm một bài. Trả {"loi": [...], "so_nang", "so_nhe", "so_tu"}.

    Mỗi lỗi: {"ma_loi", "muc_do", "mo_ta", "tim_thay", "dong"}."""
    cfg = cfg or {}
    text = chuan(text)
    thap = text.lower()
    loi: list = []
    da_gap: set = set()

    def them(ma_loi, muc_do, mo_ta, tim_thay="", vi_tri=-1):
        khoa = (ma_loi, tim_thay.lower(), vi_tri)
        if khoa in da_gap:
            return
        da_gap.add(khoa)
        loi.append({"ma_loi": ma_loi, "muc_do": muc_do, "mo_ta": mo_ta, "tim_thay": tim_thay,
                    "dong": _vi_tri_dong(text, vi_tri) if vi_tri >= 0 else 0})

    if not text.strip():
        them("trong", NANG, "Bài không có nội dung.")
        return _ket_qua(loi, 0)

    # 1. Cụm từ cấm nặng: hứa thu nhập, hô hào làm giàu (điều cấm số 2).
    vung_nang: list = []
    for cum in cfg.get("cam_nang") or []:
        for i in _tim_cum(thap, cum):
            vung_nang.append((i, i + len(_thap(cum))))
            them("cum_cam", NANG, "Cụm từ cấm: hứa hẹn thu nhập hay kết quả, hô hào làm giàu.",
                 text[i:i + len(cum)], i)
    # 2. Cụm cần xem lại (bỏ qua chỗ đã nằm trong một cụm cấm nặng).
    for cum in cfg.get("cam_nhe") or []:
        for i in _tim_cum(thap, cum):
            if any(a <= i < b for a, b in vung_nang):
                continue
            them("cum_xem_lai", NHE, "Cụm từ dễ thành giật tít, anh xem lại.", text[i:i + len(cum)], i)
    # 3. Tên không được nêu công khai (điều cấm số 5 và 6).
    for ten in cfg.get("ten_cam") or []:
        for i in _tim_cum(thap, ten):
            them("ten_cam", NANG, "Nêu tên khách, học viên, đối tác hoặc đối thủ trong nội dung công khai.",
                 text[i:i + len(ten)], i)
    # 4. Tên dễ lộ nội bộ (điều cấm số 7): nhắc anh xem.
    for ten in cfg.get("noi_bo") or []:
        for i in _tim_cum(thap, ten):
            them("noi_bo", NHE, "Có nhắc tên nội bộ, kiểm xem có lộ thông tin nội bộ không.",
                 text[i:i + len(ten)], i)
    # 5. Trộn nhận diện giữa các trang (điều cấm số 8).
    tcfg = (cfg.get("trang") or {}).get(str(trang or "").upper()) or {}
    for ten in tcfg.get("khong_nhac") or []:
        for i in _tim_cum(thap, ten):
            them("tron_nhan_dien", NANG, f"Trang {tcfg.get('ten') or trang} không được nhắc thương hiệu này.",
                 text[i:i + len(ten)], i)
    # 6. Số tiền không có trong giá đã chốt và không ghi "giả định" ở gần (điều cấm số 1).
    duoc_phep = {_chuan_tien(x) for x in (cfg.get("con_so_duoc_phep") or [])}
    for m in _TIEN_RE.finditer(text):
        so = m.group(0)
        if _chuan_tien(so) in duoc_phep:
            continue
        truoc = thap[max(0, m.start() - _CUA_SO_GIA_DINH):m.end() + 80]
        if "giả định" in truoc:
            continue
        them("so_tien", NANG, "Số tiền không có trong giá đã chốt và không ghi rõ là giả định.", so, m.start())
    # 7. Gạch ngang dài (anh cấm dùng).
    i = text.find(_GACH_DAI)
    if i >= 0:
        them("gach_dai", NHE, "Có gạch ngang dài, thay bằng dấu phẩy, hai chấm hoặc tách câu.", _GACH_DAI, i)
    # 8. Emoji (chuẩn bài Fanpage: không emoji).
    em = _EMOJI_RE.search(text)
    if em:
        them("emoji", NHE, "Có emoji, chuẩn bài Fanpage là không dùng emoji.", em.group(0), em.start())
    # 9. Chữ đậm kiểu markdown: Facebook không hiện, người đọc thấy dấu sao.
    dm = _DAM_RE.search(text)
    if dm:
        them("markdown", NHE, "Có dấu ** hoặc __ của markdown, Facebook sẽ hiện nguyên dấu.", dm.group(0), dm.start())
    so_tu = dem_tu(text)
    if loai == "bai-fanpage":
        # 10. Độ dài theo chuẩn bài (mặc định 300-600 chữ).
        lo, hi = (cfg.get("so_tu") or [300, 600])
        if so_tu < lo or so_tu > hi:
            them("do_dai", NHE, f"Bài có {so_tu} chữ, chuẩn là {lo}-{hi} chữ.", str(so_tu))
        # 11. Hashtag.
        tags = _HASHTAG_RE.findall(text)
        toi_da = int(cfg.get("hashtag_toi_da", 3))
        if len(tags) > toi_da:
            them("hashtag", NHE, f"Có {len(tags)} hashtag, tối đa {toi_da}.", " ".join(tags[:6]))
        # 12. Link ở dòng đầu.
        dong_dau = next((d for d in text.splitlines() if d.strip()), "")
        if _LINK_RE.search(dong_dau):
            them("link_dong_dau", NHE, "Không để link ở dòng đầu bài.", dong_dau.strip()[:80], 0)
    return _ket_qua(loi, so_tu)


def _ket_qua(loi: list, so_tu: int) -> dict:
    return {"loi": loi,
            "so_nang": sum(1 for x in loi if x["muc_do"] == NANG),
            "so_nhe": sum(1 for x in loi if x["muc_do"] == NHE),
            "so_tu": so_tu}


def tach_bai_dang(md: str) -> str:
    """Lấy phần sẽ đăng từ một file bài của quy trình lô bài: mục "## Bài đăng" tới mục ## kế tiếp.
    Không có mục đó thì lấy phần thân sau frontmatter, bỏ dòng tiêu đề # đầu tiên."""
    md = chuan(md)
    if md.startswith("---"):
        j = md.find("\n---", 3)
        if j > 0:
            md = md[j + 4:]
    m = re.search(r"^##\s+Bài đăng\s*$", md, re.M)
    if m:
        con = md[m.end():]
        k = re.search(r"^##\s+", con, re.M)
        return (con[:k.start()] if k else con).strip()
    dong = md.strip().splitlines()
    if dong and dong[0].startswith("# "):
        dong = dong[1:]
    return "\n".join(dong).strip()
