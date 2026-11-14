#!/usr/bin/env python3
"""FRIDAY OS - doi ten hien thi tu Javis OS sang FRIDAY OS.

Chay lai duoc nhieu lan (lan sau khong doi gi them). Dung sau moi lan lay ban moi cua
tac gia Javis OS ve:  python3 friday/rebrand.py

Chi doi CHU HIEN THI (giao dien, loi dan AI). KHONG doi ten bien moi truong JAVIS_*,
ten file, ten module, su kien "javis:..." va cac dau hieu giao thuc viet hoa (JAVIS_ASK,
JAVIS GATE...), vi doi nhung thu do se lam hong chuong trinh va du lieu cu.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# "Javis" viet hoa KHONG chi la chu hien thi: no con la TEN THU MUC du lieu trong moi brain
# (Javis/reminders.json, Javis/loops/...), ten header giao thuc (X-Javis-...), ten doi tac
# "Javis Core" luu trong du lieu, va tu sua loi nghe giong noi ("Jarvis -> Javis").
# Doi tran lan lam hong 88 bai kiem thu (14/11/2026). Nen chi doi khi chac la chu hien thi:
# khong dinh voi / \ - _ . va khong phai "Javis Core".
# Them: "Javis:" la dau khoi giao thuc ("[FILE ĐANG MỞ trong trình sửa của Javis: ...]") do
# giao dien tao ra va may chu doc lai, doi mot ben la hong.
# Dau cham cuoi cau ("... voi Javis.") van doi; chi chan "Javis.ten" (dau cham dinh lien chu).
SAFE_JAVIS = re.compile(r"(?<![/\\\-_.\w])Javis(?![/\\\-_:\w]|\.\w| Core)")

# File giu nguyen hoan toan:
# - image_gen.py: nhan tac gia goc gan vao anh (ton trong ghi cong tac gia).
# - transcript_fix.py, nghe_sua.py: luat sua loi nghe "Jarvis -> Javis" cua giong noi; doi tran
#   lan se thanh "Jarvis OS -> FRIDAY OS" (sai). Goi giong bang ten Friday lam rieng sau.
SKIP_FILES = {"image_gen.py", "transcript_fix.py", "nghe_sua.py"}

# (mau, thay bang) - thu tu quan trong: cum dai truoc, tu don sau.
RULES_UI = [
    (re.compile(r"JAVIS <i>OS</i>"), "FRIDAY <i>OS</i>"),
    (re.compile(r"\bJAVIS OS\b"), "FRIDAY OS"),
    (re.compile(r"\bJavis OS\b"), "FRIDAY OS"),
    (re.compile(r"TRỢ LÝ AI JAVIS"), "TRỢ LÝ AI FRIDAY"),
    (SAFE_JAVIS, "Friday"),
]
# Ma Python: chi doi ten san pham va loi tu xung cua AI. Phan con lai cua ma Python dung
# "Javis" lam duong dan, ten doi tac va du lieu, nen giu nguyen.
RULES_PY = [
    (re.compile(r"\bJAVIS OS\b"), "FRIDAY OS"),
    (re.compile(r"\bJavis OS\b"), "FRIDAY OS"),
    (re.compile(r"\b(Bạn là|bạn là|You are|you are) Javis(?=[,. ])"), r"\1 Friday"),
]

TARGETS = [
    # (thu muc, duoi file, bo qua thu muc con, luat)
    ("dashboard", {".html", ".js", ".json", ".css"}, {"vendor", "fonts", "logos", "voices"}, RULES_UI),
    ("server", {".py"}, {"cache", "__pycache__"}, RULES_PY),
]
# File le o thu muc goc.
SINGLE_FILES = [("env.example", RULES_PY)]


def main() -> int:
    changed_files = 0
    changed_hits = 0
    jobs = [(ROOT / f, rules) for f, rules in SINGLE_FILES]
    for folder, exts, skip, rules in TARGETS:
        base = ROOT / folder
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix not in exts or p.name in SKIP_FILES:
                continue
            if any(part in skip for part in p.relative_to(base).parts[:-1]):
                continue
            jobs.append((p, rules))
    for p, rules in jobs:
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        new = text
        hits = 0
        for pat, rep in rules:
            new, n = pat.subn(rep, new)
            hits += n
        if new != text:
            p.write_text(new, encoding="utf-8")
            changed_files += 1
            changed_hits += hits
    print(f"FRIDAY OS rebrand: {changed_hits} cho doi trong {changed_files} file")
    apply_colors()
    apply_theme()
    copy_logos()
    apply_patches()
    return 0


def copy_logos() -> None:
    """Chep logo FRIDAY (friday/brand/dashboard/*.png, do make_logo.py ve) de len logo cua ban goc."""
    import shutil
    src = ROOT / "friday" / "brand" / "dashboard"
    n = 0
    for f in sorted(src.glob("*.png")):
        dst = ROOT / "dashboard" / f.name
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            shutil.copyfile(f, dst)
            n += 1
    if n:
        print(f"FRIDAY OS logo: chep {n} anh vao dashboard/")


# Mau cam cua ban goc viet cung trong CSS/JS (ngoai bien mau) -> vang Trusted Mentor.
# Bo qua pet.js (bang mau "cam" la mot lua chon cua linh vat), docs/ va voice-test.html.
_ORANGE_HEX = {
    "#ff7a3c": "#c9a46c", "#e85d1f": "#b49060", "#ff6b2b": "#b49060", "#ff8243": "#c9a46c",
    "#f97316": "#b49060", "#ea580c": "#9c7a48", "#c2410c": "#8a6a38", "#b4430d": "#7a5a2c",
    "#ffab81": "#d9b47e", "#ff9d6b": "#d9b47e",
}
COLOR_RULES = [(re.compile(re.escape(k), re.I), v) for k, v in _ORANGE_HEX.items()] + [
    # rgba cam: do 230-255, xanh la 90-139, xanh duong 0-69
    (re.compile(r"rgba\(\s*2(?:3\d|4\d|5[0-5])\s*,\s*(?:9\d|1[0-3]\d)\s*,\s*(?:\d|[1-6]\d)\s*,(\s*[0-9.]+\s*)\)"),
     r"rgba(180, 144, 96,\1)"),
]
COLOR_SKIP = {"pet.js", "voice-test.html"}


def apply_colors() -> None:
    base = ROOT / "dashboard"
    total = 0
    for p in list(base.glob("*.css")) + list(base.glob("*.js")):
        if p.name in COLOR_SKIP:
            continue
        text = p.read_text(encoding="utf-8")
        new = text
        if p.name == "style.css" and THEME_START in new:
            head, tail = new.split(THEME_START, 1)
        else:
            head, tail = new, None
        for pat, rep in COLOR_RULES:
            head, n = pat.subn(rep, head)
            total += n
        new = head if tail is None else head + THEME_START + tail
        if new != text:
            p.write_text(new, encoding="utf-8")
    if total:
        print(f"FRIDAY OS colors: doi {total} cho mau cam viet cung sang vang")


# Va nho dung cho: (file, chuoi cu, chuoi moi, ly do). Ban goc doi dong nay thi script bao
# "KHONG TIM THAY" de nguoi cap nhat sua lai, khong am tham bo qua.
PATCHES = [
    ("dashboard/pet.js",
     'var MAC_DINH = { enabled: true, shape: "star"',
     'var MAC_DINH = { enabled: false, shape: "star"',
     "tat linh vat ngoi sao cam mac dinh: no de len logo FRIDAY o goc trai"),
    # "Friday" dai hon "Javis" 1 ky tu nen 3 cau vuot 100 ky tu (quy uoc: cau dai phai gap vao nut (i)).
    ("dashboard/i18n/vi.json",
     "trên chính máy chạy Friday, hoặc cho tên miền của bạn dùng HTTPS.",
     "trên chính máy chạy Friday, hoặc cho tên miền dùng HTTPS.",
     "rut gon cau app.mic_insecure_fix duoi 100 ky tu"),
    ("dashboard/i18n/vi.json",
     "file đích đã có nội dung khác, Friday giữ nguyên file đó.",
     "file đích đã có nội dung khác nên Friday giữ nguyên.",
     "rut gon cau resonance.a4_approved_draft_conflict duoi 100 ky tu"),
    ("dashboard/i18n/vi.json",
     "MCP của Friday. Hợp nếu bạn đã có gói ChatGPT.",
     "MCP của Friday. Hợp nếu đã có gói ChatGPT.",
     "rut gon cau wz.prov_gpt duoi 100 ky tu"),
    # Nut "Cap nhat" trong app: dung friday/update.sh thay cho git merge thuong (merge thuong
    # xung dot vi rebrand.py doi hang nghin dong). Script tu tra ve ban cu neu hong.
    ("server/updater.py",
     "    reapplies its stash. If abort fails, leave the backup untouched for manual recovery.\n    \"\"\"\n",
     "    reapplies its stash. If abort fails, leave the backup untouched for manual recovery.\n    \"\"\"\n"
     "    # FRIDAY OS: lay ban moi bang friday/update.sh (khong xung dot, tu ap lai FRIDAY).\n"
     "    _friday = ROOT / \"friday\" / \"update.sh\"\n"
     "    if _friday.exists():\n"
     "        return run([\"bash\", str(_friday)]), True\n",
     "nut Cap nhat trong app goi friday/update.sh"),
    # Mau thanh cua so (app cai bang Chrome, dien thoai) khop nen dau trang (--bg2) cua FRIDAY.
    ("dashboard/theme.js",
     'm.setAttribute("content", light ? "#ffffff" : "#181822");',
     'm.setAttribute("content", light ? "#fffdf8" : "#18211f");',
     "mau thanh cua so theo bang mau FRIDAY"),
    ("dashboard/index.html",
     '<meta name="theme-color" content="#ffffff">',
     '<meta name="theme-color" content="#fffdf8">',
     "mau thanh cua so luc mo app"),
    ("dashboard/manifest.json",
     '"background_color": "#ffffff",\n  "theme_color": "#ffffff",',
     '"background_color": "#f6f1e6",\n  "theme_color": "#fffdf8",',
     "mau man hinh khoi dong va thanh cua so cua app cai tren may"),
    # Anh bieu tuong phat voi "max-age 1 nam, immutable": cung dia chi ?v=3 thi Chrome giu mai
    # anh Javis cu (anh Viet Anh gap 14/11/2026 khi cai app). Doi ?v de Chrome tai anh FRIDAY.
    ("dashboard/manifest.json",
     '"src": "/static/icon-192.png?v=3"', '"src": "/static/icon-192.png?v=friday1"',
     "bo nho dem anh bieu tuong 192"),
    ("dashboard/manifest.json",
     '"src": "/static/icon-512.png?v=3"', '"src": "/static/icon-512.png?v=friday1"',
     "bo nho dem anh bieu tuong 512"),
    ("dashboard/index.html",
     '<link rel="manifest" href="/static/manifest.json?v=5">',
     '<link rel="manifest" href="/static/manifest.json?v=friday1">',
     "bo nho dem manifest"),
]


def apply_patches() -> None:
    for rel, old, new, why in PATCHES:
        p = ROOT / rel
        text = p.read_text(encoding="utf-8")
        if new in text:
            continue
        if old not in text:
            print(f"!! KHONG TIM THAY cho va trong {rel} ({why}) - ban goc da doi, can sua PATCHES")
            continue
        p.write_text(text.replace(old, new, 1), encoding="utf-8")
        print(f"FRIDAY OS patch: {rel} - {why}")


THEME_START ="/* >>> FRIDAY OS theme (friday/theme.css) >>> */"
THEME_END = "/* <<< FRIDAY OS theme <<< */"


def apply_theme() -> None:
    """Chen (hoac cap nhat) bang mau FRIDAY vao cuoi dashboard/style.css."""
    style = ROOT / "dashboard" / "style.css"
    theme = (ROOT / "friday" / "theme.css").read_text(encoding="utf-8").strip()
    css = style.read_text(encoding="utf-8")
    block = f"{THEME_START}\n{theme}\n{THEME_END}\n"
    if THEME_START in css:
        head, rest = css.split(THEME_START, 1)
        tail = rest.split(THEME_END, 1)[1].lstrip("\n") if THEME_END in rest else ""
        new = head + block + tail
    else:
        new = css.rstrip("\n") + "\n\n" + block
    if new != css:
        style.write_text(new, encoding="utf-8")
        print("FRIDAY OS theme: da cap nhat dashboard/style.css")


if __name__ == "__main__":
    sys.exit(main())
