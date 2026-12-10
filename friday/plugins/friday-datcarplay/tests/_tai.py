"""Nạp plugin như Friday nạp, và môi trường giả cho kiểm thử. Không đụng FRIDAY hay Zalo thật: kho nằm trong thư mục
tạm, chương trình tính mã là một file giả viết vào thư mục đó."""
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

VIN1 = "JM7BN327101234567"
VIN2 = "JM7KF4WLA00123456"
VIN_LOI = "JM7BAD32710123456"

# Chương trình tính mã GIẢ (không phải cách tính thật của anh): đủ để kiểm đường đi.
CHUONG_TRINH_GIA = '''
def tinh_ma(vin, dong_xe="", nam_xe=None):
    print("dòng in lung tung của chương trình")
    if vin.startswith("JM7BAD"):
        raise ValueError("VIN không có trong bảng")
    return "MA-" + vin[-6:] + ("-" + str(nam_xe) if nam_xe else "")
'''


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


def ts(y=2026, m=12, d=10, h=9, mi=0, s=0) -> float:
    return datetime(y, m, d, h, mi, s, tzinfo=TZ).timestamp()


class Dong:
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class GuiGia:
    """Thay ZaloBot khi gửi: ghi lại mọi tin, giả lỗi được."""

    def __init__(self):
        self.da_gui = []
        self.loi = ""

    def __call__(self, chat, text):
        if self.loi:
            return False, self.loi
        self.da_gui.append((chat, text))
        return True, ""


class MoiTruong:
    """Kho tạm + máy tính mã (có hoặc chưa có chương trình) + NghiepVu."""

    def __init__(self, now=None, co_chuong_trinh=True):
        self.td = tempfile.mkdtemp(prefix="fdcp-")
        self.goc = Path(self.td)
        self.dong = Dong(now or ts())
        self.kho = mod("kho").Kho(self.goc / "crm.sqlite3", now=self.dong)
        self.may = mod("may_ma").MayTinhMa(self.goc)
        self.nv = mod("nghiep_vu").NghiepVu(self.kho, self.may, now=self.dong)
        self.gui = GuiGia()
        self._mid = 0
        if co_chuong_trinh:
            self.cai_chuong_trinh()

    def cai_chuong_trinh(self, ma_nguon: str = CHUONG_TRINH_GIA):
        (self.goc / "tinh_ma.py").write_text(ma_nguon, encoding="utf-8")

    def tin(self, text, uid="u1", ten="Sales Một", nhom=False, la_chu=True, mid=None):
        self._mid += 1
        return self.nv.xu_ly_tin({"message_id": mid or f"m{self._mid}", "user_id": uid, "chat_id": "c-" + uid,
                                  "nhom": nhom, "ten_zalo": ten, "la_chu": la_chu, "text": text})

    def duyet(self, uid="u1", ten="Sales Một"):
        self.kho.dam_bao_sales(uid, ten, "c-" + uid)
        self.kho.sua_sales(uid, trang_thai="duyet", ten=ten)

    def don(self):
        self.kho.dong()
        shutil.rmtree(self.td, ignore_errors=True)
