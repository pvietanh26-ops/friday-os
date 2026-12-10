"""FRIDAY OS - plugin "CRM DatCarPlay" (friday-datcarplay), bản 2.

CRM cho anh Đạt (DatCarPlay: kích hoạt CarPlay không dây bằng phần mềm cho Mazda đời cũ). Bản 2 (10/12/2026) KHÔNG nối
nick Zalo cá nhân "Đạt Carplay" nữa:
- ZaloBot (bot chính thức của Zalo, token dán ở trang quản trị): sales nhắn tên khách, số điện thoại, VIN, đời xe; bot
  tính mã bằng chương trình của anh Việt Anh (`tinh_ma.py` trong thư mục dữ liệu plugin), trả mã riêng cho sales;
- trang `/ext/friday-datcarplay/#<khoá>` KHÔNG đăng nhập: ai có link đều vào được (link sửa cho anh Đạt, link chỉ xem cho
  đội): danh sách khách, mã, đã cài, đã thu tiền, doanh thu, duyệt sales;
- trang `/ext/friday-datcarplay/quan-tri` cho anh Việt Anh (đòi đăng nhập FRIDAY): token ZaloBot, link CRM, thử tính mã.

Không đăng ký tool hay hook nào cho các bộ não AI, không gọi vào lõi FRIDAY: bot tư vấn khách trên nick Đạt Carplay chạy
như cũ, độc lập với CRM.
Mã gốc nằm ở `friday/plugins/friday-datcarplay/`; `friday/plugins/cai-dat.sh` chép sang `server/plugins/`.
"""
from __future__ import annotations

import sys as _sys
import threading

# Nạp lại plugin (tắt bật, cập nhật mã): lõi FRIDAY chạy lại file này nhưng các module con (web, nghiep_vu...)
# còn bản cũ trong sys.modules, nên `from . import ...` sẽ lấy mã CŨ. Xoá chúng trước để luôn nạp mã mới trên đĩa.
for _m in [_m for _m in list(_sys.modules) if _m.startswith(__name__ + ".")]:
    _sys.modules.pop(_m, None)

from . import nen, web
from .kho import Kho
from .may_ma import MayTinhMa
from .nghiep_vu import NghiepVu

_KHOA = threading.Lock()


def register(ctx):
    cache = {}

    def lay_nv() -> NghiepVu:
        with _KHOA:
            if "nv" not in cache:
                kho = Kho(ctx.data_dir / "crm.sqlite3")
                cache["nv"] = NghiepVu(kho, MayTinhMa(ctx.data_dir))
                ctx.on_unload(kho.dong)
            return cache["nv"]

    web.dang_ky(ctx, lay_nv)
    nen.bat(ctx, lay_nv)
