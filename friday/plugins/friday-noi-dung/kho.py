"""Hộp duyệt: mỗi bài một file Markdown trong não, `noi-dung/hop-duyet/<mã>.md`.

Frontmatter giữ trạng thái, điểm, lỗi, giờ đăng, mã bài Facebook, số liệu, lịch sử; thân file là
ĐÚNG phiên bản sẽ đăng. Đọc được bằng Obsidian, chuyển máy thì đi theo não.

Mọi lần ghi đi qua `cap_nhat` (khoá file + ghi ra file tạm rồi thay), vì trang web, luồng nền và
tool của các bộ não có thể chạm cùng một bài.
"""
from __future__ import annotations

import contextlib
import os
import re
import tempfile
import threading
from pathlib import Path

import yaml

try:
    import fcntl
except ImportError:          # Windows: chỉ còn khoá trong tiến trình
    fcntl = None

from . import lich

THU_MUC = "noi-dung/hop-duyet"
MA_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")

TRANG_THAI = {
    "cho_duyet": "Chờ duyệt",
    "can_sua": "Cần sửa",
    "da_duyet": "Đã duyệt",
    "da_hen_gio": "Đã hẹn giờ",
    "da_dang": "Đã đăng",
    "da_loai": "Đã loại",
    "het_han": "Hết hạn",
    "loi_dang": "Lỗi đăng",
}
# Bài còn sửa được (chưa giao cho Facebook).
CON_SUA_DUOC = {"cho_duyet", "can_sua", "het_han", "loi_dang", "da_duyet"}
# Loại việc KHÔNG BAO GIỜ được tự duyệt, dù công tắc bật (anh chốt 26/11/2026).
LOAI_KHONG_TU_DUYET = frozenset({"tin-khach", "quang-cao", "don-hang"})
LOAI_HOP_LE = frozenset({"bai-fanpage"}) | LOAI_KHONG_TU_DUYET
NHOM_LY_DO = ("sai giọng", "thiếu giá trị", "sai sự thật hay thiếu nguồn", "sai nhận diện",
              "hứa hẹn quá đà", "ảnh chưa đạt", "trùng chủ đề", "khác")
LICH_SU_TOI_DA = 60

_tlock = threading.RLock()


class LoiKho(Exception):
    pass


def ma_hop_le(ma) -> bool:
    return bool(MA_RE.match(str(ma or "")))


def tach(text: str) -> tuple:
    """(frontmatter dict, thân)."""
    if text.startswith("---"):
        j = text.find("\n---", 3)
        if j > 0:
            try:
                fm = yaml.safe_load(text[3:j]) or {}
            except yaml.YAMLError:
                fm = {}
            than = text[j + 4:]
            if than.startswith("\n"):
                than = than[1:]
            return (fm if isinstance(fm, dict) else {}), than
    return {}, text


def ghep(fm: dict, than: str) -> str:
    y = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000, default_flow_style=False)
    return f"---\n{y}---\n{(than or '').strip()}\n"


class Kho:
    def __init__(self, vault):
        if not vault:
            raise LoiKho("chưa xác định được não")
        self.vault = Path(vault)
        self.dir = self.vault / THU_MUC

    # ---- đường dẫn ----
    def duong(self, ma: str) -> Path:
        if not ma_hop_le(ma):
            raise LoiKho(f"mã bài không hợp lệ: {ma!r}")
        return self.dir / f"{ma}.md"

    def trong_nao(self, rel: str) -> Path | None:
        """Đường tuyệt đối của một file NẰM TRONG não, hoặc None."""
        rel = str(rel or "").strip()
        if not rel:
            return None
        try:
            goc = self.vault.resolve()
            p = (Path(rel) if Path(rel).is_absolute() else goc / rel).resolve()
        except OSError:
            return None
        if p != goc and goc not in p.parents:
            return None
        return p

    def tuong_doi(self, p: Path) -> str:
        try:
            return str(Path(p).resolve().relative_to(self.vault.resolve()))
        except (OSError, ValueError):
            return str(p)

    # ---- khoá ----
    @contextlib.contextmanager
    def khoa(self):
        with _tlock:
            self.dir.mkdir(parents=True, exist_ok=True)
            if fcntl is None:
                yield
                return
            with open(self.dir / ".khoa", "a+") as f:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(f.fileno(), fcntl.LOCK_UN)

    # ---- đọc ghi ----
    def doc(self, ma: str) -> dict | None:
        p = self.duong(ma)
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            return None
        fm, than = tach(text)
        fm["noi_dung"] = than.strip()
        fm.setdefault("ma", ma)
        return fm

    def _ghi(self, item: dict) -> None:
        ma = item["ma"]
        p = self.duong(ma)
        fm = {k: v for k, v in item.items() if k != "noi_dung"}
        data = ghep(fm, item.get("noi_dung", ""))
        fd, tmp = tempfile.mkstemp(prefix=".tam-", suffix=".md", dir=str(self.dir))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
            os.replace(tmp, p)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise

    def tao_hoac_cap_nhat(self, ma: str, fn):
        """fn(item_cu_or_None) -> item_moi (hoặc raise LoiKho). Chạy trong khoá."""
        with self.khoa():
            cu = self.doc(ma)
            moi = fn(cu)
            if moi is not None:
                moi["ma"] = ma
                moi["cap_nhat"] = lich.iso(lich.bay_gio())
                self._ghi(moi)
            return moi

    def cap_nhat(self, ma: str, fn):
        def _fn(cu):
            if cu is None:
                raise LoiKho(f"không có bài {ma} trong hộp duyệt")
            return fn(cu)
        return self.tao_hoac_cap_nhat(ma, _fn)

    def ds(self, trang_thai=None, trang=None, tu=None) -> list:
        """Danh sách bài (không kèm toàn văn để nhẹ), mới cập nhật trước."""
        out = []
        if not self.dir.is_dir():
            return out
        tt = set(trang_thai) if isinstance(trang_thai, (list, tuple, set)) else ({trang_thai} if trang_thai else None)
        for f in self.dir.glob("*.md"):
            if f.name.startswith("."):
                continue
            ma = f.stem
            if not ma_hop_le(ma):
                continue
            it = self.doc(ma)
            if not it:
                continue
            if tt and it.get("trang_thai") not in tt:
                continue
            if trang and str(it.get("trang") or "").upper() != str(trang).upper():
                continue
            if tu:
                cn = lich.doc_iso(it.get("cap_nhat"))
                if not cn or cn < tu:
                    continue
            out.append(it)
        out.sort(key=lambda x: str(x.get("cap_nhat") or ""), reverse=True)
        return out

    def luu_ban_goc(self, ma: str, than: str) -> None:
        """Giữ bản AI viết trước lần anh sửa đầu tiên (để vòng học so sánh)."""
        d = self.dir / "goc"
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{ma}.md"
        if not p.exists():
            p.write_text(than or "", encoding="utf-8")


def ghi_lich_su(item: dict, viec: str, ai: str, ghi_chu: str = "") -> None:
    ls = list(item.get("lich_su") or [])
    ls.append({"luc": lich.iso(lich.bay_gio()), "viec": viec, "ai": ai, "ghi_chu": str(ghi_chu or "")[:300]})
    item["lich_su"] = ls[-LICH_SU_TOI_DA:]


def xet_tu_duyet(item: dict, cai_dat: dict) -> tuple:
    """(được tự duyệt?, lý do). Điều kiện đủ cả: công tắc bật, đúng loại bài Fanpage, AI chấm đạt,
    lớp mã không có lỗi nào, điểm từ ngưỡng trở lên."""
    if not cai_dat.get("tu_duyet"):
        return False, "tự duyệt đang tắt"
    loai = str(item.get("loai") or "")
    if loai in LOAI_KHONG_TU_DUYET:
        return False, f"loại '{loai}' không bao giờ được tự duyệt"
    if loai != "bai-fanpage":
        return False, "chỉ bài Fanpage mới được tự duyệt"
    cham = item.get("cham") or {}
    if cham.get("pass") is not True:
        return False, "AI chấm chưa đạt"
    loi = item.get("loi_ma") or []
    if loi:
        return False, f"lớp mã còn {len(loi)} lỗi"
    nguong = nguong_hop_le(cai_dat.get("nguong"))
    try:
        diem = float(cham.get("diem"))
    except (TypeError, ValueError):
        return False, "thiếu điểm"
    if diem < nguong:
        return False, f"điểm {diem:g} dưới ngưỡng {nguong}"
    return True, f"điểm {diem:g} từ ngưỡng {nguong} trở lên"


def nguong_hop_le(v) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        n = 85
    return max(70, min(100, n))


CAI_DAT_MAC_DINH = {
    "tu_duyet": False,          # anh chốt 26/11/2026: có công tắc, mặc định TẮT
    "nguong": 85,
    "toi_da_moi_ngay": 1,       # số bài mỗi trang mỗi ngày
    "gio_yen_lang": [22, 7],
    "het_han_gio": 72,
}


def chuan_cai_dat(d: dict | None) -> dict:
    out = dict(CAI_DAT_MAC_DINH)
    d = d or {}
    out["tu_duyet"] = d.get("tu_duyet") is True
    out["nguong"] = nguong_hop_le(d.get("nguong", out["nguong"]))
    try:
        out["toi_da_moi_ngay"] = max(1, min(5, int(d.get("toi_da_moi_ngay", 1))))
    except (TypeError, ValueError):
        pass
    y = d.get("gio_yen_lang")
    if isinstance(y, list) and len(y) == 2 and all(isinstance(x, int) and 0 <= x <= 23 for x in y):
        out["gio_yen_lang"] = y
    try:
        out["het_han_gio"] = max(12, min(24 * 14, int(d.get("het_han_gio", 72))))
    except (TypeError, ValueError):
        pass
    return out
