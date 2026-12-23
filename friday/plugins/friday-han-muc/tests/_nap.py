"""Nạp plugin như FRIDAY nạp (một gói có __path__ là thư mục plugin), và chuẩn bị server/ cho test cần lõi.

JAVIS_STATE_DIR được đặt về một thư mục tạm TRƯỚC khi import bất kỳ module nào của server/, để test không ghi vào
server/ của repo.
"""
from __future__ import annotations

import importlib
import os
import sys
import tempfile
import types
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SERVER = GOC.parent.parent.parent / "server"
TEN = "fhm_kiem_thu"

if not os.environ.get("JAVIS_STATE_DIR"):
    os.environ["JAVIS_STATE_DIR"] = tempfile.mkdtemp(prefix="fhm-state-")
if str(SERVER) not in sys.path:
    sys.path.insert(0, str(SERVER))
if TEN not in sys.modules:
    _goi = types.ModuleType(TEN)
    _goi.__path__ = [str(GOC)]
    sys.modules[TEN] = _goi


def nap(ten: str):
    """Module con `ten` của plugin."""
    return importlib.import_module(TEN + "." + ten)
