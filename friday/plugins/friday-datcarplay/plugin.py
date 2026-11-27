"""FRIDAY OS - plugin "CRM DatCarPlay" (friday-datcarplay).

CRM cho anh Đạt (DatCarPlay: kích hoạt CarPlay không dây bằng phần mềm cho Mazda đời cũ), chạy trên tin Zalo cá nhân
của anh Đạt mà FRIDAY đã lưu trong Hộp thư:
- trang `/ext/friday-datcarplay/` cho anh Đạt, ĐĂNG NHẬP RIÊNG (không dùng tài khoản FRIDAY): danh sách khách kèm tiến độ
  (dòng xe, năm, VIN, mã, USB), chat, AI soạn nháp và anh Đạt bấm gửi, gửi video/ảnh feedback, doanh thu và đối soát mã;
- trang `/ext/friday-datcarplay/quan-tri` cho anh Việt Anh (đòi đăng nhập FRIDAY): chọn nick, chat anh Luyện, tài khoản anh
  Đạt, media;
- hook `chatbot_turn_context`: mỗi lượt AI soạn, thêm một dòng về tiến độ khách và bước kế tiếp;
- luồng nền: giữ chat ở chế độ "A.I. soạn" (không bao giờ tự gửi), tự điền xe/VIN từ tin khách, tự soạn nháp,
  đối soát mã cuối ngày.

Không đăng ký tool nào cho các bộ não AI: CRM chỉ thao tác qua trang của nó.
Mã gốc nằm ở `friday/plugins/friday-datcarplay/`; `friday/plugins/cai-dat.sh` chép sang `server/plugins/`.
"""
from __future__ import annotations

import threading

import sys as _sys

# Nạp lại plugin (tắt bật, cập nhật mã): lõi FRIDAY chạy lại file này nhưng các module con (web, nghiep_vu...)
# còn bản cũ trong sys.modules, nên `from . import ...` sẽ lấy mã CŨ. Xoá chúng trước để luôn nạp mã mới trên đĩa.
for _m in [_m for _m in list(_sys.modules) if _m.startswith(__name__ + ".")]:
    _sys.modules.pop(_m, None)

from . import nen, web
from .cong import CongThat
from .kho import Kho
from .nghiep_vu import NghiepVu
from .xac_thuc import XacThuc

_KHOA = threading.Lock()


def register(ctx):
    cache = {}

    def lay_nv() -> NghiepVu:
        with _KHOA:
            if "nv" not in cache:
                kho = Kho(ctx.data_dir / "crm.sqlite3")
                cache["nv"] = NghiepVu(kho, CongThat(), ctx.data_dir / "media")
                cache["xt"] = XacThuc(kho)
                ctx.on_unload(kho.dong)
            return cache["nv"]

    def lay_xt() -> XacThuc:
        lay_nv()
        return cache["xt"]

    async def moc(channel="", account_id="", chat_id="", chat_type="", trial=False, **_kw):
        """chatbot_turn_context: một dòng tiến độ khách cho AI. Lỗi thì im (lõi bỏ qua, lượt soạn vẫn chạy)."""
        try:
            return lay_nv().goi_y(str(channel), str(account_id), str(chat_id), str(chat_type), bool(trial))
        except Exception:      # noqa: BLE001
            return None

    ctx.register_hook("chatbot_turn_context", moc)
    web.dang_ky(ctx, lay_nv, lay_xt)
    nen.bat(ctx, lay_nv)
