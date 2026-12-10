"""Chạy chương trình tính mã của anh trong tiến trình riêng (xem may_ma.py).

Cách gọi: python -I chay_tinh_ma.py <đường dẫn tinh_ma.py> <VIN> <dòng xe> <đời xe>
In đúng MỘT dòng JSON ra stdout: {"ma": "..."} hoặc {"loi": "..."}. Mọi thứ chương trình tự in được dồn sang stderr.
"""
import contextlib
import importlib.util
import json
import sys


def main() -> int:
    if len(sys.argv) < 5:
        print(json.dumps({"loi": "thiếu tham số"}))
        return 2
    tep, vin, dong_xe, nam = sys.argv[1:5]
    ra = sys.stdout
    try:
        with contextlib.redirect_stdout(sys.stderr):
            spec = importlib.util.spec_from_file_location("tinh_ma_cua_anh", tep)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            ham = getattr(m, "tinh_ma", None)
            if not callable(ham):
                raise RuntimeError("file tinh_ma.py chưa có hàm tinh_ma(vin, dong_xe, nam_xe)")
            ma = ham(vin, dong_xe, int(nam) if nam.isdigit() else None)
    except Exception as e:  # noqa: BLE001 - báo đúng lỗi cho người dùng
        print(json.dumps({"loi": f"{type(e).__name__}: {e}"[:300]}, ensure_ascii=False), file=ra)
        return 1
    print(json.dumps({"ma": str(ma if ma is not None else "")}, ensure_ascii=False), file=ra)
    return 0


if __name__ == "__main__":
    sys.exit(main())
