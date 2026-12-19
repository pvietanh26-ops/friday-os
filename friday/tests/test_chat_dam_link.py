"""FRIDAY OS - loi dan trinh bay: in dam cho quan trong va link bam duoc nhu Claude / ChatGPT (19/12/2026).

    .venv/bin/python friday/tests/test_chat_dam_link.py

Nam trong friday/ vi friday/update.sh thay ca cay tests/ bang ban cua tac gia. Kiem ba lop loi dan
(CLAUDE.md, khoi kenh, capsule tiet kiem token), kenh chu thuan van giu luat rieng, bot khach khong
dung cac khoi nay, va cay ma da mang du cac muc va trong friday/rebrand.py.
"""
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
os.environ.setdefault("JAVIS_STATE_DIR", tempfile.mkdtemp(prefix="friday-damlink-"))

import channel_context  # noqa: E402
import context_compiler  # noqa: E402

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


WEB = channel_context.build_channel_block("dashboard", {"session_id": "s1"})
TG = channel_context.build_channel_block("telegram", {"chat_id": "42"})
ZL = channel_context.build_channel_block("zalo", {"chat_id": "z1"})
CLI = channel_context.build_channel_block("cli", {"host": "may-chu"})
CLAUDE_MD = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")

check("web: day in dam nhu Claude va ChatGPT", "In đậm như Claude và ChatGPT" in WEB)
check("web: het cau cu chi cho in dam 1-2 cho", "chỉ in đậm 1-2" not in WEB)
check("web: day link bam duoc, du https", "Link luôn phải bấm được" in WEB and "`[tên dễ hiểu](https://...)`" in WEB)
check("Telegram: in dam cho then chot, link du https", "in đậm cụm từ then chốt" in TG and "link ghi đủ `https://`" in TG)
check("Zalo Bot: in dam cho then chot, link du https", "in đậm cụm từ then chốt" in ZL and "Link ghi đủ `https://`" in ZL)
check("Telegram, Zalo: van cam bang", "đừng dùng bảng" in TG and "đừng dùng bảng" in ZL)
check("CLI: van cam link markdown va khong day **", "không dùng link markdown" in CLI and "in đậm cụm từ" not in CLI)
cap = context_compiler.ContextCompiler._channel_contract("dashboard")
check("capsule web: in dam cho then chot, link bam duoc", "in đậm cụm từ then chốt" in cap and "https://" in cap)
check("capsule Telegram: link du https",
      "link ghi đủ https://" in context_compiler.ContextCompiler._channel_contract("telegram"))
check("CLAUDE.md: in dam cum tu then chot, link bam duoc (gon, vi CLAUDE.md co tran do dai)",
      "short key phrases" in CLAUDE_MD and "`[name](https://...)`, clickable" in CLAUDE_MD)
check("CLAUDE.md: het luat cu 1-2 cho", "At most one or two spots per section" not in CLAUDE_MD)
for ten, khoi in (("web", WEB), ("Telegram", TG), ("Zalo", ZL), ("CLAUDE.md", CLAUDE_MD)):
    check(f"{ten}: khong co em dash", "—" not in khoi)
check("bot khach (chatbot_runtime) khong dung khoi kenh nay",
      "build_channel_block" not in (ROOT / "server" / "chatbot_runtime.py").read_text(encoding="utf-8"))

spec = importlib.util.spec_from_file_location("friday_rebrand", ROOT / "friday" / "rebrand.py")
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)
moi = [p for p in rb.PATCHES if p[3].startswith(("chat:", "loi dan", "hop dong capsule", "CLAUDE.md (luat"))]
check("rebrand.py co du 8 muc va in dam / link", len(moi) == 8)
for rel, _old, new, why in moi:
    check(f"cay ma da mang muc va: {why}", new in (ROOT / rel).read_text(encoding="utf-8"))

if fails:
    raise SystemExit(f"\nFAIL - test_chat_dam_link: {len(fails)} loi")
print("\nOK - test_chat_dam_link: tat ca pass")
