"""Giờ giấc: khung hẹn giờ của Facebook, giờ yên lặng, gợi ý giờ đăng, mốc số liệu, UTM.

Hàm thuần, nhận `now` từ ngoài để test được.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
HEN_SOM_NHAT = timedelta(minutes=10)      # Facebook đòi giờ hẹn cách hiện tại ít nhất 10 phút
HEN_MUON_NHAT = timedelta(days=30)        # và không quá 30 ngày (giữ mức an toàn)
MOC_SO_LIEU = (("1h", timedelta(hours=1)), ("6h", timedelta(hours=6)),
               ("24h", timedelta(hours=24)), ("72h", timedelta(hours=72)))
HET_HAN_LAM_BU = timedelta(days=7)       # máy tắt lâu: sau 7 ngày thì thôi chụp bù mốc số liệu


def bay_gio() -> datetime:
    return datetime.now(TZ)


def iso(dt: datetime) -> str:
    return dt.astimezone(TZ).isoformat(timespec="seconds")


def doc_iso(s) -> datetime | None:
    if isinstance(s, datetime):
        return s if s.tzinfo else s.replace(tzinfo=TZ)
    try:
        dt = datetime.fromisoformat(str(s).strip())
    except (TypeError, ValueError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=TZ)


def kiem_gio_hen(dt: datetime, now: datetime) -> str:
    """Rỗng nếu `dt` hẹn được trên Facebook, không thì câu lý do."""
    if dt < now + HEN_SOM_NHAT:
        return "Giờ đăng phải cách bây giờ ít nhất 10 phút."
    if dt > now + HEN_MUON_NHAT:
        return "Giờ đăng không được xa quá 30 ngày."
    return ""


def trong_gio_yen_lang(dt: datetime, yen=(22, 7)) -> bool:
    """Giờ yên lặng [bắt đầu, kết thúc) theo giờ Việt Nam, ví dụ 22h tới 7h sáng."""
    try:
        a, b = int(yen[0]), int(yen[1])
    except (TypeError, ValueError, IndexError):
        return False
    h = dt.astimezone(TZ).hour
    if a == b:
        return False
    return (a <= h or h < b) if a > b else (a <= h < b)


def _gio(s: str, mac_dinh=time(20, 0)) -> time:
    try:
        hh, mm = str(s).strip().split(":")[:2]
        return time(int(hh), int(mm))
    except (ValueError, TypeError):
        return mac_dinh


def goi_y_gio(gio_trang: str, ngay_muon: date | None, dem_trong_ngay, toi_da: int,
              now: datetime, yen=(22, 7)) -> datetime | None:
    """Giờ đăng gợi ý cho một bài: đúng giờ đăng của trang, từ ngày dự kiến (hoặc hôm nay) trở đi,
    bỏ qua ngày đã đủ `toi_da` bài của trang (`dem_trong_ngay(date) -> int`), bỏ giờ yên lặng,
    và phải hẹn được trên Facebook. Không tìm được trong 30 ngày thì None."""
    t = _gio(gio_trang)
    d = max(ngay_muon or now.date(), now.date())
    for _ in range(31):
        dt = datetime.combine(d, t, tzinfo=TZ)
        if (not kiem_gio_hen(dt, now) and not trong_gio_yen_lang(dt, yen)
                and dem_trong_ngay(d) < max(1, int(toi_da or 1))):
            return dt
        d += timedelta(days=1)
    return None


def gan_utm(link: str, ma: str) -> str:
    """Thêm utm_source/medium/campaign nếu link chưa có, giữ nguyên tham số sẵn có."""
    link = str(link or "").strip()
    if not link:
        return ""
    p = urlsplit(link if "://" in link else "https://" + link)
    q = parse_qsl(p.query, keep_blank_values=True)
    co = {k for k, _ in q}
    for k, v in (("utm_source", "facebook"), ("utm_medium", "post"), ("utm_campaign", str(ma or "").lower())):
        if k not in co and v:
            q.append((k, v))
    return urlunsplit((p.scheme, p.netloc, p.path or "/", urlencode(q), p.fragment))


def moc_den_han(gio_len: datetime, da_co: dict, now: datetime) -> list:
    """Các mốc số liệu đã tới giờ mà chưa chụp, bỏ những mốc quá hạn làm bù."""
    out = []
    for ten, kc in MOC_SO_LIEU:
        t = gio_len + kc
        if ten not in (da_co or {}) and t <= now <= t + HET_HAN_LAM_BU:
            out.append(ten)
    return out
