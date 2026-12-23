"""FRIDAY OS - loi vao plugin Han muc tren giao dien chinh (anh Viet Anh duyet 23/12/2026).

    .venv/bin/python friday/tests/test_han_muc_dashboard.py

Kiem cay ma da mang du: muc "Han muc" tren thanh ben, script vien han muc nap trong index.html, ban chep
dashboard/friday-han-muc.js trung ban goc, kieu cua vien nam trong style.css, va cac muc nay co trong
friday/rebrand.py de friday/update.sh dat lai sau moi lan cap nhat.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


console = (ROOT / "dashboard" / "console.js").read_text(encoding="utf-8")
index = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
style = (ROOT / "dashboard" / "style.css").read_text(encoding="utf-8")
goc = ROOT / "friday" / "brand" / "dashboard" / "friday-han-muc.js"
chep = ROOT / "dashboard" / "friday-han-muc.js"
rebrand = (ROOT / "friday" / "rebrand.py").read_text(encoding="utf-8")

check("thanh ben co muc han_muc", 'id: "han_muc"' in console and '"/ext/friday-han-muc/"' in console)
check("muc han_muc nam trong nhom", '"zalo_auto", "han_muc", "skills"' in console)
check("index.html nap friday-han-muc.js", '<script src="/static/friday-han-muc.js?v=1"></script>' in index)
check("ban chep trung ban goc", chep.exists() and chep.read_bytes() == goc.read_bytes())
check("style.css co kieu vien", ".fhm-vien" in style)
check("rebrand.py mang cac muc", rebrand.count("friday-han-muc") >= 3)

if fails:
    print(f"\n{len(fails)} FAIL")
    sys.exit(1)
print("\nTat ca dat")
