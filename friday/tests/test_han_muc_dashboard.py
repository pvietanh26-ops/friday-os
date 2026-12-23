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

import json  # noqa: E402

vi = json.loads((ROOT / "dashboard" / "i18n" / "vi.json").read_text(encoding="utf-8"))
en = json.loads((ROOT / "dashboard" / "i18n" / "en.json").read_text(encoding="utf-8"))
KHOA = ["page.han_muc.label", "han_muc.het", "han_muc.het_chi_tiet", "han_muc.tieu", "han_muc.mua_con", "han_muc.don_vi"]
check("nhan thanh ben lay qua tu dien", 'get label() { return t("page.han_muc.label"); }' in console and 'label: "Hạn mức"' not in console)
check("tu dien vi co du khoa", all(k in vi for k in KHOA) and vi.get("page.han_muc.label") == "Hạn mức")
check("tu dien en co du khoa", all(k in en for k in KHOA))
check("rebrand.py dat lai khoa vao vi.json va en.json", rebrand.count('"han_muc.tieu"') >= 2 and rebrand.count('"page.han_muc.label"') >= 3)

if fails:
    print(f"\n{len(fails)} FAIL")
    sys.exit(1)
print("\nTat ca dat")
