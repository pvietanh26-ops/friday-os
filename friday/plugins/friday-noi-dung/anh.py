"""Ghép chữ lên ảnh bằng mã, để chữ tiếng Việt luôn đúng dấu.

GPT chỉ vẽ ảnh nền KHÔNG chữ. Ở đây dựng một trang HTML (ảnh nền, lớp tối nhẹ, tiêu đề, phụ đề,
logo thật) với font có sẵn trên máy, rồi chụp bằng Chrome chạy ẩn ra đúng khổ. Không cần Pillow.
Luật chữ lấy từ kế hoạch 3 Fanpage của anh: tiêu đề tối đa 8 từ, chữ và logo cách mép tối thiểu
80 px, 150 px dưới cùng để trống.
"""
from __future__ import annotations

import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

KHO = {"4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1200, 675), "9:16": (1080, 1920)}
TIEU_DE_TOI_DA_TU = 8
LE = 80
DUOI_TRONG = 150

# Màu theo từng trang (lấy từ trang nhận diện trong não của anh).
MAU = {
    "TM": {"chu": "#F6F1E6", "nhan": "#B49060", "phu_nen": "rgba(17,24,22,0.55)"},
    "GG": {"chu": "#F0CA90", "nhan": "#BC9A5E", "phu_nen": "rgba(39,34,29,0.6)"},
    "VH": {"chu": "#1E1A16", "nhan": "#9E2B25", "phu_nen": "rgba(246,241,230,0.55)"},
}
MAU_MAC_DINH = MAU["TM"]

_CHROME = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)


def tim_chrome() -> str:
    env = os.environ.get("FRIDAY_CHROME", "").strip()
    if env and Path(env).is_file():
        return env
    for p in _CHROME:
        if Path(p).is_file():
            return p
    for ten in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        w = shutil.which(ten)
        if w:
            return w
    return ""


def tim_font() -> dict:
    """Đường tới font Be Vietnam Pro trên máy (Bold, SemiBold, Regular), có cái nào lấy cái đó."""
    goc = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path.home() / ".fonts",
           Path("/usr/share/fonts"), Path(__file__).parent / "font"]
    out = {}
    for kieu in ("Bold", "SemiBold", "Regular"):
        for g in goc:
            p = g / f"BeVietnamPro-{kieu}.ttf"
            if p.is_file():
                out[kieu] = p
                break
    return out


def kiem_tieu_de(tieu_de: str) -> str:
    """Rỗng nếu đạt, không thì lý do."""
    n = len([t for t in str(tieu_de or "").split() if t.strip()])
    if n == 0:
        return "thiếu tiêu đề"
    if n > TIEU_DE_TOI_DA_TU:
        return f"tiêu đề {n} từ, tối đa {TIEU_DE_TOI_DA_TU} từ"
    if "—" in tieu_de:
        return "tiêu đề có gạch ngang dài"
    return ""


def dung_html(nen: Path, tieu_de: str, phu_de: str, logo: Path | None, trang: str, kho: str,
              vi_tri: str = "tren") -> str:
    w, h = KHO.get(kho, KHO["4:5"])
    mau = MAU.get(str(trang or "").upper(), MAU_MAC_DINH)
    font = tim_font()
    trong_so = {"Bold": 700, "SemiBold": 600, "Regular": 400}
    ff = "\n".join(f"@font-face{{font-family:'BVP';src:url('{p.as_uri()}');font-weight:{trong_so[k]};}}"
                   for k, p in font.items())
    co_tieu_de = max(54, min(96, int(w / max(8, len(tieu_de) * 0.55))))
    tren = vi_tri != "duoi"
    khoi = (f"top:{LE + (150 if logo else 0)}px;" if tren else f"bottom:{DUOI_TRONG + 40}px;")
    nen_phu = (f"linear-gradient(to bottom, {mau['phu_nen']} 0%, rgba(0,0,0,0) 55%)" if tren
               else f"linear-gradient(to top, {mau['phu_nen']} 0%, rgba(0,0,0,0) 60%)")
    logo_html = (f'<img class="logo" src="{logo.as_uri()}">' if logo else "")
    phu_html = (f'<div class="phu">{html.escape(phu_de)}</div>' if phu_de else "")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
{ff}
html,body{{margin:0;padding:0;width:{w}px;height:{h}px;overflow:hidden;background:#111}}
.nen{{position:absolute;inset:0;background:url('{nen.as_uri()}') center/cover no-repeat}}
.phu-nen{{position:absolute;inset:0;background:{nen_phu}}}
.logo{{position:absolute;top:{LE}px;left:{LE}px;height:110px;width:auto}}
.khoi{{position:absolute;left:{LE}px;right:{LE}px;{khoi}}}
.td{{font-family:'BVP',sans-serif;font-weight:700;color:{mau['chu']};font-size:{co_tieu_de}px;
  line-height:1.12;text-transform:uppercase;letter-spacing:0.5px;text-shadow:0 2px 18px rgba(0,0,0,0.25)}}
.gach{{width:120px;height:6px;background:{mau['nhan']};margin:28px 0 22px;border-radius:3px}}
.phu{{font-family:'BVP',sans-serif;font-weight:600;color:{mau['chu']};font-size:40px;line-height:1.3;opacity:0.92}}
</style></head><body><div class="nen"></div><div class="phu-nen"></div>{logo_html}
<div class="khoi"><div class="td">{html.escape(tieu_de)}</div><div class="gach"></div>{phu_html}</div>
</body></html>"""


def ghep(nen: Path, ra: Path, tieu_de: str, phu_de: str = "", logo: Path | None = None, trang: str = "TM",
         kho: str = "4:5", vi_tri: str = "tren", chrome: str = "", timeout: int = 60) -> dict:
    """Ghép rồi chụp ra `ra` (.png). Trả {"loi": "", "duong": ..., "rong", "cao"}."""
    ly = kiem_tieu_de(tieu_de)
    if ly:
        return {"loi": ly}
    if not Path(nen).is_file():
        return {"loi": f"không thấy ảnh nền {nen}"}
    if logo is not None and not Path(logo).is_file():
        return {"loi": f"không thấy logo {logo}"}
    chrome = chrome or tim_chrome()
    if not chrome:
        return {"loi": "không tìm thấy Chrome hay Edge trên máy để chụp ảnh"}
    if not tim_font():
        return {"loi": "không thấy font Be Vietnam Pro trên máy"}
    w, h = KHO.get(kho, KHO["4:5"])
    ra = Path(ra)
    ra.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="friday-anh-") as td:
        trang_html = Path(td) / "anh.html"
        trang_html.write_text(dung_html(Path(nen).resolve(), tieu_de, phu_de,
                                        Path(logo).resolve() if logo else None, trang, kho, vi_tri),
                              encoding="utf-8")
        tam = Path(td) / "ra.png"
        lenh = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                "--no-default-browser-check", "--allow-file-access-from-files", f"--user-data-dir={td}/ho-so",
                "--force-device-scale-factor=1", f"--window-size={w},{h}",
                "--virtual-time-budget=4000", f"--screenshot={tam}", trang_html.as_uri()]
        try:
            r = subprocess.run(lenh, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"loi": "Chrome chụp ảnh quá lâu"}
        except OSError as e:
            return {"loi": f"không chạy được Chrome: {e}"}
        if not tam.is_file() or tam.stat().st_size < 1000:
            return {"loi": "Chrome không xuất được ảnh: " + (r.stderr or b"").decode("utf-8", "ignore")[-300:]}
        shutil.move(str(tam), str(ra))
    return {"loi": "", "duong": str(ra), "rong": w, "cao": h}
