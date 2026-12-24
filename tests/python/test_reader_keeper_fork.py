"""A forked child must never run the reader keeper's clean-up (FRIDAY OS, 2026-12-24).

uvloop starts a subprocess with fork and runs CPython's after-fork hook in the child, which drops the thread-local
storage of every other thread. That ran `_ReaderKeeper.__del__` in the child; `_reader_gone` then waited for a lock some
thread of the parent held at the moment of the fork. No thread is left in the child to release it, so the child never
reached exec, the parent never got its answer, and the whole server hung while it started (24/12/2026)."""
from _paths import ROOT, SERVER  # noqa: E402,F401
import os
import signal
import sys
import tempfile
import threading
import time
from pathlib import Path

import sessions

if not hasattr(os, "fork"):
    print("ok   no fork on this system: nothing to check")
    sys.exit(0)

store = sessions.SessionStore(Path(tempfile.mkdtemp(prefix="javis-fork-")) / "c.db")
ready, leave = threading.Event(), threading.Event()


def reader():
    store._read("SELECT 1")
    ready.set()
    leave.wait()


t = threading.Thread(target=reader, daemon=True)
t.start()
ready.wait(10)
held, release = threading.Event(), threading.Event()


def holder():
    with store._rconns_lock:
        held.set()
        release.wait()


threading.Thread(target=holder, daemon=True).start()
held.wait(10)
pid = os.fork()   # os.fork runs the same after-fork hook uvloop runs
if pid == 0:
    os._exit(0)
end, done = time.time() + 5, False
while time.time() < end and not done:
    done = os.waitpid(pid, os.WNOHANG)[0] == pid
    time.sleep(0.05)
if not done:
    os.kill(pid, signal.SIGKILL)
    os.waitpid(pid, 0)
release.set()
leave.set()
t.join(10)
print(("ok   " if done else "FAIL ") + "the child leaves the fork although a parent thread holds the readers' lock")
gone = store._nreaders == 0
print(("ok   " if gone else "FAIL ") + "in the parent the reader is still given back when its thread ends")
sys.exit(0 if done and gone else 1)
