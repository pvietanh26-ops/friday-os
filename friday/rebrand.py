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
# "Javis Core" luu trong du lieu, ten san pham tra phi cua tac gia "Javis Business", va tu sua loi nghe giong noi ("Jarvis -> Javis").
# Doi tran lan lam hong 88 bai kiem thu (14/11/2026). Nen chi doi khi chac la chu hien thi:
# khong dinh voi / \ - _ . va khong phai "Javis Core".
# Them: "Javis:" la dau khoi giao thuc ("[FILE ĐANG MỞ trong trình sửa của Javis: ...]") do
# giao dien tao ra va may chu doc lai, doi mot ben la hong.
# Dau cham cuoi cau ("... voi Javis.") van doi; chi chan "Javis.ten" (dau cham dinh lien chu).
SAFE_JAVIS = re.compile(r"(?<![/\\\-_.\w])Javis(?![/\\\-_:\w]|\.\w| Core| Business)")

# File giu nguyen hoan toan:
# - image_gen.py: nhan tac gia goc gan vao anh (ton trong ghi cong tac gia).
# - transcript_fix.py, nghe_sua.py: luat sua loi nghe "Jarvis -> Javis" cua giong noi; doi tran
#   lan se thanh "Jarvis OS -> FRIDAY OS" (sai). Goi giong bang ten Friday lam rieng sau.
# - claude_sdk_engine.py: tac gia khoa file nay bang ma bam (bang chung kiem dinh native, PROFILE_SOURCES);
#   doi mot chu la 3 bai kiem thu do va che do Claude native tren Windows tu choi chay (11/12/2026).
SKIP_FILES = {"image_gen.py", "transcript_fix.py", "nghe_sua.py", "claude_sdk_engine.py"}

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
    apply_server_messages()
    apply_scripts()
    apply_colors()
    apply_theme()
    copy_logos()
    apply_github_page()
    apply_patches()
    return 0


# Script cai dat / bat tat o thu muc goc (Windows .bat .ps1 .vbs, Mac/Linux .sh .command): chi doi
# chu tren DONG IN RA MAN HINH (echo, title, Write-Host, ok/warn/err...), bo qua dong chu thich.
# Ten file (javis-autostart.bat, start-javis.vbs, javis.log, "JAVIS OS.lnk"), bien JAVIS_* va ten
# dich vu (com.javis.os, JavisOS) giu nguyen vi Windows/launchd tim theo dung ten do.
# Doc/ghi bang bytes de giu nguyen xuong dong CRLF cua file Windows (17/11/2026).
SCRIPT_GLOBS = ["*.bat", "*.ps1", "*.vbs", "*.sh", "*.command"]
_SCRIPT_COMMENT = re.compile(r"^\s*(?:REM\b|rem\b|::|#|')")
_SCRIPT_SHOW = re.compile(
    r"\b(?:echo|title|Write-Host|Write-Warning|Line|Ok|Warn|Err|Step|Say|MsgBox|Popup|log|ok|warn|err|printf)\b")
_SCRIPT_RULES = [
    (re.compile(r"\bJAVIS OS\b(?!\.(?:lnk|bat|command))"), "FRIDAY OS"),
    (re.compile(r"\bJavis OS\b(?!\.(?:lnk|bat|command))"), "FRIDAY OS"),
    (SAFE_JAVIS, "Friday"),
]


def apply_scripts() -> None:
    hits = files = 0
    for p in sorted({q for g in SCRIPT_GLOBS for q in ROOT.glob(g)}):
        try:
            text = p.read_bytes().decode("utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        out = []
        for line in text.splitlines(keepends=True):
            if not _SCRIPT_COMMENT.match(line) and _SCRIPT_SHOW.search(line):
                for pat, rep in _SCRIPT_RULES:
                    line, n = pat.subn(rep, line)
                    hits += n
            out.append(line)
        new = "".join(out)
        if new != text:
            p.write_bytes(new.encode("utf-8"))
            files += 1
    print(f"FRIDAY OS script cai dat: {hits} cho doi trong {files} file")


MSG_FUNCS = {"chu", "_chu"}   # localefmt.chu("tieng Viet", "English") va ban rut gon _chu(...)


def _rebrand_msg_calls(src: str) -> tuple[str, int]:
    """Doi "Javis" -> "Friday" CHI trong chuoi la tham so cua chu(...)/_chu(...): do la cau may
    chu hien cho nguoi dung ("Javis dang suy nghi...", loi, huong dan). Duong dan, khoa du lieu,
    ten doi tac nam ngoai cac loi goi nay nen khong bi dong toi; ben trong van giu luat SAFE_JAVIS
    (khong doi "Javis/...", "Javis Core", "Javis:")."""
    import io
    import tokenize
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return src, 0
    lines = src.splitlines(keepends=True)
    starts = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))
    edits = []
    depth = 0          # do sau ngoac ke tu "(" cua chu(...); 0 = khong o trong loi goi nao
    i = 0
    str_types = {tokenize.STRING} | ({tokenize.FSTRING_MIDDLE} if hasattr(tokenize, "FSTRING_MIDDLE") else set())
    while i < len(toks):
        t = toks[i]
        if depth == 0:
            if (t.type == tokenize.NAME and t.string in MSG_FUNCS and i + 1 < len(toks)
                    and toks[i + 1].type == tokenize.OP and toks[i + 1].string == "("):
                depth = 1
                i += 2
                continue
        else:
            if t.type == tokenize.OP and t.string in "([{":
                depth += 1
            elif t.type == tokenize.OP and t.string in ")]}":
                depth -= 1
            elif t.type in str_types and "Javis" in t.string:
                new = SAFE_JAVIS.sub("Friday", t.string)
                if new != t.string:
                    a = starts[t.start[0] - 1] + t.start[1]
                    b = starts[t.end[0] - 1] + t.end[1]
                    edits.append((a, b, new))
        i += 1
    for a, b, new in sorted(edits, reverse=True):
        src = src[:a] + new + src[b:]
    return src, len(edits)


def apply_server_messages() -> None:
    base = ROOT / "server"
    total = 0
    for p in base.rglob("*.py"):
        rel = p.relative_to(base).parts
        if p.name in SKIP_FILES or any(x in ("cache", "__pycache__") for x in rel[:-1]):
            continue
        text = p.read_text(encoding="utf-8")
        new, n = _rebrand_msg_calls(text)
        if new != text:
            p.write_text(new, encoding="utf-8")
            total += n
    if total:
        print(f"FRIDAY OS server messages: doi {total} cau hien cho nguoi dung")


def copy_logos() -> None:
    """Chep logo FRIDAY (friday/brand/dashboard/*.png, do make_logo.py xuat tu bo nhan dien FRIDAY) de len logo cua ban goc."""
    import shutil
    src = ROOT / "friday" / "brand" / "dashboard"
    n = 0
    for f in sorted([*src.glob("*.png"), *src.glob("*.js")]):  # .js: man chao friday-welcome.js
        dst = ROOT / "dashboard" / f.name
        if not dst.exists() or dst.read_bytes() != f.read_bytes():
            shutil.copyfile(f, dst)
            n += 1
    if n:
        print(f"FRIDAY OS logo: chep {n} anh vao dashboard/")


# Trang gioi thieu tren GitHub (anh Viet Anh 25/12/2026). GitHub hien .github/README.md TRUOC README.md o goc, nen trang
# cua FRIDAY nam o do va README.md cua tac gia (nhieu bai kiem thu doc) chi them mot khung chi duong o dau.
# Nguon de sua: friday/trang-github.md. Hai thu muc cung mot cap nen link "../" dung nhu nhau.
README_NOTE_START = "<!-- FRIDAY OS note -->"
README_NOTE_END = "<!-- /FRIDAY OS note -->"
README_NOTE = f"""{README_NOTE_START}
> [!IMPORTANT]
> **This repository is FRIDAY OS**, a separate Vietnamese edition of Javis OS. To install FRIDAY, follow
> [.github/README.md](.github/README.md). The page below is the original Javis OS README: its commands, installers and
> Docker files install Javis OS, not FRIDAY.
{README_NOTE_END}

"""


def apply_github_page() -> None:
    src = (ROOT / "friday" / "trang-github.md").read_text(encoding="utf-8")
    dst = ROOT / ".github" / "README.md"
    if not dst.exists() or dst.read_text(encoding="utf-8") != src:
        dst.write_text(src, encoding="utf-8")
        print("FRIDAY OS: da cap nhat trang gioi thieu .github/README.md")
    root = ROOT / "README.md"
    text = root.read_text(encoding="utf-8")
    body = text.split(README_NOTE_END, 1)[1].lstrip("\n") if text.startswith(README_NOTE_START) else text
    if README_NOTE + body != text:
        root.write_text(README_NOTE + body, encoding="utf-8")
        print("FRIDAY OS: da them khung chi duong vao README.md")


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
    # Ten hien thi cua goi Gate (anh Viet Anh giao 28/12/2026: "doi ten Javis Gate thanh Friday Gate"). Ten nam trong goi
    # va danh muc Store cua tac gia, moi lan cap nhat goi la ghi de, nen doi luc DOC ra chu khong sua trong goi. Ma goi
    # `javis.gate`, duong /ext/javis-gate/ va loi goi MCP giu nguyen: ket noi cua Claude/ChatGPT dua vao chung.
    # Test: friday/tests/test_ten_friday_gate.py.
    ("server/packs.py",
     'def installed() -> list:\n'
     '    """Danh sách gói đã cài, kèm lý do nếu cái nào không nạp được."""\n'
     '    return [dict(p) for p in _quet()[0]]\n',
     '# FRIDAY OS 2026-12-28: packs whose shown name and description say Friday instead of Javis (pack id and plugin slug).\n'
     '# Display only: ids, addresses, data and the pack files stay as the Store ships them.\n'
     'FRIDAY_TEN = {"javis.gate", "javis-gate"}\n'
     '_FRIDAY_JAVIS = re.compile(r"(?<![/\\\\\\-_.\\w])Javis(?![/\\\\\\-_:\\w]|\\.\\w| Core| Business)")\n'
     '\n'
     '\n'
     'def friday_ten(ma: str, v):\n'
     '    """The text (or the {language: text} map) to show for pack or plugin `ma`; unchanged when `ma` is not in the list."""\n'
     '    if ma not in FRIDAY_TEN:\n'
     '        return v\n'
     '    if isinstance(v, dict):\n'
     '        return {k: friday_ten(ma, x) for k, x in v.items()}\n'
     '    return _FRIDAY_JAVIS.sub("Friday", v) if isinstance(v, str) else v\n'
     '\n'
     '\n'
     'def installed() -> list:\n'
     '    """Danh sách gói đã cài, kèm lý do nếu cái nào không nạp được."""\n'
     '    return [{**p, **{k: friday_ten(p.get("id"), p[k]) for k in ("name", "description") if k in p}} for p in _quet()[0]]\n',
     "ten Friday Gate: ham doi ten va goi da cai"),
    ("server/routes/packs.py",
     '        for g in d.get("packs") or []:\n'
     '            hang = da_cai.get(g["id"])\n',
     '        for g in d.get("packs") or []:\n'
     '            g.update({k: packs.friday_ten(g["id"], g[k]) for k in ("name", "description") if k in g})   # FRIDAY OS: Friday Gate\n'
     '            hang = da_cai.get(g["id"])\n',
     "ten Friday Gate: the trong Store"),
    ("server/pack_updates.py",
     '    names = g.get("name") or {}\n',
     '    import packs\n'
     '    names = packs.friday_ten(g.get("id"), g.get("name")) or {}   # FRIDAY OS: Friday Gate\n',
     "ten Friday Gate: thong bao ban moi"),
    ("server/pack_install.py",
     '        "id": pid, "name": ban["name"], "description": ban["description"],\n',
     '        "id": pid, "name": packs.friday_ten(pid, ban["name"]),   # FRIDAY OS: Friday Gate\n'
     '        "description": packs.friday_ten(pid, ban["description"]),\n',
     "ten Friday Gate: man hinh dong y cai"),
    ("server/plugins_host.py",
     '            "slug": slug, "name": _theo_ngon_ngu(manifest, "name", name), "source": source,\n'
     '            "description": _theo_ngon_ngu(manifest, "description", manifest.get("description", "")),\n',
     '            "slug": slug, "name": _friday_ten(slug, _theo_ngon_ngu(manifest, "name", name)), "source": source,\n'
     '            "description": _friday_ten(slug, _theo_ngon_ngu(manifest, "description", manifest.get("description", ""))),\n',
     "ten Friday Gate: trang Plugin"),
    ("server/plugins_host.py",
     'def _theo_ngon_ngu(manifest: dict, khoa: str, goc: str) -> str:\n',
     'def _friday_ten(slug: str, v):\n'
     '    """FRIDAY OS: the shown name of the Gate says Friday (packs.friday_ten)."""\n'
     '    import packs\n'
     '    return packs.friday_ten(slug, v)\n'
     '\n'
     '\n'
     'def _theo_ngon_ngu(manifest: dict, khoa: str, goc: str) -> str:\n',
     "ten Friday Gate: ham cho trang Plugin"),
    ("server/main.py",
     '    if isinstance(kq, Response):\n'
     '        return kq\n'
     '    if isinstance(kq, (dict, list)):\n'
     '        return JSONResponse(kq)\n'
     '    if isinstance(kq, str):\n',
     '    # FRIDAY OS 2026-12-28: the Gate\'s own pages (settings, sign in, Allow) say Friday. HTML only, so what an outside AI\n'
     '    # exchanges with the Gate (JSON, tokens, redirects) goes out untouched.\n'
     '    if (type(kq) is HTMLResponse and lp.slug in packs.FRIDAY_TEN and kq.charset == "utf-8"):\n'
     '        kq.body = packs.friday_ten(lp.slug, kq.body.decode("utf-8")).encode("utf-8")\n'
     '        kq.headers["content-length"] = str(len(kq.body))\n'
     '    if isinstance(kq, Response):\n'
     '        return kq\n'
     '    if isinstance(kq, (dict, list)):\n'
     '        return JSONResponse(kq)\n'
     '    if isinstance(kq, str):\n',
     "ten Friday Gate: trang rieng cua Gate"),
    ("server/chat_bridge.py",
     'The owner can raise it on the Javis Gate page in Javis "\n'
     '                "(Plugins, Javis Gate, Open page).")',
     'The owner can raise it on the Friday Gate page in Friday "\n'
     '                "(Plugins, Friday Gate, Open page).")',
     "ten Friday Gate: loi bao thieu quyen"),
    ("server/gate_brain.py",
     '    return ("(Javis Gate could not tell',
     '    return ("(Friday Gate could not tell',
     "ten Friday Gate: loi bao chua ro brain"),
    # Giay phep MIT: giu nguyen dong cua tac gia goc, them dong cho phan FRIDAY OS (anh chon cach 1, 15/11/2026).
    ("LICENSE",
     "Copyright (c) 2026 Nguyễn Minh Quý (blogminhquy)\n",
     "Copyright (c) 2026 Nguyễn Minh Quý (blogminhquy)\n"
     "Copyright (c) 2026 Phạm Việt Anh (FRIDAY OS)\n",
     "them dong ban quyen FRIDAY OS, giu dong tac gia goc"),
    # Ban sang: nen giay kem FRIDAY dam hon nen nga goc nen 7/12 mau nhom do thi nao chi con 3,6-4,4:1.
    # Lam dam cung sac de moi mau >= 4,7:1 tren #f6f1e6 (15/11/2026).
    ("dashboard/graph.js",
     'const CAT_COLORS_LIGHT = ["#4a52c9", "#0f8f63", "#b46a10", "#c93b62", "#1668c4", "#7340c9",\n'
     '  "#96760a", "#0e8b81", "#a83c95", "#3e8f22", "#c9551f", "#5a688a"];',
     'const CAT_COLORS_LIGHT = ["#4a52c9", "#0d7a54", "#9b5b0e", "#bf385d", "#1668c4", "#7340c9",\n'
     '  "#846809", "#0c786f", "#a83c95", "#357a1d", "#b14b1b", "#5a688a"];',
     "lam dam bang mau nhom do thi nao o ban sang"),
    # Dien thoai: bo khoa thu phong (WCAG 1.4.4); o nhap >= 16px trong theme.css de iPhone khong tu phong.
    ("dashboard/index.html",
     'content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover',
     'content="width=device-width, initial-scale=1.0, viewport-fit=cover',
     "cho phep phong to tren dien thoai"),
    # Man chao khung chat trong (friday/brand/dashboard/friday-welcome.js).
    ("dashboard/index.html",
     '  <script defer src="/static/vendor/alpinejs-3.14.1.min.js?v=1"></script>\n</body>',
     '  <script defer src="/static/vendor/alpinejs-3.14.1.min.js?v=1"></script>\n  <script src="/static/friday-welcome.js?v=1"></script>\n</body>',
     "nap man chao FRIDAY"),
    # Thanh ben: bam ten nhom la toi trang chinh cua nhom, nhieu nhom mo cung luc (anh chon cach 3, 15/11/2026).
    ("dashboard/console.js",
     '      isOpen(label) {\n'
     '        const g = railGroupByLabel(label);\n'
     '        return !!g && this.opened === g.id;\n'
     '      },\n'
     '      toggleGroup(label, force) {\n'
     '        const g = railGroupByLabel(label);\n'
     '        if (!g) return;\n'
     '        const open = force === undefined ? !this.isOpen(label) : !!force;\n'
     '        if (open) { if (this.opened !== g.id) this.setOpen(g.id); }\n'
     '        else if (this.opened === g.id) this.setOpen("");\n'
     '      },\n'
     '      setOpen(id) {\n'
     '        this.opened = id;\n'
     '        try { localStorage.setItem(RAIL_OPEN_KEY, id); } catch (e) {}\n'
     '      },\n',
     '      isOpen(label) {\n'
     '        const g = railGroupByLabel(label);\n'
     '        return !!g && this.openList.includes(g.id);\n'
     '      },\n'
     '      toggleGroup(label, force) {\n'
     '        const g = railGroupByLabel(label);\n'
     '        if (!g) return;\n'
     '        const open = force === undefined ? !this.isOpen(label) : !!force;\n'
     '        if (!open) {\n'
     '          this.openList = this.openList.filter(id => id !== g.id);\n'
     '          this.setOpen(this.opened === g.id ? "" : this.opened);\n'
     '          return;\n'
     '        }\n'
     '        this.setOpen(g.id);\n'
     '        if (force !== undefined) return;   // lenh giong noi: chi mo nhom, khong doi trang\n'
     '        const row = (this.groups || []).find(x => x.label === label);\n'
     '        const first = row && row.items.find(it => !it.launch && !it.locked);\n'
     '        if (first && !row.items.some(it => it.id === this.active)) this.go(first.id);\n'
     '      },\n'
     '      setOpen(id) {\n'
     '        this.opened = id;\n'
     '        if (id && !this.openList.includes(id)) this.openList = this.openList.concat([id]);\n'
     '        try {\n'
     '          localStorage.setItem(RAIL_OPEN_KEY, id);\n'
     '          localStorage.setItem("friday.rail.open_ids", JSON.stringify(this.openList));\n'
     '        } catch (e) {}\n'
     '      },\n',
     "thanh ben: mo nhieu nhom, bam ten nhom la toi trang"),
    ("dashboard/console.js",
     '      opened: railOpenSaved(),   // id of the one open group, "" when every group is folded\n',
     '      opened: railOpenSaved(),   // id of the one open group, "" when every group is folded\n'
     '      // FRIDAY OS (15/11/2026, viet lai 24/12/2026 cho ban goc 0.792): mo nhieu nhom cung luc va nho qua localStorage;\n'
     '      // bam ten nhom dang dong thi mo nhom VA di toi trang dau cua nhom (1 lan bam la toi). Bam nhom dang mo thi dong.\n'
     '      openList: (() => {\n'
     '        try {\n'
     '          const v = JSON.parse(localStorage.getItem("friday.rail.open_ids") || "null");\n'
     '          if (Array.isArray(v)) return v.filter(id => RAIL_GROUPS.some(g => g.id === id));\n'
     '        } catch (e) {}\n'
     '        return [railOpenSaved()].filter(Boolean);\n'
     '      })(),\n',
     "thanh ben: danh sach nhom dang mo"),
    ("dashboard/console.js",
     'if (g && this.opened !== g.id) this.setOpen(g.id); },\n',
     'if (g && !this.isOpen(label)) this.setOpen(g.id); },   // FRIDAY: khong tu dong nhom khac\n',
     "thanh ben: mo trang khong dong nhom khac"),
    # Ghi cong dung: ban goc ghi "by Javis Foundation", qua buoc doi ten thanh "by Friday Foundation" la sai tac gia.
    ("dashboard/index.html",
     'rel="noopener">by Friday Foundation</a>',
     'rel="noopener" data-i18n="rail.based_on">dựa trên JavisOS</a>',
     "ghi cong tac gia goc o chan thanh ben"),
    # Chu "dua tren JavisOS" di qua tu dien (test_i18n doi moi chu tieng Viet trong index.html co data-i18n).
    ("dashboard/i18n/vi.json",
     '  "page.share.label": "Chia sẻ",\n',
     '  "page.share.label": "Chia sẻ",\n'
     '  "rail.based_on": "dựa trên JavisOS",\n',
     "tu dien: dong ghi cong tac gia goc"),
    ("dashboard/i18n/en.json",
     '  "page.share.label": "Sharing",\n',
     '  "page.share.label": "Sharing",\n'
     '  "rail.based_on": "based on JavisOS",\n',
     "tu dien: dong ghi cong tac gia goc (en)"),
    # O nhap: Friday xung "em", cau goi y khong dung "toi" nua.
    ("dashboard/i18n/vi.json",
     '"bar.input_ph": "Bạn muốn tôi làm điều gì?",',
     '"bar.input_ph": "Bạn cần Friday làm gì?",',
     "cau goi y o nhap"),
    ("dashboard/i18n/en.json",
     '"bar.input_ph": "What would you like me to do?",',
     '"bar.input_ph": "What should Friday do?",',
     "cau goi y o nhap (en)"),
    ("dashboard/index.html",
     'placeholder="Bạn muốn tôi làm điều gì?" data-i18n-ph="bar.input_ph"',
     'placeholder="Bạn cần Friday làm gì?" data-i18n-ph="bar.input_ph"',
     "cau goi y o nhap (html)"),
    ("dashboard/i18n/vi.json",
     '"mchat.input_ph_short": "Bạn muốn tôi làm điều gì?",',
     '"mchat.input_ph_short": "Bạn cần Friday làm gì?",',
     "cau goi y o nhap tren dien thoai"),
    ("dashboard/i18n/en.json",
     '"mchat.input_ph_short": "What would you like me to do?",',
     '"mchat.input_ph_short": "What should Friday do?",',
     "cau goi y o nhap tren dien thoai (en)"),
    # Chan file trang thai chua co trong .gitignore ban goc (anh chon dua len GitHub rieng tu, 16/11/2026).
    (".gitignore",
     "server/settings.json\n",
     "server/settings.json\n" + '# FRIDAY OS: file trang thai may chu ban goc chua chan (tranh lo du lieu khi day len GitHub)\nserver/account_rest.json\nserver/agent_notify.json\nserver/avatars/\nserver/cache/\nserver/codex_instr_threads.json\nserver/connect_smoke.json\nserver/customer_profile_cwd/\nserver/github_stars.json\nserver/github_work.db*\nserver/incident_cwd/\nserver/incidents.json\nserver/javis_core.json\nserver/job_marks.sqlite3*\nserver/learned_mirror.json\nserver/news_read.json\nserver/next_prompt_cwd/\nserver/plan_limits.json\nserver/scorecard.sqlite3*\nserver/sdk-update.json\nserver/tg_sid.json\nserver/tool-pins.json\nserver/tool_result_sizes.jsonl\nserver/tool_results.sqlite3*\nserver/webhook_events.sqlite3*\nserver/zalo-personal-self-ids.json\nserver/loop_beat.json\n# FRIDAY OS: trang Phong dieu hanh rieng cua anh Viet Anh, khong dua len kho chung\nfriday/ceo.css\nfriday/brand/dashboard/friday-ceo.js\ndashboard/friday-ceo.js\n',
     "chan file trang thai khi day len GitHub"),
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
    # friday2 (19/12/2026): logo bong hoa cua bo nhan dien FRIDAY thay vong but long.
    ("dashboard/manifest.json",
     '"src": "/static/icon-192.png?v=3"', '"src": "/static/icon-192.png?v=friday2"',
     "bo nho dem anh bieu tuong 192"),
    ("dashboard/manifest.json",
     '"src": "/static/icon-512.png?v=3"', '"src": "/static/icon-512.png?v=friday2"',
     "bo nho dem anh bieu tuong 512"),
    # Khung chat trong: anh hoa FRIDAY thay ngoi sao (logo.svg giu nguyen, linh vat va bai kiem thu cua ban goc dung).
    ("dashboard/console.js",
     'id="chatHello"><img src="/static/logo.svg" alt="">',
     'id="chatHello"><img src="/static/logo.png?v=friday2" alt="">',
     "loi chao khung chat: hoa FRIDAY"),
    # Hop thu bot nhan ra tin thoai qua loi dan may chu ghi (server/stt.py: "Javis da nghe thanh chu..."). Loi dan do giu
    # chu Javis, con luat doi ten lam bieu thuc o day thanh "Friday": khong khop nua va loi dan noi bo lo ra (24/12/2026).
    ("dashboard/ht-media.js",
     "qua .+?\\. Friday |", "qua .+?\\. (?:J\\u0061vis|Friday) |",
     "hop thu bot: nhan loi dan tin thoai voi ca hai ten (1/2)"),
    ("dashboard/ht-media.js",
     "(?:\\. Friday| nh\\u01b0ng Friday|", "(?:\\. (?:J\\u0061vis|Friday)| nh\\u01b0ng (?:J\\u0061vis|Friday)|",
     "hop thu bot: nhan loi dan tin thoai voi ca hai ten (2/2)"),
    ("dashboard/manifest.json",
     '/static/icon-maskable-192.png?v=1"', '/static/icon-maskable-192.png?v=friday1"',
     "bo nho dem anh bieu tuong Android 192"),
    ("dashboard/manifest.json",
     '/static/icon-maskable-512.png?v=1"', '/static/icon-maskable-512.png?v=friday1"',
     "bo nho dem anh bieu tuong Android 512"),
    ("dashboard/index.html",
     '<link rel="manifest" href="/static/manifest.json?v=6">',
     '<link rel="manifest" href="/static/manifest.json?v=107">',
     "bo nho dem manifest"),
    # Trang thong ke viec ve logo ngoi sao cam cua Javis (dashboard/logo.svg). FRIDAY dung bieu tuong
    # app (App-Icon: nen xanh, canh nga) vi logo nam ca tren thanh toi lan the sang: hoa xanh nen
    # trong gan nhu chim tren thanh toi. Giu nguyen logo.svg cho linh vat.
    ("dashboard/tasks-stats.js",
     '\'<img class="ts-logo" src="/static/logo.svg"', '\'<img class="ts-logo" src="/static/icon-192.png?v=friday2"',
     "logo FRIDAY o trang thong ke viec thay ngoi sao cam Javis"),
    # In dam va link nhu Claude / ChatGPT (anh Viet Anh 19/12/2026): ban goc chi cho in dam 1-2 cho,
    # khong dan cach viet link, va ten mien tran khong thanh link. Day la loi dan cho tro ly chinh o
    # khung chat web, bot Telegram va Zalo Bot cua chu (bot khach khong dung cac khoi nay), cong
    # them buoc tu nhan ten mien trong chat-render.js. Gach chan link nam trong friday/theme.css.
    ('dashboard/chat-render.js',
     '  // duoc, khong phai nam sau mot cai the.\n  function mdToHtml(raw, brain, opts) {\n    var truoc = _brainForRender, truocTS = _choTrinhSua, truocTM = _thuMucForRender, truocAV = _anhVForRender;\n',
     '  // duoc, khong phai nam sau mot cai the.\n  // FRIDAY OS: tu nhan ten mien tran (buoc 4c) chi khi KHONG phai trinh sua file. Trinh sua .md truyen\n  // opts.trinhSua hoac opts.thuMuc; o do link tu sinh se bi turndown luu nguoc vao file thanh [x](https://x).\n  var _tenMienTran = true;\n  function mdToHtml(raw, brain, opts) {\n    var truocTMT = _tenMienTran;\n    _tenMienTran = !(opts && (opts.trinhSua || opts.thuMuc !== undefined));\n    try { return _mdToHtmlFriday(raw, brain, opts); }\n    finally { _tenMienTran = truocTMT; }\n  }\n  function _mdToHtmlFriday(raw, brain, opts) {\n    var truoc = _brainForRender, truocTS = _choTrinhSua, truocTM = _thuMucForRender, truocAV = _anhVForRender;\n',
     'chat: tach co tu nhan ten mien tran khoi trinh sua file (.md)'),
    ('dashboard/chat-render.js',
     '    });\n    // 5) bang markdown\n',
     '    });\n    // 4c) FRIDAY OS (19/12/2026, anh Viet Anh: link phai bam duoc nhu Claude / ChatGPT): TEN MIEN TRAN\n    //     khong co http (bando.vietanhmentor.com, www.x.com/abc) -> link https mo tab moi. Chi trong khung\n    //     chat (xem _tenMienTran). Chi nhan duoi quen (.com .net .org .vn .io .info .biz .co) de khong bat\n    //     nham ten file (logo.png, kho.py, README.md, FRIDAY OS.app); dung ngay sau @ (email), / (duong\n    //     dan), chu hay dau cham thi bo qua.\n    if (_tenMienTran) {\n      raw = raw.replace(new RegExp("(^|[\\\\s(])((?:www\\\\.)?(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\\\.)+(?:com|net|org|vn|io|info|biz|co)" +\n        "(?::\\\\d{2,5})?(?:\\\\/[^\\\\s<>()\\\\[\\\\]" + OPEN + CLOSE + "]*)?)(?=$|[\\\\s<>()\\\\[\\\\],;:!?\'\\"]|\\\\.(?:$|\\\\s))", "gi"),\n      function (_m, pre, dom) {\n        var trail = "", tm = /[.,;:!?)\\]}\'"]+$/.exec(dom);\n        if (tm) { trail = tm[0]; dom = dom.slice(0, dom.length - trail.length); }\n        var href = "https://" + dom;\n        return pre + put(\'<a href="\' + esc(href) + \'" title="\' + esc(href) + \'" target="_blank" rel="noopener">\' + esc(dom) + "</a>") + trail;\n      });\n    }\n    // 5) bang markdown\n',
     'chat: ten mien tran (bando.vietanhmentor.com) thanh link bam duoc'),
    ("server/channel_context.py",
     '            "paragraphs to 1-3 sentences, use bullets for 3 or more items; bold only 1-2 conclusions or "\n'
     '            "deciding numbers, not every figure. A long answer with 3 or more distinct parts gets a `###` "\n'
     '            "heading for each.",\n',
     '            "paragraphs to 1-3 sentences, use bullets for 3 or more items. A long answer with 3 or more "\n'
     '            "distinct parts gets a `###` heading for each.",\n'
     '            "- Bold the way Claude and ChatGPT do: wrap `**...**` around what the reader must see at once "\n'
     '            "(the conclusion, the deciding number, what the owner must do or approve, a deadline, a warning, "\n'
     '            "the name of the job or file being discussed), so skimming the bold words alone gives the main "\n'
     '            "points. Usually one bold spot per paragraph or bullet; bold short phrases only, never a whole "\n'
     '            "sentence or paragraph, and not every figure.",\n'
     '            "- Links must always be clickable: write web pages with the full `https://`, preferably as "\n'
     '            "`[readable name](https://...)`; never put a link inside `code` marks and never write a bare "\n'
     '            "domain without `https://`. For files in the brain use a markdown link to the path as usual.",\n',
     "loi dan khung chat web: in dam cho quan trong va link bam duoc nhu Claude/ChatGPT"),
    ("server/channel_context.py",
     '            "- Still lay it out for easy reading within that: 3 or more items get `- ` bullets, bold the "\n'
     '            "numbers and the conclusion, break long passages into lines. The gateway turns a `###` heading "\n',
     '            "- Still lay it out for easy reading within that: 3 or more items get `- ` bullets, bold the "\n'
     '            "key phrases (conclusion, numbers, what to do) but never a whole sentence, write links with the "\n'
     '            "full `https://`, break long passages into lines. The gateway turns a `###` heading "\n',
     "loi dan Telegram: in dam cho then chot, link du https"),
    ("server/channel_context.py",
     '            "- 3 or more items get `- ` bullets for easy reading; bold the numbers and the conclusion. Do "\n'
     '            "not pack many points into one long prose paragraph.",\n',
     '            "- 3 or more items get `- ` bullets for easy reading; bold the key phrases (conclusion, numbers, "\n'
     '            "what to do) but never a whole sentence. Write links with the full `https://` so Zalo makes them "\n'
     '            "clickable. Do not pack many points into one long prose paragraph.",\n',
     "loi dan Zalo Bot: in dam cho then chot, link du https"),
    ("server/context_compiler.py",
     '                    "bullets for 3+ items, bold only 1-2 key points, `###` headings for a long "\n',
     '                    "bullets for 3+ items, bold key points, "\n'
     '                    "links `[name](https://...)`, `###` headings for a long "\n',
     "hop dong capsule khung chat web: in dam cho then chot, link bam duoc"),
    ("server/context_compiler.py",
     '                    "bold the figures; files must go through the gateway.")\n',
     '                    "bold key phrases, full https:// links; files must go through the gateway.")\n',
     "hop dong capsule Telegram: in dam cho then chot, link du https"),
    ('CLAUDE.md',
     '   - **Bold what people scan for**: the key conclusion or one deciding number. At most one or two spots per section; do not bold every number, proper noun, or sentence.\n',
     '   - **Bold what people scan for**: short key phrases (the conclusion, a deciding number, an action, a deadline), about one per paragraph or bullet; never a whole sentence or every number. Links: `[name](https://...)`.\n',
     'CLAUDE.md (luat moi luot chat): in dam cho quan trong va link bam duoc nhu Claude/ChatGPT'),
    # So lieu "dem so may cai" gui ve tac gia Javis OS, khong phai ve FRIDAY: noi ro gui cho ai (24/12/2026).
    ("dashboard/i18n/vi.json",
     'Mỗi ngày Friday gửi một mã ngẫu nhiên, số phiên bản và việc có đang dùng gói trả phí hay không, để chúng tôi biết có bao nhiêu máy đang cài Friday. Không gửi',
     'Mỗi ngày Friday gửi cho nhà phát triển bản gốc (javisos.com) một mã ngẫu nhiên, số phiên bản và việc có đang dùng gói trả phí hay không, để họ biết có bao nhiêu máy đang cài. Không gửi',
     "noi ro so lieu dem may gui cho nha phat trien Javis OS (vi)"),
    ("dashboard/i18n/en.json",
     'Once a day Friday sends a random ID, its version number and whether a paid add-on is active, so we know how many machines run Friday. No names',
     'Once a day Friday sends the developer of the original app (javisos.com) a random ID, its version number and whether a paid add-on is active, so they know how many machines run it. No names',
     "noi ro so lieu dem may gui cho nha phat trien Javis OS (en)"),
    # Treo luc khoi dong (24/12/2026, VPS): tien trinh con cua uvloop chay _ReaderKeeper.__del__ va cho khoa mai mai.
    # Bai kiem: tests/python/test_reader_keeper_fork.py. Tac gia sua o ban goc thi bo muc nay.
    ("server/sessions.py",
     '    __slots__ = ("store", "conn")\n'
     '\n'
     '    def __init__(self, store: "SessionStore", conn: sqlite3.Connection):\n'
     '        self.store = weakref.ref(store)\n'
     '        self.conn = conn\n'
     '\n'
     '    def __del__(self):\n'
     '        try:\n',
     '    __slots__ = ("store", "conn", "pid")\n'
     '    _left_in_child: list = []\n'
     '\n'
     '    def __init__(self, store: "SessionStore", conn: sqlite3.Connection):\n'
     '        self.store = weakref.ref(store)\n'
     '        self.conn = conn\n'
     '        self.pid = os.getpid()\n'
     '\n'
     '    def __del__(self):\n'
     "        # FRIDAY OS (24/12/2026): uvloop forks to start a subprocess and drops every other thread's storage in the\n"
     '        # child, which lands here. A lock another thread held at the fork is never released there: the child waited\n'
     '        # for ever, and the server with it. In a child, touch nothing and keep the connection (it closes at exec).\n'
     '        if os.getpid() != self.pid:\n'
     '            self._left_in_child.append(self.conn)\n'
     '            return\n'
     '        try:\n',
     "khong treo khi mo tien trinh con luc luong khac dang giu khoa"),
    # Ubuntu 24.04 trang (Hostinger) khong co python3-venv: install.sh chet o buoc tao .venv
    # ("ensurepip is not available"). Gap khi dua FRIDAY len VPS 26/11/2026.
    ("install.sh",
     '$SUDO apt-get install -y git ripgrep ffmpeg curl >/dev/null',
     '$SUDO apt-get install -y git ripgrep ffmpeg curl python3-venv >/dev/null',
     "cai python3-venv tren Ubuntu trang"),
    # 18/12/2026: loi vao Zalo Auto (plugin friday-cham-khach-zalo, ten cu Friday Zalo Auto) tren thanh ben, canh Chatbot.
    ("dashboard/console.js",
     '    "packs", "logs", "account", "usage", "logins", "pet", "share",\n  ].map(id => ({ id, icon: ICON[id], get label() { return t(`page.${id}.label`); } }));\n',
     '    "packs", "logs", "account", "usage", "logins", "pet", "share",\n  ].map(id => ({ id, icon: ICON[id], get label() { return t(`page.${id}.label`); } }));\n  // FRIDAY OS (18/12/2026): loi vao Zalo Auto (plugin friday-cham-khach-zalo), mo tab moi. Bieu tuong = logo chu Z anh chon, mau FRIDAY (19/12/2026).\n  const ZALO_AUTO_ICO = "<svg class=\'ic-zalo-auto\' viewBox=\'0 0 340 340\' aria-hidden=\'true\'><rect width=\'340\' height=\'340\' rx=\'72\' fill=\'#032D23\' stroke=\'none\'/><g transform=\'translate(70 45)\' stroke=\'none\'><path fill=\'#B2987F\' d=\'M0 0H81.1A118.2 118.2 0 0 0 0 68.1Z\'/><path fill=\'#F8F5EE\' d=\'M143 0H200L57 250H0Z\'/><path fill=\'#F8F5EE\' d=\'M200 250H118.9A118.2 118.2 0 0 0 200 181.9Z\'/></g></svg>";\n  RAIL_ITEMS.push({ id: "zalo_auto", icon: ZALO_AUTO_ICO, label: "Zalo Auto",\n    launch() { window.open("/ext/friday-cham-khach-zalo/", "_blank", "noopener"); } });\n',
     "thanh ben: muc Zalo Auto"),
    ("dashboard/console.js",
     'ids: ["tasks", "workspace", "teams", "conversations", "share"] },',
     'ids: ["tasks", "workspace", "teams", "conversations", "zalo_auto", "han_muc", "share"] },',
     "thanh ben: dat Zalo Auto va Han muc canh Chatbot"),
    # 23/12/2026: loi vao Han muc (plugin friday-han-muc): FRIDAY chu quan ly han muc token nhan vien,
    # FRIDAY nhan vien xem han muc cua minh. Mo tab moi nhu Zalo Auto. Thiet ke: docs/superpowers/specs/2026-12-23-*.
    ("dashboard/console.js",
     '    launch() { window.open("/ext/friday-cham-khach-zalo/", "_blank", "noopener"); } });\n',
     '    launch() { window.open("/ext/friday-cham-khach-zalo/", "_blank", "noopener"); } });\n'
     '  // FRIDAY OS (23/12/2026): loi vao Han muc (plugin friday-han-muc), mo tab moi.\n'
     '  const HAN_MUC_ICO = "<svg class=\'ic-han-muc\' viewBox=\'0 0 64 64\' aria-hidden=\'true\'><rect width=\'64\' height=\'64\' rx=\'14\' fill=\'#032D23\' stroke=\'none\'/><circle cx=\'32\' cy=\'32\' r=\'18\' fill=\'none\' stroke=\'#2c4a42\' stroke-width=\'7\'/><path d=\'M32 14a18 18 0 1 1-17.1 23.6\' fill=\'none\' stroke=\'#B2987F\' stroke-width=\'7\' stroke-linecap=\'round\'/><circle cx=\'32\' cy=\'32\' r=\'4\' fill=\'#F8F5EE\' stroke=\'none\'/></svg>";\n'
     '  RAIL_ITEMS.push({ id: "han_muc", icon: HAN_MUC_ICO, get label() { return t("page.han_muc.label"); },\n'
     '    launch() { window.open("/ext/friday-han-muc/", "_blank", "noopener"); } });\n',
     "thanh ben: muc Han muc"),
    # Chu cua muc Han muc va vien token di qua tu dien (test_i18n.mjs cam chu Viet viet thang trong dashboard/*.js).
    # Neo vao dong "page.plugins.label" cua tac gia, khong neo vao dong ban va khac da chen.
    ("dashboard/i18n/vi.json",
     '  "page.plugins.label": "Công cụ",\n',
     '  "page.plugins.label": "Công cụ",\n'
     '  "page.han_muc.label": "Hạn mức",\n'
     '  "han_muc.het": "Đã hết hạn mức tuần này",\n'
     '  "han_muc.het_chi_tiet": "Đã hết hạn mức token tuần này.",\n'
     '  "han_muc.tieu": "Tuần này {so} triệu token ({pt}%)",\n'
     '  "han_muc.mua_con": ", mua thêm còn {con} triệu",\n'
     '  "han_muc.don_vi": "tr",\n',
     "tu dien: muc Han muc va vien token"),
    ("dashboard/i18n/en.json",
     '  "page.plugins.label": "Plugins",\n',
     '  "page.plugins.label": "Plugins",\n'
     '  "page.han_muc.label": "Token limits",\n'
     '  "han_muc.het": "Weekly token limit reached",\n'
     '  "han_muc.het_chi_tiet": "This week\'s token limit is used up.",\n'
     '  "han_muc.tieu": "This week {so} million tokens ({pt}%)",\n'
     '  "han_muc.mua_con": ", {con} million purchased left",\n'
     '  "han_muc.don_vi": "M",\n',
     "tu dien: muc Han muc va vien token (en)"),
    # 31/12/2026: luot Codex noi tiep phien cu bao tong ca phien, khong phai token cua luot. Tru moc truoc luot, neu khong
    # so token bi ghi vong hang chuc lan. Test: friday/tests/test_codex_token_luot.py.
    ("server/subscription_usage.py",
     (
      'from __future__ import annotations\n'
     ),
     (
      'from __future__ import annotations\n'
      '\n'
      'import glob\n'
      'import json\n'
      'import os\n'
      'import re\n'
     ),
     'token Codex: thu vien'),
    ("server/subscription_usage.py",
     (
      '                "complete": self.complete, "last_request_input": self.last_input}\n'
     ),
     (
      '                "complete": self.complete, "last_request_input": self.last_input}\n'
      '\n'
      '\n'
      '_USAGE_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens")\n'
      '\n'
      '\n'
      'def codex_thread_total(codex_home, thread_id) -> dict | None:\n'
      '    """Running token total Codex saved for a thread, or None when it cannot be read.\n'
      '\n'
      '    `codex exec resume` reports the total of the WHOLE thread in `turn.completed`, so a turn is that minus this value\n'
      '    taken before it starts. Reads the rollout from its end: a long thread\'s file runs to hundreds of MB."""\n'
      '    if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", str(thread_id or "")):\n'
      '        return None\n'
      '    try:\n'
      '        root = glob.escape(os.path.join(str(codex_home), "sessions"))\n'
      '        files = glob.glob(os.path.join(root, "**", f"rollout-*{thread_id}.jsonl"), recursive=True)\n'
      '        if not files:\n'
      '            return None\n'
      '        with open(max(files, key=os.path.getmtime), "rb") as fh:\n'
      '            pos = fh.seek(0, os.SEEK_END)\n'
      '            tail = b""\n'
      '            while pos > 0:\n'
      '                step = min(pos, 1 << 20)\n'
      '                pos = fh.seek(pos - step)\n'
      '                lines = (fh.read(step) + tail).split(b"\\n")\n'
      '                tail = lines[0]     # may be the end of a longer line: goes with the next block\n'
      '                for line in reversed(lines[1:] if pos else lines):\n'
      '                    if b\'"token_count"\' not in line:\n'
      '                        continue\n'
      '                    try:\n'
      '                        payload = json.loads(line).get("payload") or {}\n'
      '                        total = (payload.get("info") or {}).get("total_token_usage")\n'
      '                    except (ValueError, AttributeError):\n'
      '                        continue\n'
      '                    if payload.get("type") == "token_count" and total:\n'
      '                        return {key: max(0, int(total.get(key) or 0)) for key in _USAGE_KEYS}\n'
      '    except (OSError, TypeError, ValueError):\n'
      '        return None\n'
      '    return None\n'
      '\n'
      '\n'
      'def codex_turn_usage(usage: dict, baseline: dict | None) -> dict:\n'
      '    """`turn.completed` usage of one turn. A total below the baseline means Codex restarted its count: kept as is."""\n'
      '    if not baseline:\n'
      '        return usage\n'
      '    now = {key: max(0, int(usage.get(key) or 0)) for key in _USAGE_KEYS}\n'
      '    if any(now[key] < baseline.get(key, 0) for key in _USAGE_KEYS):\n'
      '        return usage\n'
      '    return {**usage, **{key: now[key] - baseline.get(key, 0) for key in _USAGE_KEYS}}\n'
     ),
     'token Codex: doc moc va tru moc'),
    ("server/claude_cli.py",
     (
      '        resume_requested = bool(self.session_id)\n'
      '        t_bat_dau = time.time()\n'
      '        import brain_wall\n'
     ),
     (
      '        resume_requested = bool(self.session_id)\n'
      '        t_bat_dau = time.time()\n'
      "        # A resumed thread reports its running total, not this turn's tokens: remember where it stood.\n"
      '        import subscription_usage\n'
      '        usage_before = None\n'
      '        if resume_requested:\n'
      '            usage_before = await asyncio.to_thread(\n'
      '                subscription_usage.codex_thread_total,\n'
      '                codex_env(getattr(self, "codex_home", None)).get("CODEX_HOME") or _codex_home(), self.session_id)\n'
      '        import brain_wall\n'
     ),
     'token Codex: nho moc truoc luot'),
    ("server/claude_cli.py",
     (
      '            elif t == "turn.completed":\n'
      '                ended = True\n'
      '                u = ev.get("usage") or {}\n'
     ),
     (
      '            elif t == "turn.completed":\n'
      '                ended = True\n'
      '                u = subscription_usage.codex_turn_usage(ev.get("usage") or {}, usage_before)\n'
     ),
     'token Codex: ghi token cua rieng luot'),
    # Vien han muc token canh vong Han muc goi trong khung chat (friday/brand/dashboard/friday-han-muc.js).
    # Chen TRUOC dong alpinejs, khong chen sat </body>: ban va man chao o tren neo vao "alpinejs ... </body>".
    ("dashboard/index.html",
     '  <script defer src="/static/vendor/alpinejs-3.14.1.min.js?v=1"></script>\n',
     '  <script src="/static/friday-han-muc.js?v=1"></script>\n  <script defer src="/static/vendor/alpinejs-3.14.1.min.js?v=1"></script>\n',
     "nap vien han muc token"),
    # CI (.github/workflows/ci.yml) cua ban goc gia dinh nhanh chinh ten "main" va moi PR them file changelog.d/.
    # FRIDAY dung nhanh "friday" va ghi thay doi trong friday/README.md, nen job Changelog luon do
    # ("couldn't find remote ref main"), moi PR tu 26/11 den 10/12/2026 deu bao loi. Anh chon sua 11/12/2026.
    (".github/workflows/ci.yml",
     "    branches: [ main, 'claude/**' ]\n",
     "    # FRIDAY OS: nhanh chinh cua FRIDAY la friday\n    branches: [ main, friday, 'claude/**' ]\n",
     "CI chay khi gop vao nhanh friday"),
    (".github/workflows/ci.yml",
     "  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}\n",
     "  cancel-in-progress: ${{ github.ref != 'refs/heads/main' && github.ref != 'refs/heads/friday' }}\n",
     "CI khong huy luot kiem cua nhanh friday"),
    (".github/workflows/ci.yml",
     '          if [ "$GITHUB_REF" = "refs/heads/main" ]; then echo "main: nothing to check"; exit 0; fi\n',
     '          if [ "$GITHUB_REF" = "refs/heads/main" ]; then echo "main: nothing to check"; exit 0; fi\n'
     '          # FRIDAY OS: khong co nhanh main, khong dung changelog.d (ghi thay doi o friday/README.md).\n'
     '          if [ "$GITHUB_REF" = "refs/heads/friday" ] || [ "$GITHUB_BASE_REF" = "friday" ] || [[ "$GITHUB_REF" == refs/heads/claude/* ]]; then\n'
     '            echo "FRIDAY OS: bo kiem changelog.d"; exit 0; fi\n',
     "CI bo kiem changelog.d tren nhanh friday"),
    # FRIDAY OS (22/12/2026): hai thay doi da chay tren may chu tu truoc nhung chua co trong repo, dua vao
    # day de update.sh khong xoa mat: cau chao nhom co dinh cua chatbot (28/11/2026) va anh bia video
    # Fanpage, tool fb_page_video_thumb (10/12/2026). Bai kiem thu di kem nam trong tests.patch.
    ("server/chatbot_runtime.py",
     '            return {"text": "", "files": [], "im_lang": True}\n'
     '        try:\n'
     '            out = await _deps["answer"](text_engine, meta, progress, channel=kenh_luot, bot=cfg)\n',
     '            return {"text": "", "files": [], "im_lang": True}\n'
     '        # FRIDAY OS 28/11/2026: a bot with a fixed newcomer greeting (`cau_chao_nhom` in its record) sends it word for\n'
     '        # word. A group shares one long thread, and the model kept copying the greetings it had written there before\n'
     '        # instead of the new text the owner set, so this sentence never goes through the model.\n'
     '        chao_co_dinh = str(cfg.get("cau_chao_nhom") or "").strip() if (meta or {}).get("member_join") else ""\n'
     '        try:\n'
     '            if chao_co_dinh:\n'
     '                out = {"text": chao_co_dinh, "files": []}\n'
     '            else:\n'
     '                out = await _deps["answer"](text_engine, meta, progress, channel=kenh_luot, bot=cfg)\n',
     "chatbot: cau chao nhom co dinh (cau_chao_nhom) gui nguyen van, khong qua model"),
    ("system/plugins/meta-pages-graph/plugin.py",
     '    if isinstance(d, dict) and d.get("error"):\n'
     '        return _fmt(d)\n'
     '    return None\n'
     '\n'
     '\n'
     'async def _publish_reel(',
     '    if isinstance(d, dict) and d.get("error"):\n'
     '        return _fmt(d)\n'
     '    return None\n'
     '\n'
     '\n'
     '# FRIDAY OS (10/12/2026, viet lai 24/12/2026): doi anh bia video DA DANG. Anh bia luc dang thi ban goc da co (`thumbnail`).\n'
     'async def _set_video_thumb(args, cctx):\n'
     '    token = await _token()\n'
     '    if not token:\n'
     '        return "ERROR: " + (_check() or "chưa kết nối")\n'
     '    args = args or {}\n'
     '    vid = str(args.get("video_id") or "").strip()\n'
     '    if not vid:\n'
     '        return "ERROR: thiếu video_id (id video trả về lúc đăng)."\n'
     '    thumb, terr = _resolve_thumb(args.get("thumb") or args.get("thumbnail") or "", cctx)\n'
     '    if terr:\n'
     '        return terr\n'
     '    if not thumb:\n'
     '        return "ERROR: thiếu thumb (đường dẫn file ảnh bìa trong vault)."\n'
     '    pid, ptok, pname, perr = await _resolve_page(args, token)\n'
     '    if perr:\n'
     '        return perr\n'
     '    err = await _set_thumb(vid, thumb, ptok)\n'
     '    if err:\n'
     '        return err\n'
     '    return json.dumps({"ok": True, "page": pname, "video_id": vid}, ensure_ascii=False, default=str)\n'
     '\n'
     '\n'
     'async def _publish_reel(',
     "Fanpage: doi anh bia video da dang (ham)"),
    ("system/plugins/meta-pages-graph/plugin.py",
     '    ctx.register_tool(\n'
     '        name="fb_page_delete", min_mode="full",',
     '    ctx.register_tool(\n'
     '        name="fb_page_video_thumb", min_mode="full", check_fn=_check, handler=_set_video_thumb,\n'
     '        description=("ĐỔI ẢNH BÌA của một video ĐÃ ĐĂNG trên Trang - hành động THẬT, công khai. "\n'
     '                     "video_id = id video trả về lúc đăng; thumb = file ảnh trong vault."),\n'
     '        schema={"type": "object", "properties": {\n'
     '            "video_id": {"type": "string", "description": "id video đã đăng"},\n'
     '            "thumb": {"type": "string", "description": "Đường dẫn file ảnh bìa .jpg/.png trong vault"},\n'
     '            "page_id": {"type": "string", "description": "id Trang (bỏ trống nếu chỉ có 1 Trang)"},\n'
     '            "page": {"type": "string", "description": "tên Trang (thay cho page_id)"}},\n'
     '            "required": ["video_id", "thumb"]},\n'
     '    )\n'
     '    ctx.register_tool(\n'
     '        name="fb_page_delete", min_mode="full",',
     "Fanpage: doi anh bia video da dang (tool)"),
    ('system/plugins/meta-pages-graph/plugin.yaml',
     '  - fb_page_album\n'
     '  - fb_page_video\n'
     '  - fb_page_edit\n'
     '  - fb_page_delete\n',
     '  - fb_page_album\n'
     '  - fb_page_video\n'
     '  - fb_page_video_thumb\n'
     '  - fb_page_edit\n'
     '  - fb_page_delete\n',
     'Fanpage: khai bao tool fb_page_video_thumb'),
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
