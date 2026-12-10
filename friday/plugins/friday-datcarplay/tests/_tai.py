"""Nạp plugin như Friday nạp, và các đồ giả cho kiểm thử. Không đụng FRIDAY thật: kho nằm trong thư mục tạm,
lõi được thay bằng `CongGia`."""
from __future__ import annotations

import importlib
import importlib.util
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

GOC = Path(__file__).resolve().parent.parent
TEN = "fdcp_kiem_thu"
TZ = ZoneInfo("Asia/Ho_Chi_Minh")
CONN = "51ff31204f33"
TK = f"zalo_personal:{CONN}"
LUYEN = "9000000001"


def goi():
    if TEN in sys.modules:
        return sys.modules[TEN]
    spec = importlib.util.spec_from_file_location(TEN, str(GOC / "plugin.py"), submodule_search_locations=[str(GOC)])
    m = importlib.util.module_from_spec(spec)
    sys.modules[TEN] = m
    spec.loader.exec_module(m)
    return m


def mod(ten):
    goi()
    return importlib.import_module(f"{TEN}.{ten}")


def ts(y=2026, m=11, d=26, h=9, mi=0, s=0) -> float:
    return datetime(y, m, d, h, mi, s, tzinfo=TZ).timestamp()


class Dong:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class CongGia:
    """Giả lõi FRIDAY: hội thoại, tin, gửi, soạn nháp, lịch sử Zalo. Ghi lại mọi lời gọi để kiểm."""

    def __init__(self):
        self.conv = {}          # id -> dict hội thoại (giống conversations.chi_tiet)
        self.tin = {}           # id -> [tin]
        self.goi = []
        self.lich_su_zalo = []
        self.lich_su_du = True
        self.loi_gui = ""
        self.nhap_tra_ve = {"ok": True, "text": "Dạ anh cho em xin mã VIN ạ.", "draft": True}
        self._id_tin = 1000

    def them_chat(self, cid, chat, ten="Anh Hùng", tk=TK, chat_type="private", mode="draft", bot_id="bot_x",
                  last_sender_type="customer", last_at=0.0, last_message=""):
        self.conv[cid] = {"id": cid, "channel_account_id": tk, "external_chat_id": chat, "chat_type": chat_type,
                          "title": ten, "mode": mode, "bot_id": bot_id, "last_sender_type": last_sender_type,
                          "last_message_at": last_at, "last_message": last_message, "unread_count": 0,
                          "metadata": {}, "channel": "zalo_personal"}
        self.tin.setdefault(cid, [])
        return self.conv[cid]

    def them_tin(self, cid, text, ai="customer", luc=0.0, ext="", loai="text", md=None):
        self._id_tin += 1
        m = {"id": self._id_tin, "sender_type": ai, "sender_name": "", "text": text, "message_type": loai,
             "created_at": luc, "external_message_id": ext, "metadata": md or {}}
        self.tin[cid].append(m)
        return m

    # ---- đọc ----
    def tai_khoan_zalo(self):
        return [{"id": CONN, "label": "Đạt Carplay", "theo_doi": True}]

    def ds_chat(self, conn_id, limit=200):
        return [dict(c) for c in self.conv.values() if c["channel_account_id"] == f"zalo_personal:{conn_id}"
                and c["chat_type"] == "private"][:limit]

    def chi_tiet(self, cid):
        c = self.conv.get(int(cid))
        return dict(c) if c else None

    def tin_nhan(self, cid, limit=60, before_id=0, after_id=0):
        ds = sorted(self.tin.get(int(cid), []), key=lambda m: m["id"])
        if after_id:
            return [m for m in ds if m["id"] > after_id][:limit]
        if before_id:
            ds = [m for m in ds if m["id"] < before_id]
        return ds[-limit:]

    def conversation_id_of(self, conn_id, chat):
        for c in self.conv.values():
            if c["channel_account_id"] == f"zalo_personal:{conn_id}" and c["external_chat_id"] == chat:
                return c["id"]
        return 0

    def last_customer_message_id(self, cid):
        ds = [m["id"] for m in self.tin.get(int(cid), []) if m["sender_type"] == "customer"]
        return max(ds) if ds else 0

    def dat_che_do(self, cid, mode):
        self.goi.append(("dat_che_do", cid, mode))
        self.conv[cid]["mode"] = mode

    def gan_bot_thieu(self):
        self.goi.append(("gan_bot_thieu",))

    def bot_cua_tk(self, conn_id):
        return [{"id": "bot_x", "name": "Đạt Carplay", "enabled": False, "muc_quyen": "suggest", "brain": "DatCarPlay"}]

    # ---- gửi, soạn ----
    async def ai_soan(self, cid, chi_dan=""):
        self.goi.append(("ai_soan", cid, chi_dan))
        return dict(self.nhap_tra_ve)

    async def gui_nhap(self, cid, text):
        self.goi.append(("gui_nhap", cid, text))
        return {"ok": not self.loi_gui, "error": self.loi_gui}

    async def gui_tay(self, cid, text):
        self.goi.append(("gui_tay", cid, text))
        return {"ok": not self.loi_gui, "error": self.loi_gui}

    async def bo_nhap(self, cid):
        self.goi.append(("bo_nhap", cid))
        return {"ok": True}

    async def gui_tep(self, conn_id, chat, tep, la_anh):
        self.goi.append(("gui_tep", chat, Path(tep).name, la_anh))
        return (not self.loi_gui), self.loi_gui

    async def lich_su(self, conn_id, chat, tu_ms, den_ms):
        self.goi.append(("lich_su", chat, tu_ms, den_ms))
        return [m for m in self.lich_su_zalo if tu_ms <= m["created_at"] * 1000 <= den_ms], self.lich_su_du

    async def gui_zalo(self, conn_id, chat, text, la_nhom):
        self.goi.append(("gui_zalo", chat, text, la_nhom))
        return (not self.loi_gui), self.loi_gui

    def chan_bot_o_chat(self, conn_id, chat, la_nhom):
        self.goi.append(("chan_bot", chat, la_nhom))
        return ["bot_x"]

    def ds_chat_tat_ca(self, conn_id, limit=300):
        return [dict(c) for c in self.conv.values() if c["channel_account_id"] == f"zalo_personal:{conn_id}"][:limit]

    def ghi_bao_mat(self, su_kien, **kw):
        self.goi.append(("bao_mat", su_kien, kw.get("user", "")))

    def ip_cua(self, request):
        return request.headers.get("x-test-ip", "1.2.3.4")

    def vong_chinh(self):
        return None


class MoiTruong:
    """Kho tạm + CongGia + NghiepVu, cấu hình sẵn nick và chat anh Luyện."""

    def __init__(self, now=None):
        self.td = tempfile.mkdtemp(prefix="fdcp-")
        self.goc = Path(self.td)
        self.dong = Dong(now or ts())
        kho_mod, nv_mod, xt_mod = mod("kho"), mod("nghiep_vu"), mod("xac_thuc")
        self.kho = kho_mod.Kho(self.goc / "crm.sqlite3", now=self.dong)
        self.cong = CongGia()
        self.nv = nv_mod.NghiepVu(self.kho, self.cong, self.goc / "media", now=self.dong)
        self.xt = xt_mod.XacThuc(self.kho)
        self.kho.luu_cai_dat({"conn_id": CONN, "luyen_chat": LUYEN})

    def don(self):
        self.kho.dong()
        shutil.rmtree(self.td, ignore_errors=True)
