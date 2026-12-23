"""Đếm token của FRIDAY nhân viên bằng cách nghe hai điểm báo số của lõi, không sửa lõi.

- quota_scheduler.observe: usage_store.record gọi ở cuối mỗi lần ghi số (mọi đường gọi model), với đúng phần token
  vừa cộng vào trang "Mức dùng".
- quota_scheduler.observe_snapshot: đường ghi số của các lượt thử nghiệm cải tiến; mỗi lần gửi lại toàn bộ số của
  một quan sát, nên chỉ đếm phần tăng so với lần trước của cùng quan sát.

Bọc một lần mỗi tiến trình. Plugin nạp lại (mỗi brain một bản) chỉ thay hàm ghi, không bọc thêm lớp, nên mỗi lần
báo số chỉ được đếm một lần. Lỗi ở hàm ghi không bao giờ làm hỏng lượt chat.
"""
from __future__ import annotations

import collections
import functools
import sys
import threading
import time

import quota_scheduler

_DAU = "_friday_han_muc_ghi"
_GIU_QUAN_SAT = 2000
_khoa = threading.Lock()
_da_thay: "collections.OrderedDict[tuple, int]" = collections.OrderedDict()


def _goi_ghi(boc, token: int) -> None:
    ghi = getattr(boc, _DAU, None)
    if ghi is None or token <= 0:
        return
    try:
        ghi(int(token), time.time())
    except Exception as e:  # noqa: BLE001 - đếm là việc phụ, không được làm hỏng lượt
        print(f"[friday-han-muc] lỗi ghi số token: {e}", file=sys.stderr)


def _boc_observe(goc):
    @functools.wraps(goc)
    def observe(provider, model, tokens, now=None):
        goc(provider, model, tokens, now)
        try:
            token = max(0, int(tokens or 0))
        except (TypeError, ValueError):
            return
        _goi_ghi(observe, token)
    return observe


def _boc_snapshot(goc):
    @functools.wraps(goc)
    def observe_snapshot(provider, model, observation_id, points, now=None):
        points = list(points)
        goc(provider, model, observation_id, points, now)
        try:
            tong = sum(max(0, int(t)) for _, t in points)
        except (TypeError, ValueError):
            return
        khoa = (str(provider), str(model), str(observation_id))
        with _khoa:
            truoc = _da_thay.get(khoa, 0)
            _da_thay[khoa] = max(truoc, tong)
            _da_thay.move_to_end(khoa)
            while len(_da_thay) > _GIU_QUAN_SAT:
                _da_thay.popitem(last=False)
        _goi_ghi(observe_snapshot, tong - truoc)
    return observe_snapshot


_DICH = (("observe", _boc_observe), ("observe_snapshot", _boc_snapshot))


def cai_dem(ghi) -> bool:
    """Cài (hoặc thay hàm ghi của) bộ đếm. `ghi(token, luc)`."""
    for ten, boc in _DICH:
        hien = getattr(quota_scheduler, ten)
        if not hasattr(hien, _DAU):
            hien = boc(hien)
            setattr(quota_scheduler, ten, hien)
        setattr(hien, _DAU, ghi)
    return True


def go_dem() -> None:
    for ten, _ in _DICH:
        hien = getattr(quota_scheduler, ten)
        if hasattr(hien, _DAU):
            setattr(quota_scheduler, ten, hien.__wrapped__)
    with _khoa:
        _da_thay.clear()
