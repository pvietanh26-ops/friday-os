"""FRIDAY OS - mot luot Codex noi tiep phien cu chi duoc ghi token cua rieng luot do (31/12/2026).

    .venv/bin/python friday/tests/test_codex_token_luot.py      (khong can mang: Codex gia in JSONL)

`codex exec resume` dat tong cua CA PHIEN vao `turn.completed`; ghi thang so do thi moi luot lai cong ca phien.
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "server"))

TMP = Path(tempfile.mkdtemp(prefix="javis-codex-usage-"))
os.environ["JAVIS_STATE_DIR"] = str(TMP / "state")
os.environ["CODEX_HOME"] = str(TMP / "codexhome")
(TMP / "state").mkdir()
DAY = TMP / "codexhome" / "sessions" / "2026" / "12" / "31"
DAY.mkdir(parents=True)

from claude_cli import CodexCLI  # noqa: E402
from subscription_usage import codex_thread_total, codex_turn_usage  # noqa: E402

fails = []
TID = "019b0000-aaaa-7000-8000-000000000001"
ROLLOUT = DAY / f"rollout-2026-12-31T10-00-00-{TID}.jsonl"


def check(name, cond, extra=""):
    print(("ok   " if cond else "FAIL ") + name + (f"  [{str(extra)[:300]}]" if extra and not cond else ""))
    if not cond:
        fails.append(name)


def u(i, c, o):
    return {"input_tokens": i, "cached_input_tokens": c, "output_tokens": o}


def count(i, c, o):
    return json.dumps({"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": u(i, c, o)}}})


def turn(usage, resume=None):
    evs = [{"type": "thread.started", "thread_id": TID},
           {"type": "item.completed", "item": {"type": "agent_message", "text": "xong"}},
           {"type": "turn.completed", "usage": usage}]
    script = "import json\n" + "\n".join(f"print(json.dumps({json.dumps(e)}), flush=True)" for e in evs)
    cli = CodexCLI(cwd=str(TMP))
    cli.cli_path = sys.executable
    cli.session_id = resume
    cli._build_args = lambda: [sys.executable, "-c", script]

    async def go():
        return [e async for e in cli._query_exec("chào")]
    f = next(e for e in asyncio.run(go()) if e.get("type") == "final")
    return f["tokens_in"], f["tokens_cache_read"], f["tokens_out"]


check("a new thread: its total is its first turn", turn(u(1000, 800, 50)) == (1000, 800, 50))
ROLLOUT.write_text(count(1000, 800, 50) + "\n", encoding="utf-8")
got = turn(u(1700, 1300, 90), TID)
check("a resumed thread: only this turn", got == (700, 500, 40), got)
ROLLOUT.write_text(count(1000, 800, 50) + "\n" + count(1700, 1300, 90) + "\n"
                   + json.dumps({"payload": {"type": "token_count", "info": None}}) + "\n"
                   + json.dumps({"payload": {"type": "agent_message", "message": '"token_count" ' + "x" * 3_000_000}})
                   + "\n" + '{"payload": {"type": "token_count", "info": {"total_tok', encoding="utf-8")
check("the last total is found past limit-only lines, a 3 MB line and a half-written one",
      codex_thread_total(TMP / "codexhome", TID) == u(1700, 1300, 90), codex_thread_total(TMP / "codexhome", TID))
check("a count that went back to zero is kept as reported", codex_turn_usage(u(10, 0, 1), u(1700, 1300, 90)) == u(10, 0, 1))
check("no rollout, or an id that is not one: nothing to subtract",
      codex_thread_total(TMP / "codexhome", "019b0000-bbbb-7000") is None and codex_thread_total(TMP, "../*") is None)
got = turn(u(500, 0, 5), "019b0000-cccc-7000-8000-000000000009")
check("a resume with no readable log still answers", got == (500, 0, 5), got)

print()
if fails:
    print(f"{len(fails)} FAIL")
    raise SystemExit(1)
print("all ok")
