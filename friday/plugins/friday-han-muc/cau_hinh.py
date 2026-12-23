"""Vai của FRIDAY này (chủ hay nhân viên), đọc từ một tệp cấu hình của root.

Không có tệp → vai "chu": FRIDAY của người quản lý, không bao giờ cài cửa chặn.
Tệp đúng → vai "nhan_vien". Tệp có nhưng hỏng → "nhan_vien_loi": cửa chặn vẫn cài và chặn (fail closed), để sửa tệp
cấu hình không thành cách gỡ hạn mức.
"""
from __future__ import annotations

import json
import os
import socket
import uuid
from pathlib import Path

DUONG_MAC_DINH = "/etc/friday-han-muc.json"


def duong_cau_hinh() -> str:
    return os.environ.get("FRIDAY_HAN_MUC_CAU_HINH") or DUONG_MAC_DINH


def _may_chu_hop_le(may_chu: str) -> bool:
    return may_chu.startswith("https://") or may_chu.startswith("http://127.0.0.1")


def doc_cau_hinh(duong: str | None = None) -> dict:
    p = Path(duong or duong_cau_hinh())
    if not p.exists():
        return {"vai": "chu"}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return {"vai": "nhan_vien_loi", "loi": f"không đọc được tệp cấu hình: {e}"}
    if not isinstance(d, dict):
        return {"vai": "nhan_vien_loi", "loi": "tệp cấu hình không phải một đối tượng JSON"}
    if d.get("vai", "nhan_vien") != "nhan_vien":
        return {"vai": "nhan_vien_loi", "loi": "vai trong tệp cấu hình phải là nhan_vien"}
    may_chu = str(d.get("may_chu") or "").strip().rstrip("/")
    ma_noi = str(d.get("ma_noi") or "").strip()
    if not may_chu or not ma_noi:
        return {"vai": "nhan_vien_loi", "loi": "tệp cấu hình thiếu may_chu hoặc ma_noi"}
    if not _may_chu_hop_le(may_chu):
        return {"vai": "nhan_vien_loi", "loi": "may_chu phải bắt đầu bằng https://"}
    dia_chi = str(d.get("dia_chi") or "").strip() or socket.gethostname()
    return {"vai": "nhan_vien", "may_chu": may_chu, "ma_noi": ma_noi, "dia_chi": dia_chi}


def ma_may(thu_muc_du_lieu: Path) -> str:
    try:
        v = Path("/etc/machine-id").read_text(encoding="utf-8").strip()
        if v:
            return v
    except OSError:
        pass
    p = Path(thu_muc_du_lieu) / "ma-may.txt"
    try:
        v = p.read_text(encoding="utf-8").strip()
        if v:
            return v
    except OSError:
        pass
    v = uuid.uuid4().hex
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(v, encoding="utf-8")
    return v
