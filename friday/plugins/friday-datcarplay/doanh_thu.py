"""Doanh thu, chi phí mã, lợi nhuận và bảng đối chiếu mã ↔ ca thành công, cho một khoảng ngày (giờ VN).

- Doanh thu: tổng `so_tien` của ca đã thu tiền theo ngày thu (mặc định) hoặc ca đã cài theo ngày cài.
- Chi phí: số mã × giá mỗi mã. Số mã đếm "mỗi mã khác nhau một lần, vào ngày gửi đầu tiên" (mặc định) hoặc
  "mỗi lần gửi". Chưa có giá mã thì chi phí và lợi nhuận là None (trang hiện "?"), không đoán.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from .kho import Kho
from .lich import ngay_cua


def _trong(ngay: str, tu: str, den: str) -> bool:
    return bool(ngay) and tu <= ngay <= den


def tong_hop(kho: Kho, tk: str, tu: str, den: str, cd: dict) -> Dict[str, object]:
    ds = kho.ds_khach(tk)
    theo_ngay_thu = cd.get("doanh_thu_theo") != "ngay_cai"
    ca_cai = [k for k in ds if k["ket_qua"] == "da_cai" and _trong(k.get("ngay_cai") or "", tu, den)]
    if theo_ngay_thu:
        ca_tien = [k for k in ds if k["da_thu"] and _trong(k.get("ngay_thu") or "", tu, den)]
    else:
        ca_tien = ca_cai
    doanh_thu = sum(int(k.get("so_tien") or 0) for k in ca_tien)
    thieu_tien = [k["id"] for k in ca_tien if not k.get("so_tien")]

    ma_ky = kho.ds_ma(tu, den)
    if cd.get("tinh_phi_theo") == "moi_lan_gui":
        so_ma = len(ma_ky)
    else:
        dau = kho.ma_dau_tien()
        so_ma = sum(1 for m, ngay in dau.items() if _trong(ngay, tu, den))
    gia = cd.get("gia_moi_ma")
    chi_phi: Optional[int] = int(gia) * so_ma if isinstance(gia, (int, float)) and gia >= 0 else None
    loi_nhuan: Optional[int] = doanh_thu - chi_phi if chi_phi is not None else None

    # Đối chiếu.
    theo_id = {k["id"]: k for k in ds}
    gop: Dict[str, dict] = {}
    for m in ma_ky:
        g = gop.setdefault(m["ma"], {"ma": m["ma"], "ma_id": m["id"], "so_lan": 0, "lan_dau": m["gui_luc"],
                                     "khach_id": m["khach_id"], "ghep_tay": bool(m["ghep_tay"])})
        g["so_lan"] += 1
    khop, chua_khop = [], []
    for g in gop.values():
        k = theo_id.get(g["khach_id"]) if g["khach_id"] else None
        g["ngay"] = ngay_cua(g["lan_dau"])
        if k:
            g["khach"] = {"id": k["id"], "ten": k["ten"], "ket_qua": k["ket_qua"]}
            khop.append(g)
        else:
            chua_khop.append(g)
    co_ma = kho.khach_co_ma()
    # Khách thêm tay (chốt trước khi có CRM) không có mã gửi anh Luyện để đối chiếu: không đưa vào danh sách này.
    ca_khong_ma = [{"id": k["id"], "ten": k["ten"], "ngay_cai": k["ngay_cai"]} for k in ca_cai
                   if k["id"] not in co_ma and not str(k.get("chat") or "").startswith("tay:")]

    ngay_doi_soat = kho.ds_doi_soat(tu, den)
    chua_thu = [k for k in ds if k["ket_qua"] == "da_cai" and not k["da_thu"]]
    so_ma_cap = sum(1 for k in ds if k.get("ma_luc") and _trong(ngay_cua(float(k["ma_luc"])), tu, den))
    return {
        "tu": tu, "den": den,
        "so_ca_thanh_cong": len(ca_cai),
        "so_ca_thu_tien": len(ca_tien),
        "so_ca_chua_thu": len(chua_thu),
        "tien_chua_thu": sum(int(k.get("so_tien") or 0) for k in chua_thu),
        "so_ma_cap": so_ma_cap,
        "doanh_thu": doanh_thu,
        "ca_thieu_so_tien": thieu_tien,
        "so_ma": so_ma,
        "gia_moi_ma": gia if isinstance(gia, (int, float)) else None,
        "chi_phi": chi_phi,
        "loi_nhuan": loi_nhuan,
        "doi_chieu": {"khop": khop, "chua_khop": chua_khop, "ca_khong_ma": ca_khong_ma},
        "ngay_co_the_thieu": [d["ngay"] for d in ngay_doi_soat if d["thieu"]],
        "ngay_loi": [d["ngay"] for d in ngay_doi_soat if d["trang_thai"] == "loi"],
        "ngay_da_doi_soat": [d["ngay"] for d in ngay_doi_soat if d["trang_thai"] in ("xong", "loi")],
    }


def tin_cua_ngay(tin_kho: List[dict], tin_zalo: List[dict], dau: float, cuoi: float) -> List[dict]:
    """Gộp tin CHÍNH anh Đạt gửi (`human`) trong ngày từ kho FRIDAY và từ lịch sử Zalo, bỏ trùng theo id tin Zalo."""
    ra: Dict[str, dict] = {}
    for m in list(tin_kho) + list(tin_zalo):
        if m.get("sender_type") != "human":
            continue
        t = float(m.get("created_at") or 0)
        if not (dau <= t < cuoi):
            continue
        khoa = str(m.get("external_message_id") or "") or f"kho:{m.get('id')}"
        text = str(m.get("text") or "")
        # Tin trong kho đôi khi chưa có id Zalo: cùng chữ, lệch dưới 10 giây thì coi là một tin.
        if khoa not in ra and any(x["text"] == text and abs(x["created_at"] - t) < 10 for x in ra.values()):
            continue
        ra.setdefault(khoa, {"khoa": khoa, "text": text, "created_at": t,
                             "message_type": str(m.get("message_type") or "text")})
    return sorted(ra.values(), key=lambda x: x["created_at"])
