"""Nạp plugin như Friday nạp (gói có `submodule_search_locations`), và các đồ giả cho test.

Test KHÔNG đụng não thật của anh: mọi bài viết vào một thư mục tạm.
"""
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
TEN = "fnd_kiem_thu"
TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def goi():
    if TEN in sys.modules:
        return sys.modules[TEN]
    spec = importlib.util.spec_from_file_location(TEN, str(GOC / "plugin.py"),
                                                  submodule_search_locations=[str(GOC)])
    m = importlib.util.module_from_spec(spec)
    sys.modules[TEN] = m
    spec.loader.exec_module(m)
    return m


def mod(ten):
    goi()
    return importlib.import_module(f"{TEN}.{ten}")


DNA_MAU = """---
type: wiki
---
# DNA và sản phẩm

## Cấu hình máy đọc

```yaml
phien_ban: 1
cam_nang: [làm giàu nhanh, cam kết thu nhập, học xong kiếm]
cam_nhe: [bùng nổ doanh thu]
ten_cam: [Nguyễn Văn Khách]
noi_bo: [Phúc Trường Minh]
con_so_duoc_phep: [1.369.000đ]
so_tu: [20, 600]
hashtag_toi_da: 3
trang:
  VH: {ten: Bài học Vĩ nhân, ten_facebook: Vĩ nhân, gio_dang: "07:15", khong_nhac: [Golden Goose, IFACTOR]}
  TM: {ten: VIET ANH - Trusted Mentor, ten_facebook: Trusted Mentor, gio_dang: "20:15", khong_nhac: [Golden Goose, IFACTOR]}
  GG: {ten: Golden Goose, ten_facebook: Golden Goose, gio_dang: "11:45", khong_nhac: [Trusted Mentor, IFACTOR]}
san_pham:
  - {ma: ban-do-khoi-nghiep, ten: Bản đồ khởi nghiệp, trang: [TM], link: "https://bando.vietanhmentor.com", cau_binh_luan: "Đăng ký tại đây:", binh_luan_link: true}
  - {ma: opc-chuyen-sau, ten: OPC, trang: [TM], link: "", binh_luan_link: false}
```
"""

BAI_DAT = ("Cuối tháng, báo cáo ghi doanh thu tăng. Nhưng đến ngày trả lương, tài khoản lại không đủ.\n\n"
           "Tôi gợi ý bạn kiểm 3 con số mỗi tuần. Thứ nhất, doanh thu ghi nhận. Thứ hai, tiền thực thu. "
           "Thứ ba, khoản chênh và tuổi của nó. Giống như hứng nước bằng hai cái bình.\n\n"
           "Hôm nay bạn thử mở sao kê và đối chiếu ba con số này nhé.")


def bay_gio(y=2026, m=11, d=26, h=9, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=TZ)


class Dong:
    """Đồng hồ chỉnh được."""
    def __init__(self, t):
        self.t = t

    def __call__(self):
        return self.t


class FacebookGia:
    def __init__(self):
        self.goi = []
        self.loi_hen = ""
        self.da_len = True
        self.loi_binh_luan = ""

    async def hen_gio(self, tcfg, noi_dung, anh, gio):
        self.goi.append(("hen_gio", tcfg.get("ten"), noi_dung[:20], str(anh) if anh else "", gio.isoformat()))
        if self.loi_hen:
            return {"loi": self.loi_hen}
        if anh:
            return {"loi": "", "trang_id": "111", "trang_ten": tcfg.get("ten"), "photo_id": "p1", "post_id": ""}
        return {"loi": "", "trang_id": "111", "trang_ten": tcfg.get("ten"), "post_id": "111_222", "photo_id": ""}

    async def xoa(self, trang_id, obj_id):
        self.goi.append(("xoa", trang_id, obj_id))
        return {"loi": ""}

    async def tinh_trang(self, trang_id, post_id, photo_id):
        self.goi.append(("tinh_trang", post_id, photo_id))
        return {"loi": "", "da_len": self.da_len, "post_id": post_id or "111_999", "link": "https://facebook.com/x",
                "luc": ""}

    async def binh_luan(self, trang_id, obj_id, chu):
        self.goi.append(("binh_luan", obj_id, chu))
        return {"loi": self.loi_binh_luan} if self.loi_binh_luan else {"loi": "", "id": "c1"}

    async def so_lieu(self, trang_id, post_id):
        self.goi.append(("so_lieu", post_id))
        return {"loi": "", "cam_xuc": 12, "binh_luan": 3, "chia_se": 1, "ghi_chu": "thiếu quyền"}

    async def ds_trang(self):
        return {"loi": "", "trang": [{"id": "111", "ten": "VIET ANH - Trusted Mentor"}]}


class NaoTam:
    """Não tạm có trang DNA mẫu và một bài mẫu kèm ảnh."""
    def __init__(self):
        self.td = tempfile.mkdtemp(prefix="fnd-nao-")
        self.goc = Path(self.td)
        (self.goc / "wiki").mkdir()
        (self.goc / "wiki" / "DNA và sản phẩm.md").write_text(DNA_MAU, encoding="utf-8")
        lo = self.goc / "noi-dung" / "2026-11-27"
        lo.mkdir(parents=True)
        (lo / "TM-20261127.md").write_text(
            "---\ntype: post\nma_bai: TM-20261127\nngay_dang_du_kien: 2026-11-27\n---\n\n# Bán được chưa chắc đã thu được\n\n"
            "## Bài đăng\n\n" + BAI_DAT + "\n\n## Nguồn\n\nKhông đăng phần này.\n", encoding="utf-8")
        (lo / "TM-20261127.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 2000)
        self.du_lieu = self.goc / ".du-lieu-plugin"

    def don(self):
        shutil.rmtree(self.td, ignore_errors=True)


def tham(**kw):
    """Kết quả chấm mẫu theo khuôn skill."""
    d = {"pass": True, "diem": 90, "rubric": "v1", "ly_do": "ổn",
         "chi_tiet": [{"muc": f"Mục {i}", "diem": 9, "toi_da": 10, "ly_do": "có"} for i in range(1, 11)]}
    d.update(kw)
    return d
