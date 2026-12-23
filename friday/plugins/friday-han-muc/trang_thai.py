"""Trạng thái hạn mức trên máy nhân viên: tuần này dùng bao nhiêu, còn bao nhiêu, có bị chặn không, báo trước.

Hạn mức (trần, số dư mua thêm) nhận từ FRIDAY chủ lần cuối. Mất liên lạc qua ranh giới tuần thì tự mang số dư sang
từng tuần theo công thức của so_hoc, để vẫn chặn đúng khi không gọi được FRIDAY chủ.
"""
from __future__ import annotations

import threading
import time

from . import so_hoc
from .cong import loi_chan

NHO_GIAY = 5


class TrangThaiNV:
    def __init__(self, kho, cau_hinh: dict, bao, kich_dong_bo, dong_ho=time.time):
        self.kho, self.cau_hinh, self.bao, self.kich_dong_bo, self.dong_ho = (kho, cau_hinh, bao, kich_dong_bo,
                                                                            dong_ho)
        self._khoa = threading.Lock()
        self._nho = None   # (lúc tính, số)

    def _tinh(self, luc: float) -> dict:
        tuan = so_hoc.tuan_cua(luc)
        dung = self.kho.dung_tuan(tuan)
        hm = self.kho.han_muc()
        lien_he = ((hm or {}).get("lien_he") or so_hoc.LIEN_HE_MAC_DINH).strip()
        if hm is None:
            tran, so_du = so_hoc.TRAN_MAC_DINH, 0
        else:
            tran, so_du, w = int(hm.get("tran_tuan") or 0), int(hm.get("so_du_mua") or 0), str(hm.get("tuan") or "")
            buoc = 0
            while w and w < tuan and buoc < 520:
                so_du = so_hoc.so_du_sang_tuan(so_du, tran, self.kho.dung_tuan(w))
                w, buoc = so_hoc.tuan_cua(so_hoc.het_tuan_luc(w)), buoc + 1
        so = {"tuan": tuan, "dung": dung, "tran": tran, "so_du_mua": so_du, "lien_he": lien_he,
              "het": so_hoc.het(tran, dung, so_du)}
        with self._khoa:
            self._nho = (luc, so)
        return so

    def _so(self) -> dict:
        luc = self.dong_ho()
        with self._khoa:
            nho = self._nho
        if nho is not None and 0 <= luc - nho[0] <= NHO_GIAY:
            return nho[1]
        return self._tinh(luc)

    def _loi_cau_hinh(self, lien_he: str) -> str:
        return f"Cấu hình hạn mức trên máy này bị lỗi.\nMuốn dùng tiếp: {lien_he.rstrip('.')}."

    def kiem(self):
        so = self._so()
        if self.cau_hinh.get("vai") != "nhan_vien":
            return self._loi_cau_hinh(so["lien_he"])
        return loi_chan(so["lien_he"]) if so["het"] else None

    def tinh_hinh(self, luc=None) -> dict:
        luc = self.dong_ho() if luc is None else luc
        so = self._tinh(luc)
        loi_ch = self.cau_hinh.get("loi", "") if self.cau_hinh.get("vai") != "nhan_vien" else ""
        bi_chan = so["het"] or bool(loi_ch)
        loi = self._loi_cau_hinh(so["lien_he"]) if loi_ch else (loi_chan(so["lien_he"]) if so["het"] else "")
        return {"vai": "nhan_vien", "tuan": so["tuan"], "dung": so["dung"], "tran": so["tran"],
                "so_du_mua": so["so_du_mua"], "con_lai": so_hoc.con_lai(so["tran"], so["dung"], so["so_du_mua"]),
                "bi_chan": bi_chan, "loi_chan": loi, "loi_cau_hinh": loi_ch,
                "lam_moi_luc": so_hoc.het_tuan_luc(so["tuan"]), "lien_he": so["lien_he"],
                "ten": (self.kho.han_muc() or {}).get("ten") or "", "dong_bo": self.kho.trang_thai_dong_bo()}

    def sau_khi_dem(self) -> None:
        so = self._tinh(self.dong_ho())
        tuan = so["tuan"]
        if so["het"]:
            if not self.kho.da_bao(tuan, "het"):
                for m in ("80", "95", "het"):
                    self.kho.danh_dau_bao(tuan, m)
                self.bao(loi_chan(so["lien_he"]))
                self.kich_dong_bo()
            return
        muc = so_hoc.muc_bao(so["tran"], so["dung"], so["so_du_mua"])
        if muc and not self.kho.da_bao(tuan, str(muc)):
            for m in so_hoc.MUC_BAO:
                if m <= muc:
                    self.kho.danh_dau_bao(tuan, str(m))
            tong = so["tran"] + so["so_du_mua"]
            self.bao(f"Đã dùng {muc}% hạn mức token tuần này ({so_hoc.trieu(so['dung'])}/{so_hoc.trieu(tong)} "
                     f"triệu token). Muốn thêm hạn mức: {so['lien_he'].rstrip('.')}.")
