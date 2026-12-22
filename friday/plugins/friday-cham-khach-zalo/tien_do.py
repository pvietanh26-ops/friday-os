"""Tiến độ một chiến dịch: phần trăm hoàn thành, số khách theo nhóm, ước tính số ngày còn lại.

Phần trăm tính theo TIN, không theo khách, để thanh tiến độ nhích dần khi máy gửi bước 1 rồi bước 2:
  - mỗi khách có (số bước) phần việc;
  - khách đã kết thúc (gửi đủ, đã trả lời, không có Zalo, chặn người lạ, lỗi, anh bỏ, chờ anh xem) tính đủ phần;
  - khách đang chăm tính số bước đã gửi; khách chờ tra, chờ gửi tin đầu tính 0.

Ước tính ngày còn lại chỉ là phép chia theo trần mỗi ngày của các tài khoản gửi (tra số, gửi tin), giả định chiến dịch
chạy một mình và số nào cũng có Zalo. Luôn ghi rõ là ước tính.
"""
from __future__ import annotations

import math
import time
from typing import Dict, List

from .kho import KET_THUC

KHONG_TOI = ("khong_zalo", "chan_la", "tu_choi", "loi")


def tinh(tom: Dict[str, dict], so_buoc: int) -> dict:
    """`tom`: kết quả Kho.tom_tat_khach. Trả các con số cho trang và cho trợ lý."""
    so_buoc = max(1, int(so_buoc or 1))
    n = lambda tt: int((tom.get(tt) or {}).get("n") or 0)  # noqa: E731
    tong = sum(int(v.get("n") or 0) for v in tom.values())
    ket_thuc = sum(n(tt) for tt in KET_THUC)
    dang_cham_tin = int((tom.get("dang_cham") or {}).get("tin") or 0)
    xong_phan = ket_thuc * so_buoc + min(dang_cham_tin, n("dang_cham") * so_buoc)
    tong_phan = tong * so_buoc
    pt = 100 if tong and xong_phan >= tong_phan else (int(xong_phan * 100 // tong_phan) if tong_phan else 0)
    return {
        "phan_tram": pt, "tong": tong, "so_buoc": so_buoc,
        "da_xong": ket_thuc,
        "gui_du": n("xong"), "tra_loi": n("tra_loi"), "dang_cham": n("dang_cham"),
        "cho_tra": n("cho_tra"), "cho_gui": n("cho_gui"), "cho_anh": n("cho_anh"), "bo": n("bo"),
        "khong_toi": sum(n(tt) for tt in KHONG_TOI),
        "da_nhan_tin_dau": sum(n(tt) for tt in ("dang_cham", "xong", "tra_loi")),
        "tin_da_gui": sum(int(v.get("tin") or 0) for v in tom.values()),
        "tin_dang_cham": dang_cham_tin,
    }


def uoc_tinh_ngay(td: dict, buoc: List[dict], tai_khoan: List[dict], nghi_chu_nhat: bool = True) -> dict:
    """Số ngày còn lại (ước tính) nếu chiến dịch chạy một mình. `tai_khoan`: các dòng tai_khoan của chiến dịch."""
    dung_duoc = [t for t in tai_khoan if not int(t.get("dung") or 0)]
    tran_tra = sum(int(t.get("tran_tra") or 0) for t in dung_duoc)
    tran_gui = sum(int(t.get("tran_gui") or 0) for t in dung_duoc)
    so_buoc = td["so_buoc"]
    con_tin = (td["cho_tra"] + td["cho_gui"]) * so_buoc + max(0, td["dang_cham"] * so_buoc - td["tin_dang_cham"])
    if not (td["cho_tra"] or td["cho_gui"] or td["dang_cham"]):
        return {"ngay": 0, "chu": "Đã xử lý hết khách."}
    if (td["cho_tra"] and tran_tra <= 0) or tran_gui <= 0:
        return {"ngay": None, "chu": "Không ước tính được: tài khoản gửi đang dừng hoặc trần mỗi ngày bằng 0."}
    ngay_tra = math.ceil(td["cho_tra"] / tran_tra) if td["cho_tra"] else 0
    ngay_gui = math.ceil(con_tin / tran_gui) if con_tin else 0
    cuoi = max([int(b.get("sau_ngay") or 0) for b in buoc] or [0])
    ngay_lam = max(ngay_tra, ngay_gui) + cuoi
    ngay = math.ceil(ngay_lam * 7 / 6) if nghi_chu_nhat else ngay_lam
    nut = "tra số" if ngay_tra >= ngay_gui else "gửi tin"
    return {"ngay": ngay, "nut_that": nut, "tran_tra": tran_tra, "tran_gui": tran_gui,
            "chu": f"Khoảng {ngay} ngày nữa (ước tính, nếu chiến dịch chạy một mình; chậm nhất ở khâu {nut}: "
                   f"{tran_tra} số tra, {tran_gui} tin mỗi ngày)."}


def tong_hop(kho, cd: dict, bay_gio: float = 0) -> dict:
    """Tiến độ đầy đủ của một chiến dịch: phần trăm, con số, gửi hôm nay, ước tính ngày còn lại."""
    from .may_gui import dau_ngay
    tom = kho.tom_tat_khach(cd["id"])
    td = tinh(tom, len(cd["buoc"]))
    tk = [kho.tai_khoan(c) or {"conn_id": c, "tran_tra": 0, "tran_gui": 0} for c in cd["tai_khoan"]]
    td["gui_hom_nay"] = kho.gui_cua_chien_dich(cd["id"], dau_ngay(bay_gio or time.time()))
    td["uoc_tinh"] = uoc_tinh_ngay(td, cd["buoc"], tk, bool(kho.cai_dat().get("nghi_chu_nhat", 1)))
    return td


def thanh_chu(pt: int, rong: int = 20) -> str:
    """Thanh tiến độ bằng chữ cho trợ lý trả lời trong chat: ▓▓▓▓░░░░ 40%."""
    pt = max(0, min(100, int(pt)))
    day = round(pt * rong / 100)
    return "▓" * day + "░" * (rong - day) + f" {pt}%"
