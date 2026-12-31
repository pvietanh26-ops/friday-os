"""Separate Codex request observations from turn totals and context size."""
from __future__ import annotations

import glob
import json
import os
import re


def _tokens(value: dict, camel: bool = True) -> dict:
    keys = ("inputTokens", "cachedInputTokens", "outputTokens") if camel else (
        "input_tokens", "cached_input_tokens", "output_tokens")
    values = [max(0, int(value.get(key) or 0)) for key in keys]
    return dict(zip(("input", "cache", "output"), values))


class CodexUsage:
    """Use cumulative counters to reject duplicate/limit-only notifications.

    A request is verified only when its last usage equals the cumulative delta.
    An unanchored resumed thread cannot prove that its first sample is complete.
    """

    def __init__(self, baseline=None):
        self.previous = baseline
        self.events = 0
        self.requests = []
        self.input = self.cache = self.output = 0
        self.last_input = None
        self.complete = baseline is not None

    def observe(self, usage: dict) -> None:
        self.events += 1
        last = _tokens(usage.get("last") or {})
        total = _tokens(usage["total"]) if usage.get("total") else None
        if total is not None and total == self.previous:
            return
        delta = ({key: total[key] - self.previous[key] for key in total}
                 if total is not None and self.previous is not None else last)
        verified = total is not None and self.previous is not None and delta == last
        if any(value < 0 for value in delta.values()):
            delta, verified = last, False
        self.complete = self.complete and verified
        self.previous = total
        if not any(delta.values()):
            return
        self.input += delta["input"]
        self.cache += delta["cache"]
        self.output += delta["output"]
        if last["input"] > 0:
            self.last_input = last["input"]
        self.requests.append({**delta, "uncached": max(0, delta["input"] - delta["cache"]),
                              "verified_request": verified, "last_request_input": last["input"]})

    def summary(self) -> dict:
        return {"scope": "turn", "source": "codex_app_server", "estimated": False,
                "input": self.input, "cache": self.cache,
                "uncached": max(0, self.input - self.cache), "output": self.output,
                "usage_event_count": self.events, "request_count": len(self.requests) if self.complete else None,
                "verified_request_count": sum(row["verified_request"] for row in self.requests),
                "complete": self.complete, "last_request_input": self.last_input}


_USAGE_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens")


def codex_thread_total(codex_home, thread_id) -> dict | None:
    """Running token total Codex saved for a thread, or None when it cannot be read.

    `codex exec resume` reports the total of the WHOLE thread in `turn.completed`, so a turn is that minus this value
    taken before it starts. Reads the rollout from its end: a long thread's file runs to hundreds of MB."""
    if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", str(thread_id or "")):
        return None
    try:
        root = glob.escape(os.path.join(str(codex_home), "sessions"))
        files = glob.glob(os.path.join(root, "**", f"rollout-*{thread_id}.jsonl"), recursive=True)
        if not files:
            return None
        with open(max(files, key=os.path.getmtime), "rb") as fh:
            pos = fh.seek(0, os.SEEK_END)
            tail = b""
            while pos > 0:
                step = min(pos, 1 << 20)
                pos = fh.seek(pos - step)
                lines = (fh.read(step) + tail).split(b"\n")
                tail = lines[0]     # may be the end of a longer line: goes with the next block
                for line in reversed(lines[1:] if pos else lines):
                    if b'"token_count"' not in line:
                        continue
                    try:
                        payload = json.loads(line).get("payload") or {}
                        total = (payload.get("info") or {}).get("total_token_usage")
                    except (ValueError, AttributeError):
                        continue
                    if payload.get("type") == "token_count" and total:
                        return {key: max(0, int(total.get(key) or 0)) for key in _USAGE_KEYS}
    except (OSError, TypeError, ValueError):
        return None
    return None


def codex_turn_usage(usage: dict, baseline: dict | None) -> dict:
    """`turn.completed` usage of one turn. A total below the baseline means Codex restarted its count: kept as is."""
    if not baseline:
        return usage
    now = {key: max(0, int(usage.get(key) or 0)) for key in _USAGE_KEYS}
    if any(now[key] < baseline.get(key, 0) for key in _USAGE_KEYS):
        return usage
    return {**usage, **{key: now[key] - baseline.get(key, 0) for key in _USAGE_KEYS}}
