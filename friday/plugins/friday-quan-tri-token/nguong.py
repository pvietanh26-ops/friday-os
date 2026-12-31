"""Ngưỡng token mỗi tuần (từ thứ Hai): lưu tệp JSON và tính khi nào cần báo. Không gọi mạng, không đụng bản của khách."""
from __future__ import annotations

import json
import os
import re
import tempfile
import threading
from datetime import date, timedelta
from pathlib import Path

HOST = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
TOI_DA = 10 ** 12
MUC = (100, 80)
VONG = 10 ** 7      # token mỗi lượt; hơn mức này là nghi sổ ghi vống (giống trang)


class Sai(ValueError):
    pass


def _so(v) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= TOI_DA:
        raise Sai("Ngưỡng phải là số nguyên từ 0 đến 1.000 tỷ token.")
    return v


class Kho:
    """{"mac_dinh": n, "rieng": {host: n}}. Trong `rieng`, 0 nghĩa là không đặt ngưỡng dù có mặc định."""

    def __init__(self, tep: Path):
        self.tep, self._khoa = Path(tep), threading.Lock()

    def doc(self) -> dict:
        try:
            d = json.loads(self.tep.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"mac_dinh": 0, "rieng": {}}
        return {"mac_dinh": _so(d["mac_dinh"]), "rieng": {h: _so(v) for h, v in d["rieng"].items() if HOST.fullmatch(h)}}

    def dat(self, host, gia_tri) -> dict:
        """host None = ngưỡng mặc định. gia_tri None = bỏ ngưỡng riêng, quay về mặc định."""
        with self._khoa:
            d = self.doc()
            if host is None:
                d["mac_dinh"] = _so(gia_tri)
            elif not isinstance(host, str) or not HOST.fullmatch(host):
                raise Sai("Tên miền không hợp lệ.")
            elif gia_tri is None:
                d["rieng"].pop(host, None)
            else:
                d["rieng"][host] = _so(gia_tri)
            ghi(self.tep, d)
            return d


def ghi(tep: Path, d) -> None:
    fd, tam = tempfile.mkstemp(dir=tep.parent, prefix=".nguong-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tam, tep)
    except BaseException:
        os.unlink(tam)
        raise


def doc_trang(tep: Path) -> tuple:
    """(cả trang, số liệu) từ index.html do friday-token-admin.service ghi."""
    trang = Path(tep).read_text(encoding="utf-8")
    return trang, json.loads(re.search(r"^const db=(.*);$", trang, re.M)[1])


def ngon(n: int) -> str:
    chia, chu = (10 ** 9, "tỷ") if n >= 10 ** 9 else (10 ** 6, "triệu") if n >= 10 ** 6 else (1, "")
    return (f"{n / chia:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " " + chu).strip()


def tuan(db: dict, s: dict) -> tuple:
    """(thứ Hai của tuần này, tổng token từ thứ Hai, số ngày nghi vống không cộng) của một bản."""
    hai = date.fromisoformat(db["today"])
    hai -= timedelta(days=hai.weekday())
    rows = [r for r in s.get("rows") or [] if r[0] >= hai.isoformat()]
    that = [r for r in rows if r[1] + r[2] <= VONG * max(1, r[3])]
    return hai, sum(r[1] + r[2] for r in that), len(rows) - len(that)


def can_bao(db: dict, ng: dict, da_bao: dict) -> tuple:
    """(các câu cần báo, sổ đã báo mới). Mỗi bản, mỗi tuần, mỗi mức báo một lần."""
    moi, cau = {}, []
    for s in db["sites"]:
        host = s["names"][0]
        hai, tong, vong = tuan(db, s)
        cu = da_bao.get(host) or {}
        if cu.get("tuan") != hai.isoformat():
            cu = {}
        if cu:
            moi[host] = cu
        han = ng["rieng"].get(host, ng["mac_dinh"])
        if s["state"] != "ok" or not han:
            continue
        muc = next((m for m in MUC if tong * 100 >= han * m), 0)
        if not muc or cu.get("han") == han and cu.get("muc", 0) >= muc:
            continue
        moi[host] = {"tuan": hai.isoformat(), "muc": muc, "han": han}
        cau.append(f"{host.split('.')[0]} đã dùng {tong * 100 // han}% ngưỡng token tuần "
                   f"{hai:%d/%m} đến {hai + timedelta(days=6):%d/%m}: {ngon(tong)} trên {ngon(han)}."
                   + (f" Chưa tính {vong} ngày nghi ghi vống." if vong else ""))
    return cau, moi
