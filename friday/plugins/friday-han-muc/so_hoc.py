"""Phép tính hạn mức token: tuần, còn lại, số dư mua thêm. Hàm thuần, hai vai (chủ, nhân viên) dùng chung.

Tuần tính từ 0h thứ Hai đến 0h thứ Hai sau theo giờ Việt Nam, bất kể máy chủ đặt múi giờ nào. Mã tuần là ngày thứ
Hai dạng YYYY-MM-DD.

Hạn mức mua thêm chỉ bị trừ khi đã dùng hết trần tuần, giữ tới khi dùng hết. Phần vượt lúc không còn số dư không
trừ sang tuần sau và không trừ vào lần cộng sau (xem so_du_dau_tuan).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TRAN_MAC_DINH = 300_000_000
MUC_BAO = (80, 95)
MUI_GIO = "Asia/Ho_Chi_Minh"
NHIP_DONG_BO_GIAY = 300
MAT_LIEN_LAC_GIAY = 7200
NGAY_GUI = 14
LIEN_HE_MAC_DINH = "liên hệ người quản lý để mua thêm hạn mức"
_TZ = ZoneInfo(MUI_GIO)


def _luc_vn(luc: float) -> datetime:
    return datetime.fromtimestamp(float(luc), _TZ)


def ngay_cua(luc: float) -> str:
    return _luc_vn(luc).strftime("%Y-%m-%d")


def tuan_cua(luc: float) -> str:
    d = _luc_vn(luc).date()
    return (d - timedelta(days=d.weekday())).isoformat()


def tuan_cua_ngay(ngay: str) -> str:
    d = datetime.strptime(ngay, "%Y-%m-%d").date()
    return (d - timedelta(days=d.weekday())).isoformat()


def _thu_hai(tuan: str) -> datetime:
    return datetime.strptime(tuan, "%Y-%m-%d").replace(tzinfo=_TZ)


def het_tuan_luc(tuan: str) -> float:
    return (_thu_hai(tuan) + timedelta(days=7)).timestamp()


def cac_ngay_cua_tuan(tuan: str) -> list:
    goc = _thu_hai(tuan).date()
    return [(goc + timedelta(days=i)).isoformat() for i in range(7)]


def con_lai(tran: int, dung: int, so_du_mua: int) -> int:
    return max(0, tran - dung) + max(0, so_du_mua - max(0, dung - tran))


def het(tran: int, dung: int, so_du_mua: int) -> bool:
    return dung >= tran + so_du_mua


def muc_bao(tran: int, dung: int, so_du_mua: int):
    tong = tran + so_du_mua
    if tong <= 0:
        return 95
    for muc in sorted(MUC_BAO, reverse=True):
        if dung * 100 >= muc * tong:
            return muc
    return None


def so_du_sang_tuan(so_du_mua: int, tran: int, dung_tuan_cu: int) -> int:
    return max(0, so_du_mua - max(0, dung_tuan_cu - tran))


def so_du_dau_tuan(tuan_nay: str, tuan_cu: list, cong_them: list) -> int:
    """Số dư mua thêm dùng được trong `tuan_nay`.

    `tuan_cu`: [(tuan, tran, dung)] các tuần trước `tuan_nay`. `cong_them`: [(luc, so_token)], âm là dòng trừ.
    Đi theo thời gian: trước khi tính một tuần cũ, cộng các lần cộng xảy ra trước khi tuần đó kết thúc; tuần đó
    chỉ trừ được phần đang có, phần vượt còn lại bỏ đi. Cuối cùng cộng mọi lần cộng còn lại (kể cả trong tuần này).
    """
    cong = sorted((float(l), int(s)) for l, s in cong_them)
    i, so_du = 0, 0
    for tuan, tran, dung in sorted(t for t in tuan_cu if t[0] < tuan_nay):
        ket_thuc = het_tuan_luc(tuan)
        while i < len(cong) and cong[i][0] < ket_thuc:
            so_du = max(0, so_du + cong[i][1])
            i += 1
        so_du = max(0, so_du - min(so_du, max(0, int(dung) - int(tran))))
    while i < len(cong):
        so_du = max(0, so_du + cong[i][1])
        i += 1
    return so_du


def trieu(n: int) -> str:
    """Số token đọc theo triệu, kiểu Việt Nam: 182_000_000 → "182", 1_500_000 → "1,5"."""
    x = max(0, int(n)) / 1_000_000
    if x >= 10:
        return str(int(round(x)))
    s = f"{x:.1f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")
