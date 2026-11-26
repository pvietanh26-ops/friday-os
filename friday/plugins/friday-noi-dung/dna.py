"""Đọc khối cấu hình máy đọc trong `wiki/DNA và sản phẩm.md` của não.

Trang wiki là nơi anh sửa luật: cụm từ cấm, tên cấm, giá đã chốt, 3 Fanpage, sản phẩm. Plugin chỉ
ĐỌC khối ```yaml nằm dưới mục "## Cấu hình máy đọc"; không bao giờ ghi vào trang này.
Thiếu trang hay khối hỏng thì dùng mặc định rỗng và báo lý do, không đoán luật.
"""
from __future__ import annotations

import copy
import re
import threading
from pathlib import Path

import yaml

DNA_FILE = "wiki/DNA và sản phẩm.md"
MUC = "## Cấu hình máy đọc"

MAC_DINH = {
    "phien_ban": 0,
    "cam_nang": [],
    "cam_nhe": [],
    "ten_cam": [],
    "noi_bo": [],
    "con_so_duoc_phep": [],
    "so_tu": [300, 600],
    "hashtag_toi_da": 3,
    "trang": {},
    "san_pham": [],
}

_YAML_RE = re.compile(r"```ya?ml[ \t]*\n(.*?)\n```", re.S)
_lock = threading.Lock()
_cache: dict = {}


def tach_yaml(text: str) -> tuple:
    """(dict, lỗi). Lấy khối ```yaml đầu tiên NẰM SAU mục "Cấu hình máy đọc"."""
    i = text.find(MUC)
    if i < 0:
        return {}, f"trang DNA thiếu mục '{MUC}'"
    m = _YAML_RE.search(text, i)
    if not m:
        return {}, "trang DNA thiếu khối ```yaml dưới mục cấu hình"
    try:
        d = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        return {}, f"khối YAML trong trang DNA bị lỗi: {e}"
    if not isinstance(d, dict):
        return {}, "khối YAML trong trang DNA phải là một bảng khoá: giá trị"
    return d, ""


def _danh_sach_chu(v) -> list:
    if not isinstance(v, list):
        return []
    return [str(x).strip() for x in v if str(x or "").strip()]


def chuan_hoa(d: dict) -> dict:
    """Ghép với mặc định và ép kiểu, để phần còn lại của plugin không phải kiểm lại."""
    out = copy.deepcopy(MAC_DINH)
    for k in ("cam_nang", "cam_nhe", "ten_cam", "noi_bo", "con_so_duoc_phep"):
        out[k] = _danh_sach_chu(d.get(k))
    try:
        out["phien_ban"] = int(d.get("phien_ban") or 0)
    except (TypeError, ValueError):
        out["phien_ban"] = 0
    st = d.get("so_tu")
    if isinstance(st, list) and len(st) == 2 and all(isinstance(x, int) for x in st) and st[0] <= st[1]:
        out["so_tu"] = st
    try:
        out["hashtag_toi_da"] = max(0, int(d.get("hashtag_toi_da", 3)))
    except (TypeError, ValueError):
        pass
    trang = {}
    for ma, cfg in (d.get("trang") or {}).items():
        if not isinstance(cfg, dict):
            continue
        ma = str(ma).strip().upper()
        trang[ma] = {
            "ten": str(cfg.get("ten") or ma),
            "ten_facebook": str(cfg.get("ten_facebook") or cfg.get("ten") or ""),
            "page_id": str(cfg.get("page_id") or "").strip(),
            "gio_dang": str(cfg.get("gio_dang") or "").strip(),
            "logo": str(cfg.get("logo") or "").strip(),
            "khong_nhac": _danh_sach_chu(cfg.get("khong_nhac")),
        }
    out["trang"] = trang
    sp = []
    for p in d.get("san_pham") or []:
        if not isinstance(p, dict) or not str(p.get("ma") or "").strip():
            continue
        sp.append({
            "ma": str(p["ma"]).strip(),
            "ten": str(p.get("ten") or p["ma"]),
            "trang": [str(x).strip().upper() for x in (p.get("trang") or [])],
            "link": str(p.get("link") or "").strip(),
            "cau_binh_luan": str(p.get("cau_binh_luan") or "").strip(),
            "binh_luan_link": bool(p.get("binh_luan_link")),
        })
    out["san_pham"] = sp
    return out


def doc(vault) -> dict:
    """Cấu hình đã chuẩn hoá của não `vault`, kèm `_loi` (rỗng nếu đọc ổn). Có cache theo mtime."""
    p = Path(vault) / DNA_FILE
    try:
        st = p.stat()
    except OSError:
        out = copy.deepcopy(MAC_DINH)
        out["_loi"] = f"chưa có trang '{DNA_FILE}' trong não"
        return out
    khoa = (st.st_mtime_ns, st.st_size)
    with _lock:
        hit = _cache.get(str(p))
        if hit and hit[0] == khoa:
            return copy.deepcopy(hit[1])
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        out = copy.deepcopy(MAC_DINH)
        out["_loi"] = f"không đọc được trang DNA: {e}"
        return out
    d, loi = tach_yaml(text)
    out = chuan_hoa(d)
    out["_loi"] = loi
    with _lock:
        _cache[str(p)] = (khoa, copy.deepcopy(out))
    return out


def san_pham(cfg: dict, ma: str) -> dict:
    for p in cfg.get("san_pham") or []:
        if p["ma"] == ma:
            return p
    return {}
