"""Luồng nền của CRM, hai luồng độc lập:
- ĐỌC NHÓM (bản 2.1): mỗi vài giây đọc tin mới của nhóm Zalo nhận mã trong Hộp thư FRIDAY, ghi khách, ghép mã bot trả.
- NGHE ZALOBOT (bản 2, chỉ khi có token): long-poll getUpdates, trả lời sales, tính mã còn chờ, gửi mã cho sales.

Friday nạp plugin nhiều lần (mỗi não một bản, thêm một bản cho trang web). Mỗi việc chỉ MỘT luồng:
- khoá file `nhom.lock` / `nen.lock` trong thư mục dữ liệu plugin;
- luồng của bản nạp cũ tự thôi khi `sys.modules` đã trỏ sang bản mới, hoặc khi plugin bị tắt.
Luồng này không đụng vòng sự kiện của FRIDAY: gọi API Zalo bằng httpx đồng bộ, ngay trong luồng riêng.
"""
from __future__ import annotations

import sys
import threading
import time
import traceback
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

import yaml

from .bot_zalo import MA_CAN_NGUOI, ApiZaloBot, boc_su_kien, la_het_gio_cho, thong_tin_tin

CHO_DAU_GIAY = 15
CHO_TIN_GIAY = 25
NGHI_KHONG_TOKEN = 10
NGHI_NHOM = 4
NGHI_KHONG_NHOM = 10
LO_TIN_NHOM = 200


def _plugin_con_bat(plugin_dir: Path) -> bool:
    try:
        m = yaml.safe_load((plugin_dir / "plugin.yaml").read_text(encoding="utf-8")) or {}
        return bool(m.get("enabled"))
    except Exception:  # noqa: BLE001
        return False


def _ghi_loi(chu: str) -> None:
    print(f"[friday-datcarplay] {chu}", file=sys.stderr)


class NgheBot:
    """Một vòng nghe ZaloBot. Tách khỏi luồng để kiểm thử chạy từng nhịp (`nhip`)."""

    def __init__(self, lay_nv, tao_api=ApiZaloBot, cho_tin_giay: int = CHO_TIN_GIAY):
        self.lay_nv = lay_nv
        self.tao_api = tao_api
        self.cho_tin_giay = cho_tin_giay
        self.api = None
        self.token = ""
        self.gay = 0

    def dong(self) -> None:
        if self.api is not None:
            self.api.dong()
        self.api, self.token = None, ""

    def nhip(self) -> float:
        """Làm một nhịp. Trả số giây nên nghỉ trước nhịp sau (0 = nghe tiếp ngay)."""
        nv = self.lay_nv()
        nv.kho.dat_trang_thai(nhip_luc=time.time())
        token = str(nv.cd().get("zalo_bot_token") or "")
        if not token:
            if self.api is not None:
                self.dong()
                nv.kho.dat_trang_thai(ten_bot="", loi="")
            return NGHI_KHONG_TOKEN
        if token != self.token:
            self.dong()
            self.api, self.token = self.tao_api(token), token
            self.api.xoa_webhook()          # webhook đang đặt thì long-poll không nhận được gì
            me = self.api.danh_tinh()
            if me.get("ok"):
                r = me.get("result") or {}
                nv.kho.dat_trang_thai(ten_bot=str(r.get("account_name") or r.get("display_name") or ""), loi="")
            else:
                nv.kho.dat_trang_thai(loi="Không hỏi được danh tính bot: " + str(me.get("description") or "")[:160])
                if me.get("error_code") in MA_CAN_NGUOI:
                    self.token = ""         # token sai: thử lại sau, không nện API
                    return 60
        t0 = time.monotonic()
        d = self.api.lay_tin(self.cho_tin_giay)
        nghi = 0.0
        if d.get("ok"):
            self.gay = 0
            ds = boc_su_kien(d)
            for su_kien, msg in ds:
                tin = thong_tin_tin(su_kien, msg)
                try:
                    cau = nv.xu_ly_tin(tin)
                except Exception:      # noqa: BLE001
                    _ghi_loi("xử lý tin lỗi:\n" + traceback.format_exc()[-1200:])
                    cau = "Bot đang gặp lỗi, thử lại sau ít phút hoặc báo anh Đạt."
                if cau:
                    ok, loi = self.api.gui(tin["chat_id"], cau)
                    if not ok:
                        _ghi_loi(f"gửi trả lời lỗi: {loi}")
            nv.kho.dat_trang_thai(loi="", **({"nhan_luc": time.time()} if ds else {}))
        elif la_het_gio_cho(d):
            self.gay = 0
            nv.kho.dat_trang_thai(loi="")
            if time.monotonic() - t0 < 5:
                nghi = 2.0                  # Zalo trả ngay không chờ: tự ghìm, kẻo nện API rồi ăn 429
        else:
            self.gay += 1
            nv.kho.dat_trang_thai(loi=str(d.get("description") or "getUpdates lỗi")[:200])
            if d.get("error_code") in MA_CAN_NGUOI:
                self.token = ""
                nghi = 60.0
            else:
                nghi = min(60.0, 5.0 * self.gay)
        try:
            kq = nv.vong_nen(self.api.gui)
            if any(kq.values()):
                _ghi_loi(f"vòng nền: {kq}")
        except Exception:      # noqa: BLE001
            _ghi_loi("vòng nền lỗi:\n" + traceback.format_exc()[-1200:])
        return nghi


class DocNhom:
    """Một vòng đọc nhóm nhận mã. CHỈ ĐỌC Hộp thư FRIDAY qua `cong` (cong_nhom.CongNhom), không gửi gì."""

    def __init__(self, lay_nv, cong):
        self.lay_nv = lay_nv
        self.cong = cong

    def dong(self) -> None:
        pass

    def nhip(self) -> float:
        nv = self.lay_nv()
        nv.kho.dat_trang_thai(nhom_nhip=time.time())
        conv = int(nv.cd().get("nhom_conv") or 0)
        if not conv:
            return NGHI_KHONG_NHOM
        khoa = f"nhom_sau_{conv}"
        sau = int(nv.kho.trang_thai().get(khoa) or 0)
        try:
            ds = self.cong.tin_moi(conv, sau, LO_TIN_NHOM)
        except Exception as e:      # noqa: BLE001
            nv.kho.dat_trang_thai(nhom_loi=f"Không đọc được Hộp thư FRIDAY ({type(e).__name__}).")
            _ghi_loi("đọc nhóm lỗi:\n" + traceback.format_exc()[-1200:])
            return 30
        for m in ds:
            try:
                nv.xu_ly_tin_nhom(m)
            except Exception:      # noqa: BLE001
                _ghi_loi("xử lý tin nhóm lỗi:\n" + traceback.format_exc()[-1200:])
            sau = max(sau, int(m.get("id") or 0))
        nv.kho.dat_trang_thai(**{khoa: sau, "nhom_loi": ""}, **({"nhom_doc_luc": time.time()} if ds else {}))
        return 0.5 if len(ds) >= LO_TIN_NHOM else NGHI_NHOM


def bat(ctx, lay_nv, cong=None) -> None:
    goi = sys.modules.get(__package__)
    dung = threading.Event()
    ctx.on_unload(dung.set)

    def con_chay() -> bool:
        return (not dung.is_set() and goi is not None and sys.modules.get(__package__) is goi
                and _plugin_con_bat(ctx.dir))

    def luong(ten: str, tep_khoa: str, viec) -> None:
        def chay():
            if dung.wait(CHO_DAU_GIAY):
                return
            f = None
            try:
                while con_chay():
                    if f is None:
                        f = _giu_khoa(Path(ctx.data_dir) / tep_khoa)
                        if f is None:           # bản nạp khác đang làm việc này
                            dung.wait(30)
                            continue
                    try:
                        nghi = viec.nhip()
                    except Exception:      # noqa: BLE001
                        _ghi_loi(f"{ten} lỗi:\n" + traceback.format_exc()[-1500:])
                        nghi = 15
                    if nghi:
                        dung.wait(nghi)
            finally:
                viec.dong()
                if f is not None:
                    try:
                        if fcntl:
                            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                        f.close()
                    except OSError:
                        pass

        threading.Thread(target=chay, name=f"friday-datcarplay-{ten}", daemon=True).start()

    luong("zalobot", "nen.lock", NgheBot(lay_nv))
    if cong is not None:
        luong("nhom", "nhom.lock", DocNhom(lay_nv, cong))


def _giu_khoa(p: Path):
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        f = open(p, "a+")
    except OSError:
        return None
    if fcntl is None:
        return f
    try:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None
