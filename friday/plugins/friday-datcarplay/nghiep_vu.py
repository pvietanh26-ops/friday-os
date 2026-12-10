"""Nghiệp vụ CRM DatCarPlay: danh sách khách kèm tiến độ, xem chat, sửa hồ sơ, soạn nháp bằng AI, gửi tin, gửi media,
đối soát mã anh Luyện, doanh thu, vòng nền và dòng gợi ý cho AI.

Mọi chỗ chạm lõi FRIDAY đi qua `self.cong` (cong.CongThat, hoặc bản giả khi kiểm thử).
"""
from __future__ import annotations

import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import doanh_thu as dt
from . import pheu, trich
from .cong import LoiCong, tk_key
from .kho import DONG_XE, KET_QUA, TIEN_TO_TAY, USB, Kho, KhongThay, LoiKho
from .lich import da_qua_gio, hom_nay, khoang_ky, khoang_ngay, la_ngay, ngay_cua

MAX_CHU = 2000
IM_TRUOC_KHI_SOAN = 40          # giây khách im rồi AI mới soạn (khách hay nhắn nhiều tin liền)
CHI_SOAN_TIN_TRONG = 6 * 3600   # không soạn cho tin cũ hơn 6 giờ (lần đầu bật, tránh soạn hàng loạt)
GAN_BOT_MOI = 300
LOAI_MEDIA = {".mp4": "video", ".mov": "video", ".jpg": "anh", ".jpeg": "anh", ".png": "anh", ".webp": "anh"}
TRAN_MEDIA = {"video": 100 * 1024 * 1024, "anh": 10 * 1024 * 1024}
_DUONG_MAY = re.compile(r"(?:/opt/|/home/|/Users/|/root/|/tmp/|/var/|[A-Za-z]:\\)\S+")
_DANG_GUI: set = set()          # hội thoại đang gửi (chặn hai lượt gửi chồng nhau)

BO_LOC = {
    "tat_ca": "Tất cả", "moi": "Mới", "cho_vin": "Chờ VIN", "cho_usb": "Chờ USB", "can_nhac": "Cần nhắc USB",
    "cho_cai": "Chờ cài", "chua_thu": "Chưa thu tiền", "da_thu": "Đã thu", "that_bai": "Không cài được",
    "an": "Đã ẩn",
}


class NghiepVu:
    def __init__(self, kho: Kho, cong, thu_muc_media: Path, now=time.time):
        self.kho = kho
        self.cong = cong
        self.media_dir = Path(thu_muc_media)
        self.now = now
        self._lan_gan_bot = 0.0

    # ---------- cấu hình ----------
    def cd(self) -> dict:
        return self.kho.cai_dat()

    def _conn(self) -> str:
        c = str(self.cd().get("conn_id") or "")
        if not c:
            raise LoiKho("Chưa chọn nick Zalo cho CRM (trang quản trị).")
        return c

    def _hop_le(self, conv: Optional[dict], cd: dict) -> bool:
        if not conv:
            return False
        return (conv.get("channel_account_id") == tk_key(str(cd.get("conn_id") or ""))
                and conv.get("chat_type") == "private"
                and str(conv.get("external_chat_id") or "") not in self._chat_noi_bo(cd))

    @staticmethod
    def _chat_noi_bo(cd: dict) -> set:
        """Chat không phải khách: bot mã, nhóm nhận mã, chat anh Luyện cũ, chat anh chọn bỏ qua."""
        return ({str(cd.get(k) or "") for k in ("bot_ma_chat", "nhom_nhan_ma", "luyen_chat")} - {""}) \
            | {str(x) for x in cd.get("bo_qua_chat") or []}

    def lay_chat(self, cid: Any, cho_an: bool = False, can_zalo: bool = False) -> tuple:
        """(hội thoại, hồ sơ khách) nếu cid là chat riêng hợp lệ của nick Đạt Carplay; KhongThay nếu không.
        Khách thêm tay có id dạng "t-<số>": trả (None, hồ sơ); việc cần chat Zalo (`can_zalo`) thì báo lỗi."""
        if isinstance(cid, str) and cid.startswith("t-"):
            try:
                kid = int(cid[2:])
            except ValueError:
                raise KhongThay("không có khách này")
            k = self.kho.khach_theo_id(kid)
            if (not k or k["tk"] != tk_key(str(self.cd().get("conn_id") or ""))
                    or not str(k["chat"]).startswith(TIEN_TO_TAY) or (k["an"] and not cho_an)):
                raise KhongThay("không có khách này")
            if can_zalo:
                raise LoiKho("Khách thêm tay không có chat Zalo trong CRM.")
            return None, k
        try:
            cid = int(cid)
        except (TypeError, ValueError):
            raise KhongThay("không có cuộc chat này")
        cd = self.cd()
        conv = self.cong.chi_tiet(cid)
        if not self._hop_le(conv, cd):
            raise KhongThay("không có cuộc chat này")
        k = self.kho.dam_bao_khach(conv["channel_account_id"], str(conv["external_chat_id"]), cid,
                                   str(conv.get("title") or ""))
        if k["an"] and not cho_an:
            raise KhongThay("không có cuộc chat này")
        return conv, k

    # ---------- danh sách ----------
    @staticmethod
    def _nhap(conv: dict) -> Optional[dict]:
        d = ((conv or {}).get("metadata") or {}).get("draft")
        if not isinstance(d, dict) or not str(d.get("text") or "").strip():
            return None
        return {"text": str(d["text"]), "ts": float(d.get("ts") or 0),
                "for_message_id": int(d.get("for_message_id") or 0)}

    def ds_khach(self, loc: str = "tat_ca", q: str = "") -> dict:
        cd = self.cd()
        conn = self._conn()
        now = self.now()
        co_ma = self.kho.khach_co_ma()
        ra, dem = [], {k: 0 for k in BO_LOC}
        qq = str(q or "").strip().lower()
        for conv in self.cong.ds_chat(conn, 200):
            if not self._hop_le(conv, cd):
                continue
            k = self.kho.dam_bao_khach(conv["channel_account_id"], str(conv["external_chat_id"]), int(conv["id"]),
                                       str(conv.get("title") or ""))
            gd = pheu.giai_doan(k)
            nhac = pheu.can_nhac_usb(k, float(conv.get("last_message_at") or 0), now, cd)
            nhan = {"tat_ca", gd} | ({"can_nhac"} if nhac else set()) | ({"chua_thu"} if gd == "da_cai" else set())
            if k["an"]:
                nhan = {"an"}
            for n in nhan:
                if n in dem:
                    dem[n] += 1
            if loc not in nhan:
                continue
            if qq and qq not in str(k.get("ten") or conv.get("title") or "").lower() and qq not in (k.get("vin") or "").lower():
                continue
            nh = self._nhap(conv)
            ra.append({
                "id": int(conv["id"]), "ten": str(conv.get("title") or k.get("ten") or ""),
                "tin_cuoi": _sach(str(conv.get("last_message") or ""))[:160],
                "luc": float(conv.get("last_message_at") or 0),
                "ai_nhan_cuoi": str(conv.get("last_sender_type") or ""),
                "chua_doc": int(conv.get("unread_count") or 0),
                "dong_xe": k["dong_xe"], "nam_xe": k["nam_xe"], "co_vin": bool(k["vin"]), "co_ma": k["id"] in co_ma,
                "usb": k["usb"], "giai_doan": gd, "can_nhac": nhac, "co_nhap": bool(nh),
                "nguoi_lo": str(conv.get("mode") or "") == "human",
                "ma_tt": k.get("ma_tt") or "", "co_ma_kh": bool(k.get("ma")), "du_thong_tin": pheu.du_thong_tin(k),
                "tu_dong": k["tu_dong"],
            })
        for k in self.kho.ds_khach(tk_key(conn)):
            if not str(k["chat"]).startswith(TIEN_TO_TAY):
                continue
            gd = pheu.giai_doan(k)
            nhan = {"an"} if k["an"] else ({"tat_ca", gd} | ({"chua_thu"} if gd == "da_cai" else set()))
            for n in nhan:
                if n in dem:
                    dem[n] += 1
            if loc not in nhan:
                continue
            if qq and qq not in str(k.get("ten") or "").lower() and qq not in (k.get("vin") or "").lower() \
                    and qq not in (k.get("sdt") or ""):
                continue
            ngay = k.get("ngay_cai") or k.get("ngay_thu") or ""
            ra.append({
                "id": f"t-{k['id']}", "ten": k["ten"], "tay": True,
                "tin_cuoi": "Khách thêm tay" + (f" · {k['sdt']}" if k.get("sdt") else ""),
                "luc": float(k.get("tao_luc") or 0), "ngay": ngay, "ai_nhan_cuoi": "", "chua_doc": 0,
                "dong_xe": k["dong_xe"], "nam_xe": k["nam_xe"], "co_vin": bool(k["vin"]), "co_ma": k["id"] in co_ma,
                "usb": k["usb"], "giai_doan": gd, "can_nhac": False, "co_nhap": False, "nguoi_lo": False, "tu_dong": [],
                "ma_tt": k.get("ma_tt") or "", "co_ma_kh": bool(k.get("ma")), "du_thong_tin": pheu.du_thong_tin(k),
            })
        return {"ds": ra, "dem": dem, "bo_loc": BO_LOC, "giai_doan": pheu.GIAI_DOAN}

    def them_khach(self, d: Dict[str, Any]) -> dict:
        """Khách đã chốt ghi tay (không có chat Zalo trong CRM): tạo hồ sơ rồi lưu các ô như form Hồ sơ xe."""
        ten = str(d.get("ten") or "").strip()
        if not ten:
            raise LoiKho("Cần tên khách.")
        conn = self._conn()
        k = self.kho.them_khach_tay(tk_key(conn), ten[:80])
        cid = f"t-{k['id']}"
        try:
            self.luu_khach(cid, {o: v for o, v in d.items() if o != "ten"})
        except LoiKho:
            self.kho._x("DELETE FROM khach WHERE id=?", (k["id"],))   # dữ liệu sai thì không để lại hồ sơ rỗng
            raise
        return self.chat(cid)

    # ---------- một cuộc chat ----------
    def chat(self, cid: Any, after_id: int = 0, before_id: int = 0) -> dict:
        conv, k = self.lay_chat(cid, cho_an=True)
        if conv is None:
            return {"id": f"t-{k['id']}", "ten": k["ten"], "tay": True, "tin": [], "nhap": None,
                    "khach": _khach_ra(k), "giai_doan": pheu.giai_doan(k), "co_ma": k["id"] in self.kho.khach_co_ma(),
                    "co_bot": False, "che_do": "", "tu_tra_loi": bool(self.cd().get("ai_tu_tra_loi", True)),
                    "can_nhac": False}
        tin = self.cong.tin_nhan(int(conv["id"]), limit=60, before_id=int(before_id or 0), after_id=int(after_id or 0))
        nh = self._nhap(conv)
        if nh:
            # Nháp cũ: đã có câu trả lời (anh Đạt nhắn từ điện thoại hoặc gửi từ đây) mới hơn nháp.
            moi_nhat = max((float(m.get("created_at") or 0) for m in tin if m.get("sender_type") in ("human", "ai")),
                           default=0)
            nh["cu"] = moi_nhat > nh["ts"]
        cd = self.cd()
        return {
            "id": int(conv["id"]), "ten": str(conv.get("title") or k.get("ten") or ""),
            "tin": [_tin_ra(m) for m in tin], "nhap": nh,
            "khach": _khach_ra(k), "giai_doan": pheu.giai_doan(k),
            "co_ma": k["id"] in self.kho.khach_co_ma(),
            "co_bot": bool(conv.get("bot_id")),
            "che_do": str(conv.get("mode") or "ai"),
            "tu_tra_loi": bool(cd.get("ai_tu_tra_loi", True)),
            "can_nhac": pheu.can_nhac_usb(k, float(conv.get("last_message_at") or 0), self.now(), cd),
        }

    def luu_khach(self, cid: Any, d: Dict[str, Any]) -> dict:
        conv, k = self.lay_chat(cid, cho_an=True)
        thay: Dict[str, Any] = {}
        if "sdt" in d:
            v = re.sub(r"[\s.\-()]", "", str(d.get("sdt") or ""))
            if v and not re.match(r"^\+?\d{8,15}$", v):
                raise LoiKho("Số điện thoại không hợp lệ.")
            thay["sdt"] = v
        if "ten" in d and conv is None:
            v = str(d.get("ten") or "").strip()
            if not v:
                raise LoiKho("Cần tên khách.")
            thay["ten"] = v[:80]
        if "dong_xe" in d:
            v = str(d.get("dong_xe") or "")
            if v and v not in DONG_XE:
                raise LoiKho("Dòng xe không hợp lệ.")
            thay["dong_xe"] = v
        if "nam_xe" in d:
            v = d.get("nam_xe")
            if v in (None, ""):
                thay["nam_xe"] = None
            else:
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    raise LoiKho("Năm xe phải là số.")
                if not 2000 <= v <= 2030:
                    raise LoiKho("Năm xe từ 2000 đến 2030.")
                thay["nam_xe"] = v
        if "vin" in d:
            v = re.sub(r"[\s\-.]", "", str(d.get("vin") or "")).upper()
            if v and not trich._hop_le_vin(v):
                raise LoiKho("VIN phải đủ 17 ký tự chữ và số (không có I, O, Q).")
            thay["vin"] = v
        if "usb" in d:
            if d.get("usb") not in USB:
                raise LoiKho("Trạng thái USB không hợp lệ.")
            thay["usb"] = d["usb"]
        if "ket_qua" in d:
            if d.get("ket_qua") not in KET_QUA:
                raise LoiKho("Kết quả không hợp lệ.")
            thay["ket_qua"] = d["ket_qua"]
        if "so_tien" in d:
            v = d.get("so_tien")
            if v in (None, ""):
                thay["so_tien"] = None
            else:
                try:
                    v = int(str(v).replace(".", "").replace(",", "").strip())
                except ValueError:
                    raise LoiKho("Số tiền phải là số.")
                if not 0 <= v <= 1_000_000_000:
                    raise LoiKho("Số tiền không hợp lệ.")
                thay["so_tien"] = v
        if "da_thu" in d:
            thay["da_thu"] = bool(d.get("da_thu"))
        for o in ("ngay_thu", "ngay_cai"):
            if o in d:
                v = str(d.get(o) or "")
                if v and not la_ngay(v):
                    raise LoiKho("Ngày không hợp lệ.")
                thay[o] = v
        if "ghi_chu" in d:
            thay["ghi_chu"] = str(d.get("ghi_chu") or "")[:1000]
        # Điền sẵn cho tiện: đánh dấu đã cài thì ghi ngày cài và giá bán mặc định; tick đã thu thì ghi ngày thu.
        hn = hom_nay(self.now())
        ket_qua = thay.get("ket_qua", k["ket_qua"])
        if ket_qua == "da_cai" and not thay.get("ngay_cai", k["ngay_cai"]):
            thay["ngay_cai"] = hn
        if ket_qua == "da_cai" and thay.get("so_tien", k["so_tien"]) is None:
            gia = self.cd().get("gia_ban")
            if isinstance(gia, (int, float)) and gia > 0:
                thay["so_tien"] = int(gia)
        if thay.get("da_thu", k["da_thu"]) and not thay.get("ngay_thu", k["ngay_thu"]):
            thay["ngay_thu"] = hn
        k2 = self.kho.sua_khach(k["id"], thay, tay=True)
        if k2.get("vin"):
            self.kho.ghep_tu_dong(k2["vin"], k2["id"])
        return {"khach": _khach_ra(k2), "giai_doan": pheu.giai_doan(k2)}

    def an_khach(self, cid: Any, an: bool) -> dict:
        _conv, k = self.lay_chat(cid, cho_an=True)
        self.kho.dat_cot(k["id"], an=1 if an else 0)
        return {"ok": True}

    # ---------- AI soạn, gửi ----------
    async def soan(self, cid: Any, kieu: str = "thuong", ai: str = "") -> dict:
        conv, _k = self.lay_chat(cid, can_zalo=True)
        if not conv.get("bot_id"):
            raise LoiKho("Nick này chưa có bot gắn (trang quản trị), nên AI chưa soạn được.")
        chi_dan = str(self.cd().get("loi_nhac_usb") or "") if kieu == "nhac_usb" else ""
        try:
            r = await self.cong.ai_soan(int(conv["id"]), chi_dan)
        except LoiCong as e:
            raise LoiKho(str(e))
        self.kho.ghi_viec("soan", int(conv["id"]), kieu, "ok" if r.get("ok") else str(r.get("error") or "")[:200])
        if not r.get("ok"):
            raise LoiKho(_loi_soan(r))
        if r.get("silent"):
            return {"ok": True, "text": "", "im_lang": True}
        return {"ok": True, "text": str(r.get("text") or "")}

    async def gui(self, cid: Any, req_id: str, text: str, loai: str, nhac_usb: bool = False, ai: str = "") -> dict:
        conv, k = self.lay_chat(cid, can_zalo=True)
        text = str(text or "").strip()
        if not text:
            raise LoiKho("Tin trống.")
        if len(text) > MAX_CHU:
            raise LoiKho(f"Tin dài quá {MAX_CHU} ký tự.")
        if loai not in ("nhap", "tay"):
            raise LoiKho("Kiểu gửi không hợp lệ.")
        req_id = _req(req_id)
        cid = int(conv["id"])
        if not self.kho.giu_req(req_id, ai, "gui_" + loai, cid, text[:200]):
            return {"ok": True, "trung": True, "ket_qua": self.kho.ket_qua_req(req_id)}
        if cid in _DANG_GUI:
            self.kho.xong_req(req_id, "bo: dang gui tin khac")
            raise LoiKho("Đang gửi một tin khác cho khách này, đợi vài giây.")
        _DANG_GUI.add(cid)
        try:
            try:
                r = await (self.cong.gui_nhap(cid, text) if loai == "nhap" else self.cong.gui_tay(cid, text))
            except LoiCong as e:
                self.kho.xong_req(req_id, "loi: " + str(e))
                raise LoiKho(str(e))
        finally:
            _DANG_GUI.discard(cid)
        if not r.get("ok"):
            self.kho.xong_req(req_id, "loi: " + str(r.get("error") or ""))
            raise LoiKho("Chưa gửi được: " + str(r.get("error") or "lỗi không rõ"))
        self.kho.xong_req(req_id, "ok")
        if nhac_usb:
            self.kho.dat_cot(k["id"], lan_nhac_cuoi=self.now(), so_lan_nhac=int(k.get("so_lan_nhac") or 0) + 1)
        return {"ok": True}

    def dat_che_do(self, cid: Any, che_do: str) -> dict:
        """Một chat: "ai" = bot trả lời tiếp, "human" = anh Đạt tự lo (bot im ở chat này). Giống nút trong Hộp thư."""
        if che_do not in ("ai", "human"):
            raise LoiKho("Chế độ không hợp lệ.")
        conv, _k = self.lay_chat(cid, can_zalo=True)
        self.cong.dat_che_do(int(conv["id"]), che_do)
        return {"ok": True, "che_do": che_do}

    async def bo_nhap(self, cid: Any) -> dict:
        conv, _k = self.lay_chat(cid, can_zalo=True)
        try:
            r = await self.cong.bo_nhap(int(conv["id"]))
        except LoiCong as e:
            raise LoiKho(str(e))
        return {"ok": bool(r.get("ok"))}

    def tep_media(self, mid: Any) -> tuple:
        try:
            m = self.kho.media(int(mid))
        except (TypeError, ValueError):
            m = None
        if not m:
            raise KhongThay("không có file này")
        goc = self.media_dir.resolve()
        p = (goc / str(m["tep"])).resolve()
        if goc not in p.parents or not p.is_file():
            raise KhongThay("không có file này")
        return m, p

    async def gui_media(self, cid: Any, req_id: str, mid: Any, ai: str = "") -> dict:
        conv, _k = self.lay_chat(cid, can_zalo=True)
        m, p = self.tep_media(mid)
        req_id = _req(req_id)
        cid = int(conv["id"])
        if not self.kho.giu_req(req_id, ai, "gui_media", cid, m["ten"]):
            return {"ok": True, "trung": True, "ket_qua": self.kho.ket_qua_req(req_id)}
        if cid in _DANG_GUI:
            self.kho.xong_req(req_id, "bo: dang gui tin khac")
            raise LoiKho("Đang gửi một tin khác cho khách này, đợi vài giây.")
        _DANG_GUI.add(cid)
        try:
            ok, loi = await self.cong.gui_tep(str(self.cd()["conn_id"]), str(conv["external_chat_id"]), p,
                                              m["loai"] == "anh")
        finally:
            _DANG_GUI.discard(cid)
        self.kho.xong_req(req_id, "ok" if ok else "loi: " + loi)
        if not ok:
            raise LoiKho("Chưa gửi được file: " + (loi or "lỗi không rõ"))
        return {"ok": True}

    # ---------- media (trang quản trị) ----------
    def them_media(self, ten_goc: str, nguon: Path) -> dict:
        duoi = Path(str(ten_goc or "")).suffix.lower()
        loai = LOAI_MEDIA.get(duoi)
        if not loai:
            raise LoiKho("Chỉ nhận video .mp4, .mov hoặc ảnh .jpg, .png, .webp.")
        co = Path(nguon).stat().st_size
        if co <= 0 or co > TRAN_MEDIA[loai]:
            raise LoiKho(f"File {loai} quá lớn (tối đa {TRAN_MEDIA[loai] // (1024 * 1024)} MB).")
        self.media_dir.mkdir(parents=True, exist_ok=True)
        tep = uuid.uuid4().hex + duoi
        Path(nguon).replace(self.media_dir / tep)
        ten = Path(str(ten_goc)).stem[:80] or loai
        return {"id": self.kho.them_media(loai, ten, tep), "loai": loai, "ten": ten}

    def xoa_media(self, mid: Any) -> dict:
        m = self.kho.xoa_media(int(mid))
        if m:
            p = (self.media_dir / str(m["tep"])).resolve()
            if self.media_dir.resolve() in p.parents and p.is_file():
                p.unlink()
        return {"ok": bool(m)}

    def ds_media(self) -> List[dict]:
        return [{"id": m["id"], "loai": m["loai"], "ten": m["ten"]} for m in self.kho.ds_media()]

    # ---------- đối soát, doanh thu ----------
    async def doi_soat_ngay(self, ngay: str) -> dict:
        cd = self.cd()
        conn = self._conn()
        luyen = str(cd.get("luyen_chat") or "")
        if not luyen:
            raise LoiKho("Chưa chọn chat anh Luyện (trang quản trị).")
        if not la_ngay(ngay) or ngay > hom_nay(self.now()):
            raise LoiKho("Ngày không hợp lệ.")
        if not self.kho.nhan_doi_soat(ngay):
            return {"ok": False, "dang_chay": True}
        dau, cuoi = khoang_ngay(ngay)
        try:
            tin_kho: List[dict] = []
            cid = self.cong.conversation_id_of(conn, luyen)
            if cid:
                truoc = 0
                for _ in range(30):
                    trang = self.cong.tin_nhan(cid, limit=200, before_id=truoc)
                    if not trang:
                        break
                    tin_kho.extend(trang)
                    if float(trang[0].get("created_at") or 0) < dau:
                        break
                    truoc = int(trang[0]["id"])
            thieu = False
            try:
                tin_zalo, du = await self.cong.lich_su(conn, luyen, int(dau * 1000), int(cuoi * 1000) - 1)
                thieu = not du
            except Exception as e:      # noqa: BLE001 - Zalo lỗi thì vẫn đối soát bằng kho, đánh dấu có thể thiếu
                tin_zalo, thieu = [], True
                print(f"[friday-datcarplay] đọc lịch sử Zalo lỗi: {type(e).__name__}: {e}")
            tin = dt.tin_cua_ngay(tin_kho, tin_zalo, dau, cuoi)
            kieu = str(cd.get("kieu_ma") or "vin")
            so_ma = so_anh = 0
            tk = tk_key(conn)
            for m in tin:
                if m["message_type"] in ("image", "photo"):
                    so_anh += 1
                for ma in trich.tach_ma(m["text"], kieu):
                    if self.kho.them_ma(ma, m["khoa"], m["created_at"], ngay_cua(m["created_at"])):
                        so_ma += 1
                    ung = self.kho.khach_theo_vin(tk, ma)
                    if len(ung) == 1:
                        self.kho.ghep_tu_dong(ma, ung[0]["id"])
            self.kho.xong_doi_soat(ngay, len(tin), so_ma, so_anh, thieu)
            return {"ok": True, "ngay": ngay, "so_tin": len(tin), "so_ma_moi": so_ma, "so_anh": so_anh,
                    "co_the_thieu": thieu}
        except Exception as e:      # noqa: BLE001
            self.kho.xong_doi_soat(ngay, 0, 0, 0, True, f"{type(e).__name__}: {e}")
            raise

    def doanh_thu(self, ky: str = "hom_nay", tu: str = "", den: str = "") -> dict:
        cd = self.cd()
        conn = self._conn()
        a, b = khoang_ky(ky, self.now(), tu, den)
        return dt.tong_hop(self.kho, tk_key(conn), a, b, cd)

    def ghep_ma(self, ma_id: Any, cid: Any) -> dict:
        kid = None
        if cid not in (None, "", 0, "0"):
            _conv, k = self.lay_chat(cid, cho_an=True)
            kid = k["id"]
        try:
            self.kho.ghep_ma(int(ma_id), kid, tay=True)
        except (TypeError, ValueError):
            raise KhongThay("không có mã này")
        return {"ok": True}

    # ---------- vòng nền ----------
    async def vong_nen(self) -> Dict[str, int]:
        cd = self.cd()
        conn = str(cd.get("conn_id") or "")
        kq = {"chuyen_nhap": 0, "tu_dien": 0, "tu_soan": 0, "doi_soat": 0}
        if not conn:
            return kq
        now = self.now()
        if now - self._lan_gan_bot > GAN_BOT_MOI:
            self._lan_gan_bot = now
            try:
                self.cong.gan_bot_thieu()
            except Exception:      # noqa: BLE001
                pass
        tu_tra_loi = bool(cd.get("ai_tu_tra_loi", True))
        ung_vien = []
        for conv in self.cong.ds_chat(conn, 200):
            if not self._hop_le(conv, cd):
                continue
            cid = int(conv["id"])
            k = self.kho.dam_bao_khach(conv["channel_account_id"], str(conv["external_chat_id"]), cid,
                                       str(conv.get("title") or ""))
            # Chế độ "AI chỉ soạn nháp": giữ chat riêng ở "A.I. soạn" để bot không tự gửi.
            # Chế độ "bot tự trả lời" (mặc định từ 27/11/2026): không đụng tới chế độ của chat.
            if not tu_tra_loi and conv.get("mode") == "ai":
                self.cong.dat_che_do(cid, "draft")
                kq["chuyen_nhap"] += 1
            if k["an"]:
                continue
            kq["tu_dien"] += self._tu_dien(cid, k, str(conv.get("contact") or ""))
            if (conv.get("last_sender_type") == "customer" and conv.get("bot_id")
                    and IM_TRUOC_KHI_SOAN <= now - float(conv.get("last_message_at") or 0) <= CHI_SOAN_TIN_TRONG):
                ung_vien.append((float(conv.get("last_message_at") or 0), cid, k, conv))
        if not tu_tra_loi and cd.get("tu_soan") and ung_vien:
            tran = int(cd.get("tran_nhap_moi_gio") or 20)
            if self.kho.dem_viec("tu_soan", now - 3600) < tran:
                for _luc, cid, k, conv in sorted(ung_vien, key=lambda x: x[0]):
                    lcm = self.cong.last_customer_message_id(cid)
                    nh = self._nhap(conv)
                    if not lcm or k["ai_da_soan_cho"] == lcm or (nh and nh["for_message_id"] == lcm):
                        continue
                    self.kho.dat_cot(k["id"], ai_da_soan_cho=lcm)
                    try:
                        r = await self.cong.ai_soan(cid, "")
                        ket = "ok" if r.get("ok") else str(r.get("error") or r.get("code") or "")[:200]
                    except Exception as e:      # noqa: BLE001
                        ket = f"{type(e).__name__}: {e}"[:200]
                    self.kho.ghi_viec("tu_soan", cid, "", ket)
                    kq["tu_soan"] += 1
                    break       # mỗi vòng một nháp
        # Anh tự tạo được mã từ 10/12/2026: bỏ đối soát mã anh Luyện. Thay bằng xin mã tự động từ bot mã.
        if cd.get("bot_ma_chat") and cd.get("xin_ma_tu_dong", True):
            try:
                kq["xin_ma"] = await self._xin_ma(conn, cd, now)
            except Exception as e:      # noqa: BLE001
                print(f"[friday-datcarplay] xin mã lỗi: {type(e).__name__}: {e}")
        return kq

    # ---------- xin mã tự động ----------
    async def _xin_ma(self, conn: str, cd: dict, now: float) -> int:
        """Một bước của hàng xin mã. MỖI LẦN MỘT VIN: đang chờ bot mã trả thì chỉ xem đã có trả lời chưa; xong mới gửi VIN kế.
        Nhờ vậy mã bot mã trả luôn thuộc đúng ca vừa xin. Trả 1 nếu có việc (gửi hoặc nhận), 0 nếu không."""
        tk = tk_key(conn)
        ds = [k for k in self.kho.ds_khach(tk) if not k["an"]]
        bot_chat = str(cd["bot_ma_chat"])
        dang = [k for k in ds if k.get("ma_tt") == "dang_xin"]
        if dang:
            k = dang[0]
            cid_bot = self.cong.conversation_id_of(conn, bot_chat)
            tra = None
            if cid_bot:
                for m in self.cong.tin_nhan(cid_bot, limit=30, after_id=int(k.get("ma_moc") or 0)):
                    if m.get("sender_type") == "customer" and float(m.get("created_at") or 0) >= float(k.get("ma_xin_luc") or 0) - 5:
                        tra = m
                        break
            if tra is not None:
                ma = str(tra.get("text") or "").strip()[:500]
                self.kho.dat_cot(k["id"], ma=ma, ma_tt="co_ma", ma_luc=now, ma_loi="")
                await self._nhan_nhom(conn, cd, self.kho.khach_theo_id(k["id"]))
                return 1
            if now - float(k.get("ma_xin_luc") or now) > float(cd.get("cho_ma_giay") or 120):
                # Không tự gửi lại: bot mã có thể đã nhận mà trả chậm. Anh Đạt bấm "Xin lại" trên CRM nếu cần.
                self.kho.dat_cot(k["id"], ma_tt="het_gio", ma_loi="Bot mã chưa trả lời sau "
                                 f"{int(cd.get('cho_ma_giay') or 120)} giây")
                return 1
            return 0
        # Chưa có ca nào đang chờ: lấy ca đủ thông tin cũ nhất chưa xin.
        tu_luc = float(cd.get("xin_ma_tu_luc") or 0)
        hang = sorted([k for k in ds if not k.get("ma_tt") and pheu.du_thong_tin(k) and not k.get("ma")
                       and float(k.get("cap_nhat_luc") or 0) >= tu_luc], key=lambda k: k["cap_nhat_luc"])
        if not hang:
            return 0
        k = hang[0]
        # Trùng VIN với ca đã có mã: dùng lại mã đó, không xin lại.
        cu = next((x for x in self.kho.ds_khach(tk) if x["vin"] == k["vin"] and x.get("ma") and x["id"] != k["id"]), None)
        if cu:
            self.kho.dat_cot(k["id"], ma=cu["ma"], ma_tt="co_ma", ma_luc=now, ma_loi="trùng VIN, dùng lại mã cũ")
            await self._nhan_nhom(conn, cd, self.kho.khach_theo_id(k["id"]))
            return 1
        dau_ngay, _ = khoang_ngay(hom_nay(now))
        da_xin = sum(1 for x in self.kho.ds_khach(tk) if float(x.get("ma_xin_luc") or 0) >= dau_ngay)
        if da_xin >= int(cd.get("tran_ma_moi_ngay") or 50):
            return 0
        cid_bot = self.cong.conversation_id_of(conn, bot_chat)
        moc = max([int(m.get("id") or 0) for m in self.cong.tin_nhan(cid_bot, limit=1)] or [0]) if cid_bot else 0
        tin = _dien_mau(str(cd.get("mau_xin_ma") or "{vin}"), k)
        # Ghi "đang xin" TRƯỚC khi gửi: lỗi giữa chừng cũng không gửi lần hai.
        self.kho.dat_cot(k["id"], ma_tt="dang_xin", ma_xin_luc=now, ma_moc=moc, ma_loi="")
        ok, loi = await self.cong.gui_zalo(conn, bot_chat, tin, bool(cd.get("bot_ma_nhom")))
        if not ok:
            self.kho.dat_cot(k["id"], ma_tt="loi", ma_loi=("Không nhắn được bot mã: " + loi)[:300])
        return 1

    async def _nhan_nhom(self, conn: str, cd: dict, k: dict) -> None:
        nhom = str(cd.get("nhom_nhan_ma") or "")
        if not nhom or not k or not k.get("ma"):
            return
        ok, loi = await self.cong.gui_zalo(conn, nhom, _dien_mau(str(cd.get("mau_tra_ma") or "{ma}"), k), True)
        self.kho.dat_cot(k["id"], ma_nhom=1 if ok else 0,
                         **({} if ok else {"ma_loi": ("Có mã nhưng chưa nhắn được lên nhóm: " + loi)[:300]}))

    def xin_lai(self, cid: Any) -> dict:
        """Anh Đạt bấm "Xin mã" / "Xin lại mã" (khách cũ chưa có mã, ca lỗi, hết giờ chờ): đưa ca về hàng xin mã."""
        _conv, k = self.lay_chat(cid, cho_an=True)
        if k.get("ma_tt") not in ("", "loi", "het_gio") or k.get("ma"):
            raise LoiKho("Khách này đang xin mã hoặc đã có mã.")
        if not pheu.du_thong_tin(k):
            raise LoiKho("Chưa đủ tên, số điện thoại, VIN, đời xe.")
        self.kho.dat_cot(k["id"], ma_tt="", ma_loi="")
        return {"ok": True}

    def chan_bot_noi_bo(self) -> list:
        """Không cho bot tư vấn trả lời trong chat bot mã và nhóm nhận mã (gọi khi anh lưu trang quản trị)."""
        cd = self.cd()
        conn = str(cd.get("conn_id") or "")
        if not conn:
            return []
        ra = []
        if cd.get("bot_ma_chat"):
            ra += self.cong.chan_bot_o_chat(conn, str(cd["bot_ma_chat"]), bool(cd.get("bot_ma_nhom")))
        if cd.get("nhom_nhan_ma"):
            ra += self.cong.chan_bot_o_chat(conn, str(cd["nhom_nhan_ma"]), True)
        return ra

    def _tu_dien(self, cid: int, k: dict, lien_he: str = "") -> int:
        tin = self.cong.tin_nhan(cid, limit=50, after_id=int(k.get("quet_den") or 0))
        thay: Dict[str, Any] = {}
        sdt_fr = trich.tim_sdt(lien_he) if lien_he else ""
        if sdt_fr and not k.get("sdt"):
            thay["sdt"] = sdt_fr
        if not tin and not thay:
            return 0
        for m in tin:
            if m.get("sender_type") != "customer":
                continue
            for o, v in trich.doc_tin_khach(str(m.get("text") or "")).items():
                thay[o] = v
        # Chỉ điền ô đang trống (VIN, xe, năm); USB chỉ tiến lên, không lùi.
        ghi = {}
        for o, v in thay.items():
            if o == "usb":
                bac = {"chua": 0, "dang_tim": 1, "san_sang": 2}
                if bac.get(v, 0) > bac.get(k.get("usb") or "chua", 0):
                    ghi[o] = v
            elif not k.get(o):
                ghi[o] = v
        moi_nhat = max([int(m.get("id") or 0) for m in tin] or [0])
        if moi_nhat > int(k.get("quet_den") or 0):
            self.kho.dat_cot(k["id"], quet_den=moi_nhat)
        if ghi:
            k2 = self.kho.sua_khach(k["id"], ghi, tay=False)
            if k2.get("vin"):
                self.kho.ghep_tu_dong(k2["vin"], k2["id"])
            return 1
        return 0

    # ---------- dòng gợi ý cho AI (hook chatbot_turn_context) ----------
    def goi_y(self, channel: str, account_id: str, chat_id: str, chat_type: str, trial: bool) -> Optional[str]:
        if trial or channel != "zalo_personal" or chat_type != "private":
            return None
        cd = self.cd()
        conn = str(cd.get("conn_id") or "")
        if not conn or str(account_id or "") != conn:
            return None
        chat = str(chat_id or "")
        if chat in {str(cd.get("luyen_chat") or "")} | {str(x) for x in cd.get("bo_qua_chat") or []}:
            return None
        cid = self.cong.conversation_id_of(conn, chat)
        if not cid:
            return None
        conv = self.cong.chi_tiet(cid)
        if not self._hop_le(conv, cd):
            return None
        if not cd.get("ai_tu_tra_loi", True) and conv.get("mode") == "ai":
            self.cong.dat_che_do(cid, "draft")
        k = self.kho.khach_theo_chat(tk_key(conn), chat)
        if k and k["an"]:
            return None
        tin = self.cong.tin_nhan(cid, limit=6)
        cuoi = next((m for m in reversed(tin) if m.get("sender_type") == "customer"), None)
        return pheu.dong_goi_y(k, trich.lan_tan(str((cuoi or {}).get("text") or "")), bool(cd.get("link_nhom")))


# ---------- tiện ích ----------
def _sach(s: str) -> str:
    return _DUONG_MAY.sub("[tệp]", s)


def _tin_ra(m: dict) -> dict:
    md = m.get("metadata") if isinstance(m.get("metadata"), dict) else {}
    d = {"id": int(m.get("id") or 0), "ai": str(m.get("sender_type") or ""), "ten": str(m.get("sender_name") or "")[:80],
         "chu": _sach(str(m.get("text") or ""))[:4000], "loai": str(m.get("message_type") or "text"),
         "luc": float(m.get("created_at") or 0)}
    url = str(md.get("image_url") or "")
    if url.startswith("https://"):
        d["anh"] = url[:1000]
    return d


def _khach_ra(k: dict) -> dict:
    d = {o: k.get(o) for o in ("dong_xe", "nam_xe", "vin", "usb", "ket_qua", "so_tien", "da_thu", "ngay_thu",
                               "ngay_cai", "ghi_chu", "tu_dong", "lan_nhac_cuoi", "so_lan_nhac", "sdt", "ten",
                               "ma", "ma_tt", "ma_loi", "ma_nhom", "ma_luc")}
    d["du_thong_tin"] = pheu.du_thong_tin(k)
    return d


def _dien_mau(mau: str, k: dict) -> str:
    """Điền mẫu tin: {ten} {sdt} {vin} {dong_xe} {nam_xe} {xe} {ma}. Chỉ thay đúng các chỗ này, chữ khác giữ nguyên."""
    gia_tri = {"ten": k.get("ten") or "", "sdt": k.get("sdt") or "", "vin": k.get("vin") or "",
               "dong_xe": k.get("dong_xe") or "", "nam_xe": str(k.get("nam_xe") or ""),
               "xe": " ".join(x for x in (k.get("dong_xe") or "", str(k.get("nam_xe") or "")) if x), "ma": k.get("ma") or ""}
    return re.sub(r"\{(ten|sdt|vin|dong_xe|nam_xe|xe|ma)\}", lambda m: str(gia_tri[m.group(1)]), str(mau))[:1500]


def _req(req_id: Any) -> str:
    s = str(req_id or "")
    if not re.match(r"^[A-Za-z0-9_-]{8,64}$", s):
        raise LoiKho("Thiếu mã yêu cầu, tải lại trang rồi thử lại.")
    return s


def _loi_soan(r: dict) -> str:
    code = str(r.get("code") or "")
    return {
        "no_bot": "Nick này chưa có bot gắn (trang quản trị).",
        "no_message": "Chưa có tin nào của khách để trả lời.",
        "busy": "AI đang soạn cho khách này, đợi vài giây.",
        "engine": "AI chưa soạn được, thử lại sau.",
    }.get(code, "AI chưa soạn được: " + str(r.get("error") or code or "lỗi không rõ"))
