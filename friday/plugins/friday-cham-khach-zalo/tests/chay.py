"""Chạy kiểm thử không cần pytest: python3 tests/chay.py"""
import importlib.util
import sys
import traceback
from pathlib import Path

day = Path(__file__).resolve().parent
loi = 0
for tep in sorted(day.glob("test_*.py")):
    spec = importlib.util.spec_from_file_location(tep.stem, tep)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for ten in [n for n in dir(m) if n.startswith("test_")]:
        try:
            getattr(m, ten)()
            print("ĐẠT ", tep.stem, ten)
        except Exception:  # noqa: BLE001
            loi += 1
            print("HỎNG", tep.stem, ten)
            traceback.print_exc(limit=4)
print(f"{'Tất cả đạt' if not loi else str(loi) + ' bài hỏng'}")
sys.exit(1 if loi else 0)
