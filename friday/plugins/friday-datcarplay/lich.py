"""Giờ Việt Nam. Máy chủ VPS có thể chạy giờ UTC, nên mọi ranh giới ngày đều tính rõ theo Asia/Ho_Chi_Minh."""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Tuple
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def ngay_cua(ts: float) -> str:
    return datetime.fromtimestamp(float(ts), TZ).date().isoformat()


def khoang_ngay(ngay: str) -> Tuple[float, float]:
    """(đầu ngày, đầu ngày hôm sau) dạng epoch, theo giờ VN."""
    d = date.fromisoformat(ngay)
    dau = datetime(d.year, d.month, d.day, tzinfo=TZ)
    return dau.timestamp(), (dau + timedelta(days=1)).timestamp()


def hom_nay(now: float) -> str:
    return ngay_cua(now)


def cong_ngay(ngay: str, n: int) -> str:
    return (date.fromisoformat(ngay) + timedelta(days=n)).isoformat()


def da_qua_gio(now: float, hh_mm: str) -> bool:
    """Giờ VN hiện tại đã qua mốc "HH:MM" của hôm nay chưa."""
    try:
        h, m = (int(x) for x in str(hh_mm or "22:00").split(":", 1))
    except ValueError:
        h, m = 22, 0
    t = datetime.fromtimestamp(now, TZ)
    return (t.hour, t.minute) >= (h, m)


def la_ngay(s: str) -> bool:
    try:
        date.fromisoformat(str(s))
        return len(str(s)) == 10
    except ValueError:
        return False


def khoang_ky(ky: str, now: float, tu: str = "", den: str = "") -> Tuple[str, str]:
    """Kỳ báo cáo -> (từ ngày, đến ngày) bao gồm cả hai đầu."""
    hn = date.fromisoformat(hom_nay(now))
    if ky == "tuan":
        return (hn - timedelta(days=hn.weekday())).isoformat(), hn.isoformat()
    if ky == "thang":
        return hn.replace(day=1).isoformat(), hn.isoformat()
    if ky == "tu_chon" and la_ngay(tu) and la_ngay(den) and tu <= den:
        return tu, den
    return hn.isoformat(), hn.isoformat()
