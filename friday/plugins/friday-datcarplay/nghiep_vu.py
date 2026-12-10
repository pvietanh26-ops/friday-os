"""Nghiệp vụ CRM DatCarPlay: ghi khách và mã kích hoạt.

Bản 2.1 (anh Việt Anh chốt 10/12/2026 tối): CRM đọc nhóm Zalo "DatCarplay - Nhận mã" qua nick "Đạt Carplay" (tin đã lưu
trong Hộp thư FRIDAY). Nhóm chỉ có sales và anh Đạt. Sales gửi tên khách, số điện thoại, VIN, đời xe; ZaloBot (chương trình
riêng, không chạy trong FRIDAY) trả mã ngay trong nhóm. CRM chỉ đọc, không nhắn gì vào nhóm:
- tin sales có VIN: ghi khách (thông tin nhắn trước đó trong ít phút được ghép vào); tin không VIN ngay sau một khách
  vừa ghi và không nói khác gì khách đó: bổ sung phần còn thiếu; còn lại giữ chờ VIN;
- tin bot: tách mã, ghép vào khách theo VIN trong tin, hoặc theo tin sales mà bot trả lời (trích dẫn), hoặc khách
  duy nhất đang chờ mã trong 30 phút. Không chắc thì không ghép (ghi nhật ký để anh Đạt nhập tay).
Cách nhóm làm thật (test 10/12/2026 tối): sales TAG bot rồi gửi một dòng "tên - SĐT - địa chỉ - dòng xe - VIN" (VIN có thể
là VIN ngắn); bot nhắc "Đang tạo gói cho VIN: X (Bản: AUTO) - yêu cầu bởi <sales>", rồi gửi FILE gói
"dist_hub_X_AUTO.zip". File gói chính là "mã" của khách: CRM ghi tên file vào ô mã, khách sang "Có mã".

Bản 2 (vẫn còn, chỉ chạy khi có token ZaloBot ở trang quản trị): ZaloBot chạy trong FRIDAY cấp mã cho sales.

Luồng (anh Việt Anh chốt 10/12/2026):
1. Sales nhắn ZaloBot tên khách, số điện thoại, VIN, đời xe (một tin hay nhiều tin). Thiếu gì bot hỏi lại phần đó.
2. Đủ thông tin: CRM ghi khách, tính mã bằng chương trình của anh (may_ma.py), bot trả mã riêng cho sales.
3. VIN đã cấp mã rồi: trả lại đúng mã cũ, không tạo khách trùng.
4. Chỉ sales anh Đạt đã duyệt mới lấy được mã. Người lạ nhắn bot vào danh sách "chờ duyệt".
Trang CRM: danh sách khách, mã, đã cài, đã thu tiền, doanh thu, duyệt sales.

Không có gì ở đây gọi FRIDAY hay Zalo trực tiếp: tin đến và cách gửi do nen.py truyền vào, nên kiểm thử chạy cô lập.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import lich, trich
from .kho import DONG_XE, KET_QUA, Kho, KhongThay, LoiKho
from .may_ma import LoiMa, MayTinhMa

TOI_DA_LAN_GUI = 5

HUONG_DAN = ("Nhắn một tin gồm tên khách, số điện thoại, VIN và đời xe, ví dụ:\n"
             "Anh Hùng 0912345678\nVIN JM7BN327101234567\nMazda 3 2016\n"
             "Thiếu phần nào bot sẽ hỏi lại. Gõ \"huỷ\" để làm lại từ đầu.")
CHUA_DUYET = ("Chào {ten}. Bạn chưa được cấp quyền lấy mã kích hoạt. Nhờ anh Đạt duyệt tên \"{ten}\" trong CRM, "
              "duyệt xong bot sẽ báo.")
DA_DUYET = "Bạn đã được duyệt lấy mã kích hoạt.\n" + HUONG_DAN
CHI_DOC_CHU = "Bot chỉ đọc tin chữ. Gõ tên khách, số điện thoại, VIN, đời xe nhé."
_NHAN_O = {"ten": "tên khách", "sdt": "số điện thoại", "vin": "VIN", "nam_xe": "đời xe (năm)"}
O_BAT_BUOC = ("ten", "sdt", "vin", "nam_xe")
_LENH_HUY = {"huỷ", "hủy", "huy", "/huy", "cancel", "làm lại", "lam lai"}
_LENH_HUONG_DAN = {"hướng dẫn", "huong dan", "help", "/help", "/start", "start", "?", "hd"}


def xe_cua(d: dict) -> str:
    return " ".join(x for x in (str(d.get("dong_xe") or ""), str(d.get("nam_xe") or "")) if x)


def dien_mau(mau: str, d: dict) -> str:
    """Điền {ten} {sdt} {vin} {dong_xe} {nam_xe} {xe} {ma}. Không dùng str.format (mẫu do người gõ, ngoặc lạ làm vỡ)."""
    gt = {"ten": d.get("ten") or "", "sdt": d.get("sdt") or "", "vin": d.get("vin") or "",
          "dong_xe": d.get("dong_xe") or "", "nam_xe": str(d.get("nam_xe") or ""), "xe": xe_cua(d),
          "ma": d.get("ma") or ""}
    return re.sub(r"\{(ten|sdt|vin|dong_xe|nam_xe|xe|ma)\}", lambda m: str(gt[m.group(1)]), str(mau or ""))


def _ngay_vn(ts: Optional[float]) -> str:
    if not ts:
        return ""
    y, m, d = lich.ngay_cua(ts).split("-")
    return f"{d}/{m}/{y}"


class NghiepVu:
    def __init__(self, kho: Kho, may: MayTinhMa, now: Optional[Callable[[], float]] = None):
        self.kho = kho
        self.may = may
        self.now = now or kho.now

    def cd(self) -> Dict[str, Any]:
        return self.kho.cai_dat()

    # =====================================================================
    # ZaloBot
    # =====================================================================
    def xu_ly_tin(self, tin: dict) -> str:
        """Một tin sales nhắn ZaloBot -> câu bot trả lời ("" = im). Mã cấp được KHÔNG nằm trong câu này: nó đi qua
        `bao_ma_cho_sales` (một đường gửi duy nhất, gửi hỏng thì vòng sau gửi lại)."""
        mid, uid = str(tin.get("message_id") or ""), str(tin.get("user_id") or "")
        text = str(tin.get("text") or "").strip()
        if not self.kho.nhan_tin(mid, uid, text):
            return ""
        if tin.get("nhom") or not uid:
            self.kho.ket_qua_tin(mid, "bo_qua_nhom")
            return ""
        s = self.kho.dam_bao_sales(uid, str(tin.get("ten_zalo") or ""), str(tin.get("chat_id") or uid))
        if s["trang_thai"] == "chan":
            self.kho.ket_qua_tin(mid, "sales_bi_chan")
            return ""
        if s["trang_thai"] != "duyet":
            self.kho.ket_qua_tin(mid, "chua_duyet")
            if self.now() - float(s.get("bao_cho_luc") or 0) < 86400:
                return ""          # đã báo trong ngày: không trả lời lặp, kẻo bị lợi dụng để spam
            self.kho.sua_sales(uid, bao_cho_luc=self.now())
            return CHUA_DUYET.replace("{ten}", s.get("ten_zalo") or "bạn")
        if not tin.get("la_chu", True):
            return CHI_DOC_CHU
        lenh = re.sub(r"\s+", " ", text.lower()).strip(" .!")
        if lenh in _LENH_HUY:
            self.kho.luu_nhap(uid, {})
            self.kho.ket_qua_tin(mid, "huy")
            return "Đã huỷ thông tin đang nhắn dở."
        if lenh in _LENH_HUONG_DAN:
            return HUONG_DAN
        cd = self.cd()
        nhap = self.kho.nhap(uid, float(cd.get("nhap_het_han_phut") or 30) * 60)
        doc = trich.doc_tin_sales(text)
        if doc.get("vin") and nhap.get("vin") and doc["vin"] != nhap["vin"]:
            nhap = {}              # VIN khác: khách khác, không ghép với thông tin khách trước
        if not doc and nhap and not nhap.get("ten"):
            ten = trich.ten_tu_tin(text)
            if ten:
                doc = {"ten": ten}
        if not doc:
            self.kho.ket_qua_tin(mid, "khong_doc_duoc")
            return self._cau_thieu(nhap) if nhap else HUONG_DAN
        gop = {**nhap, **doc}
        if any(not gop.get(o) for o in O_BAT_BUOC):
            self.kho.luu_nhap(uid, gop)
            self.kho.ket_qua_tin(mid, "thieu")
            return self._cau_thieu(gop)
        self.kho.luu_nhap(uid, {})
        cau, ket_qua = self._cap_ma_bot(gop, s, str(tin.get("chat_id") or uid))
        self.kho.ket_qua_tin(mid, ket_qua)
        return cau

    @staticmethod
    def _cau_thieu(gop: dict) -> str:
        thieu = [_NHAN_O[o] for o in O_BAT_BUOC if not gop.get(o)]
        co = []
        if gop.get("ten"):
            co.append(f"khách {gop['ten']}")
        if gop.get("sdt"):
            co.append(f"SĐT {gop['sdt']}")
        if gop.get("vin"):
            co.append(f"VIN {gop['vin']}")
        if gop.get("dong_xe") or gop.get("nam_xe"):
            co.append(xe_cua(gop))
        cau = "Còn thiếu: " + ", ".join(thieu) + "."
        if co:
            cau += "\nĐã có: " + ", ".join(co) + "."
        return cau + "\nNhắn tiếp phần còn thiếu, hoặc gõ \"huỷ\" để làm lại."

    def _cap_ma_bot(self, info: dict, s: dict, chat: str) -> Tuple[str, str]:
        vin = str(info["vin"])
        cu = self.kho.ca_theo_vin(vin)
        da_co = next((c for c in cu if c["ma_tt"] == "co" and c["ma"]), None)
        if da_co:
            self.kho.ghi_viec("tra_lai_ma", f"VIN {vin} cho sales {s['user_id']}", ai="bot")
            return (f"VIN {vin} đã cấp mã ngày {_ngay_vn(da_co.get('ma_luc'))} (khách {da_co['ten']} - "
                    f"{da_co['sdt']}).\nMã kích hoạt: {da_co['ma']}"), "tra_lai_ma"
        cd = self.cd()
        tran = int(cd.get("tran_ma_moi_ngay") or 50)
        dau_ngay = lich.khoang_ngay(lich.hom_nay(self.now()))[0]
        if self.kho.dem_ca_cua_sales(s["user_id"], dau_ngay) >= tran:
            return (f"Hôm nay bạn đã lấy {tran} mã, chạm giới hạn mỗi ngày. Nhờ anh Đạt nâng giới hạn trong CRM "
                    "nếu cần."), "tran_ngay"
        ten_sales = s.get("ten") or s.get("ten_zalo") or ""
        o = {"ten": str(info.get("ten") or "")[:80], "sdt": str(info.get("sdt") or ""),
             "dong_xe": str(info.get("dong_xe") or ""), "nam_xe": info.get("nam_xe"), "vin": vin}
        if cu:      # VIN đã ghi mà chưa có mã (chờ, lỗi): dùng lại hồ sơ đó, cập nhật thông tin mới nhất
            ca = self.kho.sua_ca(cu[0]["id"], ma_tt="cho", ma_loi="", sales_id=s["user_id"], sales_ten=ten_sales,
                                 sales_chat=chat, da_bao_sales=False, so_lan_bao=0, an=False, **o)
        else:
            ca = self.kho.them_ca(nguon="bot", sales_id=s["user_id"], sales_ten=ten_sales, sales_chat=chat,
                                  ma_tt="cho", **o)
        self.kho.ghi_viec("ghi_khach_bot", f"ca {ca['id']} VIN {vin}", ai=ten_sales)
        ca = self._tinh(ca)
        if ca["ma_tt"] == "co":
            return "", "cap_ma"
        if ca["ma_tt"] == "loi":
            return (f"Không tính được mã cho VIN {vin}: {ca['ma_loi']}\nKiểm lại VIN rồi gửi lại; VIN đúng mà vẫn "
                    "lỗi thì nhờ anh Đạt xem."), "loi_ma"
        return (f"Đã ghi khách {ca['ten']} - VIN {vin}. Hệ thống chưa tính được mã lúc này, có mã bot sẽ nhắn lại "
                "ngay."), "cho_ma"

    def _tinh(self, ca: dict) -> dict:
        try:
            ma = self.may.tinh(ca["vin"], ca.get("dong_xe") or "", ca.get("nam_xe"))
        except LoiMa as e:
            return self.kho.sua_ca(ca["id"], ma_tt="cho" if e.chua_cai else "loi", ma_loi=str(e))
        self.kho.ghi_viec("tinh_ma", f"ca {ca['id']} VIN {ca['vin']}", ket_qua="ok")
        return self.kho.sua_ca(ca["id"], ma=ma, ma_tt="co", ma_loi="", ma_luc=self.now(), da_bao_sales=False,
                               so_lan_bao=0)

    def tinh_ma_cho(self) -> int:
        """Khách đang chờ mã (lúc ghi chưa có chương trình tính mã): có chương trình rồi thì tính."""
        if not self.may.co():
            return 0
        n = 0
        for ca in self.kho.ca_can_tinh_ma():
            if self._tinh(ca)["ma_tt"] == "co":
                n += 1
        return n

    def bao_ma_cho_sales(self, gui: Callable[[str, str], Tuple[bool, str]]) -> int:
        """Gửi mã cho sales đã xin (một đường gửi duy nhất). Hỏng thì để vòng sau gửi lại, tối đa 5 lần."""
        n = 0
        mau = self.cd().get("mau_tra_ma") or ""
        for ca in self.kho.ca_can_bao_sales(TOI_DA_LAN_GUI):
            ok, _loi = gui(ca["sales_chat"], dien_mau(mau, ca))
            if ok:
                self.kho.sua_ca(ca["id"], da_bao_sales=True, so_lan_bao=int(ca.get("so_lan_bao") or 0) + 1)
                n += 1
            else:
                self.kho.sua_ca(ca["id"], so_lan_bao=int(ca.get("so_lan_bao") or 0) + 1)
        for t in self.kho.thu_can_gui(TOI_DA_LAN_GUI):
            ok, _loi = gui(t["chat"], t["text"])
            self.kho.xong_thu(t["id"], ok)
            n += 1 if ok else 0
        return n

    def vong_nen(self, gui: Callable[[str, str], Tuple[bool, str]]) -> Dict[str, int]:
        return {"tinh_ma": self.tinh_ma_cho(), "da_gui": self.bao_ma_cho_sales(gui)}

    # =====================================================================
    # Nhóm Zalo nhận mã (bản 2.1): CHỈ ĐỌC tin nhóm đã lưu trong Hộp thư FRIDAY
    # =====================================================================
    PHUT_BO_SUNG = 10          # tin không VIN trong bao lâu sau khách vừa ghi thì được coi là phần bổ sung
    PHUT_CHO_MA = 30           # bot trả mã không VIN, không trích dẫn: ghép vào khách DUY NHẤT đang chờ trong khoảng này

    def ten_bot(self) -> str:
        """Tên bot trả mã trong nhóm (để bỏ phần tag "@Bot ..." khỏi tin sales). "" khi chưa thấy bot."""
        b = self.kho.trang_thai().get("bot_ma_tu_nhan")
        b = b if isinstance(b, dict) else {}
        bot_id = str(self.cd().get("bot_ma_id") or "")
        return str(b.get("ten") or "") if (not bot_id or str(b.get("id") or "") == bot_id) else ""

    def la_bot_ma(self, tin: dict) -> bool:
        bot_id = str(self.cd().get("bot_ma_id") or "")
        if bot_id:
            return str(tin.get("sender_id") or "") == bot_id
        # Zalo bắt tên bot mở đầu bằng chữ "Bot": người thật trong nhóm (sales, anh Đạt) không có tên như vậy.
        return trich.chuan_hoa(str(tin.get("sender_name") or "")).strip().lower().startswith("bot")

    def xu_ly_tin_nhom(self, tin: dict) -> str:
        """Một tin trong nhóm nhận mã (dạng tin của Hộp thư FRIDAY) -> việc đã làm. Không trả câu nào: CRM không nhắn nhóm."""
        if not tin.get("id"):
            return "bo_qua"
        mid = "nhom:" + str(tin["id"])
        uid = str(tin.get("sender_id") or "")
        text = str(tin.get("text") or "").strip()
        if not self.kho.nhan_tin(mid, uid, text):
            return "trung"
        kq = self._xu_ly_tin_nhom(tin, uid, text)
        self.kho.ket_qua_tin(mid, kq)
        return kq

    def _xu_ly_tin_nhom(self, tin: dict, uid: str, text: str) -> str:
        if str(tin.get("sender_type") or "") == "ai":
            return "bo_qua_ai"            # bot tư vấn của FRIDAY (nếu nó lỡ nói trong nhóm)
        loai = str(tin.get("message_type") or "text")
        if not uid:
            return "bo_qua"
        luc = float(tin.get("created_at") or self.now())
        if self.la_bot_ma(tin):
            self.kho.dat_trang_thai(bot_ma_tu_nhan={"id": uid, "ten": str(tin.get("sender_name") or "")[:80]})
            if loai == "file":
                return self._nhan_goi_tu_bot(tin, text, luc)
            if loai != "text" or not text:
                return "bo_qua"
            return self._nhan_ma_tu_bot(tin, text, uid, luc)
        if loai != "text" or not text:
            return "bo_qua"
        s = self.kho.dam_bao_sales(uid, str(tin.get("sender_name") or ""), "", trang_thai_moi="duyet")
        if s["trang_thai"] == "chan":
            return "sales_bi_chan"
        ten_bot = self.ten_bot()
        if trich.co_goi_bot(text, ten_bot):
            # Tin tag bot xin gói: một tin là đủ một khách, không ghép thông tin nhắn trước.
            doc = trich.doc_tin_yeu_cau(text, ten_bot)
            if doc.get("vin"):
                ca = self._ghi_ca_nhom(doc, s, luc)
                self._nho_tin_khach(tin, uid, ca)
                return f"ghi_khach:{ca['id']}"
            doc.pop("khac", None)
        elif len(text) > 400:
            return "khong_doc_duoc"       # tin dài (giới thiệu sản phẩm, hướng dẫn) không phải thông tin một khách
        else:
            doc = trich.doc_tin_sales(text)
        if not doc:
            return "khong_doc_duoc"
        khoa = "nhom:" + uid
        nhap = self.kho.nhap(khoa, float(self.cd().get("nhap_het_han_phut") or 30) * 60)
        if doc.get("vin"):
            gop = {**nhap, **doc} if nhap.get("vin") in (None, "", doc["vin"]) else dict(doc)
            self.kho.luu_nhap(khoa, {})
            ca = self._ghi_ca_nhom(gop, s, luc)
            self._nho_tin_khach(tin, uid, ca)
            return f"ghi_khach:{ca['id']}"
        truoc = self.kho.ca_moi_nhat_cua_sales(uid, "nhom", luc - self.PHUT_BO_SUNG * 60)
        if truoc and not nhap and self._la_phan_bo_sung(truoc, doc):
            ca = self.kho.sua_ca(truoc["id"], **{k: v for k, v in doc.items() if truoc.get(k) in (None, "")})
            return f"bo_sung:{ca['id']}"
        self.kho.luu_nhap(khoa, {**nhap, **doc})
        return "nhap"

    def _nho_tin_khach(self, tin: dict, uid: str, ca: dict) -> None:
        ext = str(tin.get("external_message_id") or "")
        if ext:     # để tin bot trích dẫn tin này tìm ra đúng khách
            self.kho.nhan_tin("zmsg:" + ext, uid, "")
            self.kho.ket_qua_tin("zmsg:" + ext, f"ca:{ca['id']}")

    def _ca_vin(self, vin: str) -> Optional[dict]:
        cu = self.kho.ca_theo_vin(str(vin or "").upper()) if vin else []
        return cu[0] if cu else None

    def _ghi_tu_tin_cu(self, vin: str, nguoi: str, luc: float) -> Optional[dict]:
        """Bot nhắc một VIN CRM chưa có khách: tìm lại tin sales gần đây có VIN đó (đọc lại với tên bot đã biết).
        Không thấy tin thì vẫn ghi khách với VIN và tên sales bot nêu, để anh Đạt bổ sung."""
        ten_bot = self.ten_bot()
        for t in self.kho.tin_gan_day("nhom:", 200):
            if float(t["luc"]) < luc - 2 * 3600 or vin.lower() not in str(t.get("text") or "").lower():
                continue
            s = self.kho.sales(t["user_id"])
            if not s or s["trang_thai"] == "chan":
                continue
            doc = trich.doc_tin_yeu_cau(t["text"], ten_bot)
            doc["vin"] = vin
            return self._ghi_ca_nhom(doc, s, luc)
        if not nguoi:
            return None
        s = next((x for x in self.kho.ds_sales() if nguoi in (x["ten_zalo"], x["ten"])), None)
        return self._ghi_ca_nhom({"vin": vin}, s or {"user_id": "", "ten": nguoi, "ten_zalo": nguoi}, luc)

    def _bot_dang_tao(self, tao: dict, luc: float) -> str:
        ca = self._ca_vin(tao["vin"]) or self._ghi_tu_tin_cu(tao["vin"], tao.get("nguoi") or "", luc)
        if not ca:
            return "bot_dang_tao"
        if ca["ma_tt"] != "co":
            self.kho.sua_ca(ca["id"], ma_tt="cho", ma_loi="")
        return f"bot_dang_tao:{ca['id']}"

    def _nhan_goi_tu_bot(self, tin: dict, text: str, luc: float) -> str:
        """Bot gửi FILE gói ("dist_hub_<VIN>_<bản>.zip"): đó là mã của khách. Ghi tên file vào ô mã."""
        dinh_kem = (tin.get("metadata") or {}).get("attachment")
        ten_tep = str(text or "").strip()
        if not ten_tep and isinstance(dinh_kem, dict):
            ten_tep = str(dinh_kem.get("name") or dinh_kem.get("title") or "").strip()
        if not ten_tep:
            return "bo_qua"
        g = trich.doc_ten_tep_goi(ten_tep)
        ca = self._ca_vin(g["vin"]) if g else None
        if not ca:
            hoa = ten_tep.upper()
            cho = [c for c in self.kho.ca_nhom_cho_ma(luc - 2 * 3600) if c["vin"] and c["vin"] in hoa]
            ca = cho[0] if len(cho) == 1 else None
        if not ca and g:
            ca = (self._ghi_tu_tin_cu(g["vin"], "", luc)
                  or self._ghi_ca_nhom({"vin": g["vin"]}, {"user_id": "", "ten": "", "ten_zalo": ""}, luc))
        if not ca:
            self.kho.ghi_viec("goi_chua_ghep", ten_tep[:300], ai="bot nhóm")
            return "goi_chua_ghep"
        if ca["ma"] == ten_tep and ca["ma_tt"] == "co":
            return f"ma_trung:{ca['id']}"
        o = {"ma": ten_tep[:500], "ma_tt": "co", "ma_loi": "", "ma_luc": luc, "da_bao_sales": True}
        if ca["ma"] and ca["ma"] != ten_tep:
            o["ma_cu"] = ca["ma"]
        self.kho.sua_ca(ca["id"], **o)
        self.kho.ghi_viec("goi_tu_bot_nhom", f"ca {ca['id']}: {ten_tep[:120]}", ai="bot nhóm")
        return f"goi:{ca['id']}"

    @staticmethod
    def _la_phan_bo_sung(ca: dict, doc: dict) -> bool:
        """Có ít nhất một ô khách còn trống, và không ô nào nói khác khách đó (nói khác là khách mới)."""
        moi = False
        for k, v in doc.items():
            cu = ca.get(k)
            if cu in (None, ""):
                moi = True
            elif str(cu).strip().lower() != str(v).strip().lower():
                return False
        return moi

    def _ghi_ca_nhom(self, gop: dict, s: dict, luc: float) -> dict:
        vin = str(gop["vin"]).upper()
        o = {k: gop[k] for k in ("ten", "sdt", "dong_xe", "nam_xe") if gop.get(k)}
        if "ten" in o:
            o["ten"] = str(o["ten"])[:80]
        if gop.get("khac"):
            o["ghi_chu"] = "Sales ghi: " + str(gop["khac"])[:200]
        ten_sales = str(s.get("ten") or s.get("ten_zalo") or "")
        cu = self.kho.ca_theo_vin(vin)
        if cu:      # VIN đã có (sales gửi lại, hay đã nhập tay): chỉ điền ô còn trống, không ghi đè ô anh Đạt đã sửa
            ca = cu[0]
            them = {k: v for k, v in o.items() if ca.get(k) in (None, "")}
            if not ca.get("sales_id") and s.get("user_id"):
                them.update(sales_id=s["user_id"], sales_ten=ten_sales)
            if them:
                ca = self.kho.sua_ca(ca["id"], **them)
            self.kho.ghi_viec("khach_nhom_gui_lai", f"ca {ca['id']} VIN {vin}", ai=ten_sales)
            return ca
        ca = self.kho.them_ca(nguon="nhom", sales_id=str(s.get("user_id") or ""), sales_ten=ten_sales, ma_tt="cho",
                              da_bao_sales=True, vin=vin, tao_luc=luc, **o)
        self.kho.ghi_viec("ghi_khach_nhom", f"ca {ca['id']} VIN {vin}", ai=ten_sales)
        return ca

    def _nhan_ma_tu_bot(self, tin: dict, text: str, uid: str, luc: float) -> str:
        tao = trich.doc_tin_bot_tao_goi(text)
        if tao:
            return self._bot_dang_tao(tao, luc)
        vin = trich.vin_trong_tin_bot(text)
        rt = (tin.get("metadata") or {}).get("replyTo")
        rt = rt if isinstance(rt, dict) else {}
        ca = None
        if vin:
            cu = self.kho.ca_theo_vin(vin)
            ca = cu[0] if cu else None
        if not ca and rt.get("msgId"):
            t = self.kho.tra_tin("zmsg:" + str(rt["msgId"]))
            m = re.match(r"ca:(\d+)$", str((t or {}).get("ket_qua") or ""))
            ca = self.kho.ca(int(m.group(1))) if m else None
        ma = trich.tach_ma(text, (ca or {}).get("vin") or vin)
        if not ma:
            if ca and ca["ma_tt"] != "co" and trich.la_cau_loi(text):
                self.kho.sua_ca(ca["id"], ma_tt="loi", ma_loi=text.splitlines()[0][:200])
                return f"bot_bao_loi:{ca['id']}"
            return "bot_khong_co_ma"
        if not ca and vin:
            # Bot trả mã cho VIN CRM chưa thấy (tin sales đọc không ra): ghi khách theo tin bot, sales là người được trích.
            sid = str(rt.get("senderId") or "")
            s = (self.kho.dam_bao_sales(sid, str(rt.get("senderName") or ""), "", trang_thai_moi="duyet") if sid
                 else {"user_id": "", "ten": "", "ten_zalo": ""})
            doc = trich.doc_tin_sales(text)
            doc.pop("ten", None)            # tên trong tin bot dễ đọc nhầm, để anh Đạt điền
            ca = self._ghi_ca_nhom({**doc, "vin": vin}, s, luc)
        if not ca:
            dang_cho = self.kho.ca_nhom_cho_ma(luc - self.PHUT_CHO_MA * 60)
            if len(dang_cho) == 1:
                ca = dang_cho[0]
        if not ca:
            self.kho.ghi_viec("ma_chua_ghep", text[:400], ai="bot nhóm")
            return "ma_chua_ghep"
        if ca["ma"] == ma and ca["ma_tt"] == "co":
            return f"ma_trung:{ca['id']}"
        o = {"ma": ma, "ma_tt": "co", "ma_loi": "", "ma_luc": luc, "da_bao_sales": True}
        if ca["ma"] and ca["ma"] != ma:
            o["ma_cu"] = ca["ma"]
        self.kho.sua_ca(ca["id"], **o)
        self.kho.ghi_viec("ma_tu_bot_nhom", f"ca {ca['id']}", ai="bot nhóm")
        return f"ma:{ca['id']}"

    # =====================================================================
    # Trang CRM
    # =====================================================================
    def _ra(self, ca: dict) -> dict:
        d = {k: ca.get(k) for k in ("id", "ten", "sdt", "dong_xe", "nam_xe", "vin", "ma", "ma_tt", "ma_loi", "ma_luc",
                                    "ma_cu", "nguon", "sales_ten", "ket_qua", "so_tien", "da_thu", "ngay_thu",
                                    "ngay_cai", "ghi_chu", "an", "tao_luc", "da_bao_sales")}
        d["xe"] = xe_cua(ca)
        d["ngay"] = lich.ngay_cua(ca["tao_luc"])
        return d

    @staticmethod
    def _thuoc(ca: dict, loc: str) -> bool:
        if loc == "an":
            return bool(ca["an"])
        if ca["an"]:
            return False
        if loc == "cho_ma":
            return ca["ma_tt"] in ("cho", "loi")
        if loc == "chua_cai":
            return ca["ma_tt"] == "co" and ca["ket_qua"] == "chua_cai"
        if loc == "chua_thu":
            return ca["ket_qua"] == "da_cai" and not ca["da_thu"]
        if loc == "da_thu":
            return bool(ca["da_thu"])
        return True

    def ds_ca(self, loc: str = "tat_ca", q: str = "") -> dict:
        tat_ca = self.kho.ds_ca()
        dem = {m: sum(1 for c in tat_ca if self._thuoc(c, m))
               for m in ("tat_ca", "cho_ma", "chua_cai", "chua_thu", "da_thu", "an")}
        ds = [c for c in tat_ca if self._thuoc(c, loc)]
        q = str(q or "").strip().lower()
        if q:
            ds = [c for c in ds if any(q in str(c.get(k) or "").lower() for k in ("ten", "sdt", "vin", "ma", "sales_ten"))]
        return {"ds": [self._ra(c) for c in ds[:500]], "dem": dem}

    def _lay(self, cid: Any) -> dict:
        try:
            ca = self.kho.ca(int(cid))
        except (TypeError, ValueError):
            ca = None
        if not ca:
            raise KhongThay("Không có khách này.")
        return ca

    @staticmethod
    def kiem_o(d: dict) -> dict:
        """Kiểm và chuẩn hoá các ô hồ sơ; ô lạ bị bỏ, giá trị sai thì LoiKho."""
        ra: Dict[str, Any] = {}
        for k, v in d.items():
            if k == "ten":
                ra[k] = re.sub(r"\s+", " ", str(v or "")).strip()[:80]
            elif k == "sdt":
                v = str(v or "").strip()
                so = trich.chuan_sdt(v) if v else ""
                if v and not so:
                    raise LoiKho("Số điện thoại không hợp lệ (số di động Việt Nam, 10 số).")
                ra[k] = so
            elif k == "vin":
                v = re.sub(r"[\s\-.]", "", str(v or "")).upper()
                if v and not trich.chuan_vin(v):
                    raise LoiKho("VIN phải đủ 17 ký tự (không có chữ I, O, Q), hoặc VIN ngắn 6-16 ký tự có cả chữ và số.")
                ra[k] = v
            elif k == "dong_xe":
                v = str(v or "").strip()
                if v and v not in DONG_XE:
                    raise LoiKho("Dòng xe không hợp lệ.")
                ra[k] = v
            elif k == "nam_xe":
                if v in (None, ""):
                    ra[k] = None
                else:
                    try:
                        n = int(v)
                    except (TypeError, ValueError):
                        raise LoiKho("Đời xe phải là năm, ví dụ 2016.")
                    if not 2000 <= n <= 2030:
                        raise LoiKho("Đời xe phải là năm từ 2000 đến 2030.")
                    ra[k] = n
            elif k == "ket_qua":
                if v not in KET_QUA:
                    raise LoiKho("Kết quả không hợp lệ.")
                ra[k] = v
            elif k == "so_tien":
                if v in (None, ""):
                    ra[k] = None
                else:
                    try:
                        n = int(str(v).replace(".", "").replace(",", "").strip())
                    except ValueError:
                        raise LoiKho("Số tiền phải là số (đồng).")
                    if not 0 <= n <= 1_000_000_000:
                        raise LoiKho("Số tiền không hợp lệ.")
                    ra[k] = n
            elif k == "da_thu":
                ra[k] = bool(v)
            elif k in ("ngay_thu", "ngay_cai"):
                v = str(v or "").strip()
                if v and not lich.la_ngay(v):
                    raise LoiKho("Ngày dạng năm-tháng-ngày.")
                ra[k] = v
            elif k == "ghi_chu":
                ra[k] = str(v or "").strip()[:1000]
        return ra

    def _vin_trung(self, vin: str, tru_id: int = 0) -> None:
        if not vin:
            return
        khac = [c for c in self.kho.ca_theo_vin(vin) if c["id"] != tru_id]
        if khac:
            raise LoiKho(f"VIN này đã có trong CRM (khách {khac[0]['ten'] or 'chưa tên'}, ngày "
                         f"{_ngay_vn(khac[0]['tao_luc'])}).")

    def _bo_sung(self, ca: dict, o: dict) -> dict:
        """Đánh dấu đã cài / đã thu tiền mà chưa ghi ngày: lấy hôm nay. Đã thu mà chưa có số tiền: lấy giá bán."""
        hom_nay = lich.hom_nay(self.now())
        moi = {**ca, **o}
        if o.get("ket_qua") == "da_cai" and not moi.get("ngay_cai"):
            o["ngay_cai"] = hom_nay
        if o.get("da_thu") is True:
            if not moi.get("ngay_thu"):
                o["ngay_thu"] = hom_nay
            gia = self.cd().get("gia_ban")
            if moi.get("so_tien") is None and gia:
                o["so_tien"] = int(gia)
        return o

    def luu_ca(self, cid: Any, thay: dict, ai: str = "") -> dict:
        ca = self._lay(cid)
        o = self.kiem_o({k: v for k, v in (thay or {}).items() if k in KET_QUA_O})
        if "vin" in o and o["vin"] != ca["vin"]:
            self._vin_trung(o["vin"], ca["id"])
            # Mã đi theo VIN: đổi VIN thì mã cũ không còn đúng. Giữ mã cũ để tra, tính lại cho VIN mới.
            if ca["ma"]:
                o["ma_cu"] = ca["ma"]
            o.update(ma="", ma_tt="cho", ma_loi="", ma_luc=None)
        o = self._bo_sung(ca, o)
        ca = self.kho.sua_ca(ca["id"], **o)
        self.kho.ghi_viec("sua_khach", f"ca {ca['id']}: {', '.join(sorted(o))}", ai=ai)
        if "vin" in o and ca["vin"] and ca["ma_tt"] == "cho" and ca["nguon"] != "nhom" and self.may.co():
            ca = self._tinh(ca)
        return self._ra(ca)

    def them_ca(self, d: dict, ai: str = "") -> dict:
        o = self.kiem_o({k: v for k, v in (d or {}).items() if k in KET_QUA_O})
        if not o.get("ten"):
            raise LoiKho("Nhập tên khách.")
        self._vin_trung(o.get("vin") or "")
        ma = str((d or {}).get("ma") or "").strip()[:500]
        o = self._bo_sung({}, o)
        if ma:
            o.update(ma=ma, ma_tt="co", ma_luc=self.now())
        ca = self.kho.them_ca(nguon="tay", sales_ten=ai, **o)
        self.kho.ghi_viec("them_khach", f"ca {ca['id']}", ai=ai)
        if not ma and ca["vin"] and (d or {}).get("cap_ma") and self.may.co():
            ca = self._tinh(ca)
        return self._ra(ca)

    def cap_ma(self, cid: Any, ai: str = "") -> dict:
        ca = self._lay(cid)
        if not ca["vin"]:
            raise LoiKho("Khách chưa có VIN.")
        if ca["ma_tt"] == "co" and ca["ma"]:
            raise LoiKho("Khách đã có mã.")
        if not self.may.co():
            raise LoiKho("Chưa cài chương trình tính mã trên máy chủ. Nhờ anh Việt Anh cài.")
        ca = self._tinh(ca)
        self.kho.ghi_viec("cap_ma_tay", f"ca {ca['id']}", ket_qua=ca["ma_tt"], ai=ai)
        return self._ra(ca)

    def an_ca(self, cid: Any, an: bool) -> dict:
        return self._ra(self.kho.sua_ca(self._lay(cid)["id"], an=bool(an)))

    # ---------- doanh thu ----------
    def doanh_thu(self, ky: str = "hom_nay", tu: str = "", den: str = "") -> dict:
        tu, den = lich.khoang_ky(ky, self.now(), tu, den)
        cd = self.cd()
        ds = [c for c in self.kho.ds_ca() if not c["an"]]
        trong = lambda ngay: bool(ngay) and tu <= ngay <= den     # noqa: E731
        ma_cap = [c for c in ds if c["ma_tt"] == "co" and c.get("ma_luc") and trong(lich.ngay_cua(c["ma_luc"]))]
        da_cai = [c for c in ds if c["ket_qua"] == "da_cai" and trong(c["ngay_cai"])]
        theo = "ngay_cai" if cd.get("doanh_thu_theo") == "ngay_cai" else "ngay_thu"
        da_thu = [c for c in ds if c["da_thu"] and c.get("so_tien") and trong(c[theo])]
        chua_thu = [c for c in ds if c["ket_qua"] == "da_cai" and not c["da_thu"]]
        gia = cd.get("gia_ban")
        tien_chua = [c.get("so_tien") if c.get("so_tien") is not None else gia for c in chua_thu]
        theo_sales = Counter((c["sales_ten"] or "Không rõ") if c["nguon"] in ("bot", "nhom") else "Nhập tay trên CRM"
                             for c in ma_cap)
        return {"tu": tu, "den": den, "so_ma_cap": len(ma_cap), "so_ca_cai": len(da_cai),
                "doanh_thu": sum(int(c["so_tien"]) for c in da_thu), "so_ca_thu": len(da_thu),
                "so_ca_chua_thu": len(chua_thu),
                "tien_chua_thu": sum(int(x) for x in tien_chua if x) if all(x is not None for x in tien_chua) else None,
                "theo_sales": [{"ten": t, "so": n} for t, n in theo_sales.most_common()],
                "doanh_thu_theo": theo, "gia_ban": gia}

    # ---------- sales ----------
    def ds_sales(self) -> List[dict]:
        dau_ngay = lich.khoang_ngay(lich.hom_nay(self.now()))[0]
        tong = Counter(c["sales_id"] for c in self.kho.ds_ca() if c["sales_id"])
        ra = []
        for s in self.kho.ds_sales():
            ra.append({"user_id": s["user_id"], "ten": s["ten"] or s["ten_zalo"] or "(chưa có tên)",
                       "ten_zalo": s["ten_zalo"], "trang_thai": s["trang_thai"], "tao_luc": s["tao_luc"],
                       "hom_nay": self.kho.dem_ca_cua_sales(s["user_id"], dau_ngay), "tong": tong.get(s["user_id"], 0)})
        return ra

    def sua_sales(self, user_id: Any, viec: str, ten: str = "", ai: str = "") -> List[dict]:
        uid = str(user_id or "")
        s = self.kho.sales(uid)
        if not s:
            raise KhongThay("Không có sales này.")
        ten = re.sub(r"\s+", " ", str(ten or "")).strip()[:60]
        if viec == "duyet":
            truoc = s["trang_thai"]
            self.kho.sua_sales(uid, trang_thai="duyet", ten=ten or s["ten"] or s["ten_zalo"])
            if truoc != "duyet" and s.get("chat"):
                self.kho.them_thu(s["chat"], DA_DUYET)
        elif viec == "chan":
            self.kho.sua_sales(uid, trang_thai="chan")
            self.kho.luu_nhap(uid, {})
        elif viec == "doi_ten":
            if not ten:
                raise LoiKho("Nhập tên sales.")
            self.kho.sua_sales(uid, ten=ten)
        elif viec == "xoa":
            self.kho.xoa_sales(uid)
        else:
            raise LoiKho("Không rõ việc.")
        self.kho.ghi_viec("sales_" + viec, f"{uid} {ten}", ai=ai)
        return self.ds_sales()

    # ---------- quản trị ----------
    def thu_tinh_ma(self, vin: str, dong_xe: str = "", nam_xe: Any = None) -> dict:
        o = self.kiem_o({"vin": vin, "dong_xe": dong_xe, "nam_xe": nam_xe})
        if not o.get("vin"):
            raise LoiKho("Nhập VIN để thử.")
        try:
            return {"ma": self.may.tinh(o["vin"], o.get("dong_xe") or "", o.get("nam_xe"))}
        except LoiMa as e:
            raise LoiKho(str(e))

    def trang_thai_bot(self) -> dict:
        tt = self.kho.trang_thai()
        cd = self.cd()
        nhip = float(tt.get("nhip_luc") or 0)
        conv = int(cd.get("nhom_conv") or 0)
        nhip_nhom = float(tt.get("nhom_nhip") or 0)
        tu_nhan = tt.get("bot_ma_tu_nhan") if isinstance(tt.get("bot_ma_tu_nhan"), dict) else {}
        return {"ten_bot": tt.get("ten_bot") or "", "loi": tt.get("loi") or "", "nhan_luc": tt.get("nhan_luc") or 0,
                "dang_chay": bool(nhip) and self.now() - nhip < 120, "nhip_luc": nhip,
                "co_token": bool(cd.get("zalo_bot_token")), "co_chuong_trinh": self.may.co(),
                # Nhóm nhận mã (bản 2.1)
                "nhom_conv": conv, "doc_nhom": bool(conv) and self.now() - nhip_nhom < 120,
                "nhom_doc_luc": tt.get("nhom_doc_luc") or 0, "nhom_loi": tt.get("nhom_loi") or "",
                "bot_ma_id": str(cd.get("bot_ma_id") or ""),
                "bot_ma_tu_nhan": str(tu_nhan.get("ten") or "") if not cd.get("bot_ma_id") else ""}


KET_QUA_O = ("ten", "sdt", "dong_xe", "nam_xe", "vin", "ket_qua", "so_tien", "da_thu", "ngay_thu", "ngay_cai", "ghi_chu")
