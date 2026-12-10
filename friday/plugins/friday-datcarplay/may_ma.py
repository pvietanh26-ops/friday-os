"""Chương trình tính mã kích hoạt của anh Việt Anh (anh tự viết, 10/12/2026).

Chương trình KHÔNG nằm trong mã nguồn FRIDAY (giữ kín cách tính): anh đặt một file `tinh_ma.py` vào thư mục dữ liệu
của plugin trên máy chủ (`server/plugin-data/friday-datcarplay/tinh_ma.py`). File có một hàm:

    def tinh_ma(vin: str, dong_xe: str = "", nam_xe: int | None = None) -> str

Mỗi lần tính, CRM chạy file đó trong một TIẾN TRÌNH RIÊNG có giới hạn thời gian (`chay_tinh_ma.py`): chương trình lỗi,
treo hay in lung tung cũng không làm sập FRIDAY, và lỗi được trả về đúng câu chữ để sales và anh Đạt thấy.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

TEN_TEP = "tinh_ma.py"
CHAY = Path(__file__).with_name("chay_tinh_ma.py")
GIOI_HAN_GIAY = 15


class LoiMa(Exception):
    """Không tính được mã. `chua_cai=True`: chưa có chương trình tính mã trên máy chủ."""

    def __init__(self, cau: str, chua_cai: bool = False):
        super().__init__(cau)
        self.chua_cai = chua_cai


class MayTinhMa:
    def __init__(self, thu_muc: Path, gioi_han_giay: float = GIOI_HAN_GIAY):
        self.tep = Path(thu_muc) / TEN_TEP
        self.gioi_han_giay = gioi_han_giay

    def co(self) -> bool:
        return self.tep.is_file()

    def tinh(self, vin: str, dong_xe: str = "", nam_xe: Optional[int] = None) -> str:
        if not self.co():
            raise LoiMa("Chưa cài chương trình tính mã trên máy chủ.", chua_cai=True)
        try:
            r = subprocess.run([sys.executable, "-I", str(CHAY), str(self.tep), str(vin), str(dong_xe or ""),
                                str(nam_xe or "")], capture_output=True, text=True, timeout=self.gioi_han_giay,
                               cwd=str(self.tep.parent))
        except subprocess.TimeoutExpired:
            raise LoiMa(f"Chương trình tính mã chạy quá {int(self.gioi_han_giay)} giây.")
        except OSError as e:
            raise LoiMa(f"Không chạy được chương trình tính mã ({type(e).__name__}).")
        dong = [x for x in (r.stdout or "").strip().splitlines() if x.strip()]
        try:
            kq = json.loads(dong[-1]) if dong else {}
        except ValueError:
            kq = {}
        if not isinstance(kq, dict):
            kq = {}
        if kq.get("loi"):
            raise LoiMa(str(kq["loi"])[:200])
        ma = str(kq.get("ma") or "").strip()
        if r.returncode != 0 or not ma:
            loi = (r.stderr or "").strip().splitlines()
            raise LoiMa("Chương trình tính mã không trả mã" + (f": {loi[-1][:160]}" if loi else "."))
        if len(ma) > 500:
            raise LoiMa("Mã trả về dài bất thường (quá 500 ký tự).")
        return ma
