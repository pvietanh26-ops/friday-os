"""Facebook: hẹn giờ đăng, bỏ hẹn, kiểm bài đã lên, bình luận link, đọc số liệu.

Không tự giữ token. Token Trang lấy đúng như plugin "Facebook Trang (Graph API)" có sẵn của Friday
(`system/plugins/meta-pages-graph`), bằng cách nạp lại các hàm của plugin đó. Lõi đổi tên hàm thì
`kiem_ket_noi()` báo rõ để sửa plugin này, không im lặng đăng sai.

Hẹn giờ dùng tính năng hẹn giờ của chính Facebook (`published=false` + `scheduled_publish_time`), nên
máy tắt thì bài vẫn lên đúng giờ.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime
from pathlib import Path

_CAN = ("_token", "_pages", "_resolve_page", "_get", "_post", "_delete", "_post_file", "_check")
_mod = None
_mod_loi = ""


def _thu_muc_lo_i() -> Path:
    try:
        import config
        return Path(config.__file__).resolve().parent.parent
    except Exception:
        return Path(__file__).resolve().parents[3]


def _mpg():
    """Module của plugin Facebook Trang có sẵn (nạp một lần)."""
    global _mod, _mod_loi
    if _mod is not None:
        return _mod
    p = _thu_muc_lo_i() / "system" / "plugins" / "meta-pages-graph" / "plugin.py"
    if not p.is_file():
        _mod_loi = f"không thấy plugin Facebook Trang của Friday ở {p}"
        return None
    try:
        spec = importlib.util.spec_from_file_location("friday_noi_dung_mpg", str(p))
        m = importlib.util.module_from_spec(spec)
        sys.modules["friday_noi_dung_mpg"] = m
        spec.loader.exec_module(m)
    except Exception as e:  # noqa: BLE001
        _mod_loi = f"nạp plugin Facebook Trang lỗi: {type(e).__name__}: {e}"
        return None
    thieu = [n for n in _CAN if not hasattr(m, n)]
    if thieu:
        _mod_loi = ("plugin Facebook Trang của Friday đã đổi (thiếu " + ", ".join(thieu)
                    + "), cần cập nhật plugin friday-noi-dung")
        return None
    _mod = m
    return m


def kiem_ket_noi() -> str:
    """Rỗng nếu dùng được, không thì lý do (chưa nối Fanpage, lõi đổi...)."""
    m = _mpg()
    if m is None:
        return _mod_loi or "không dùng được plugin Facebook Trang"
    try:
        return m._check() or ""
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"


def _loi(d) -> str:
    if isinstance(d, dict) and d.get("error"):
        e = d["error"]
        return str(e.get("message") if isinstance(e, dict) else e)
    return ""


class FacebookThat:
    """Gọi Graph API thật. Mọi hàm trả dict có `loi` (rỗng nếu ổn)."""

    async def _trang(self, tcfg: dict):
        m = _mpg()
        if m is None:
            return None, None, None, _mod_loi
        token = await m._token()
        if not token:
            return None, None, None, (m._check() or "chưa nối Fanpage")
        args = {"page_id": tcfg.get("page_id")} if tcfg.get("page_id") else {"page": tcfg.get("ten_facebook") or tcfg.get("ten") or ""}
        pid, ptok, pname, err = await m._resolve_page(args, token)
        if err:
            return None, None, None, str(err).replace("ERROR: ", "")
        return pid, ptok, pname, ""

    async def ds_trang(self) -> dict:
        m = _mpg()
        if m is None:
            return {"loi": _mod_loi, "trang": []}
        token = await m._token()
        if not token:
            return {"loi": m._check() or "chưa nối Fanpage", "trang": []}
        pages, err = await m._pages(token)
        if err:
            return {"loi": str(err).replace("ERROR: ", ""), "trang": []}
        return {"loi": "", "trang": [{"id": p.get("id"), "ten": p.get("name")} for p in (pages or [])]}

    async def hen_gio(self, tcfg: dict, noi_dung: str, anh: Path | None, gio: datetime) -> dict:
        m = _mpg()
        pid, ptok, pname, err = await self._trang(tcfg)
        if err:
            return {"loi": err}
        ts = str(int(gio.timestamp()))
        if anh:
            d = await m._post_file(f"{pid}/photos", str(anh),
                                   {"caption": noi_dung, "published": "false", "scheduled_publish_time": ts}, ptok)
            if _loi(d):
                return {"loi": _loi(d)}
            return {"loi": "", "trang_id": pid, "trang_ten": pname, "photo_id": d.get("id"),
                    "post_id": d.get("post_id") or ""}
        d = await m._post(f"{pid}/feed",
                          {"message": noi_dung, "published": "false", "scheduled_publish_time": ts}, ptok)
        if _loi(d):
            return {"loi": _loi(d)}
        return {"loi": "", "trang_id": pid, "trang_ten": pname, "post_id": d.get("id") or "", "photo_id": ""}

    async def _token_trang(self, trang_id: str):
        m = _mpg()
        if m is None:
            return None, _mod_loi
        token = await m._token()
        if not token:
            return None, (m._check() or "chưa nối Fanpage")
        pid, ptok, _pn, err = await m._resolve_page({"page_id": trang_id}, token)
        return (ptok, "") if not err else (None, str(err).replace("ERROR: ", ""))

    async def xoa(self, trang_id: str, obj_id: str) -> dict:
        m = _mpg()
        ptok, err = await self._token_trang(trang_id)
        if err:
            return {"loi": err}
        d = await m._delete(obj_id, ptok)
        return {"loi": _loi(d)}

    async def tinh_trang(self, trang_id: str, post_id: str, photo_id: str) -> dict:
        """{loi, da_len, post_id, link, luc}. Ảnh hẹn giờ: hỏi `page_story_id` của ảnh để ra mã bài."""
        m = _mpg()
        ptok, err = await self._token_trang(trang_id)
        if err:
            return {"loi": err}
        if not post_id and photo_id:
            d = await m._get(photo_id, {"fields": "page_story_id"}, ptok)
            if _loi(d):
                return {"loi": _loi(d)}
            post_id = d.get("page_story_id") or ""
            if not post_id:
                return {"loi": "", "da_len": False, "post_id": ""}
        d = await m._get(post_id, {"fields": "is_published,permalink_url,created_time"}, ptok)
        if _loi(d):
            return {"loi": _loi(d)}
        return {"loi": "", "da_len": bool(d.get("is_published")), "post_id": post_id,
                "link": d.get("permalink_url") or "", "luc": d.get("created_time") or ""}

    async def binh_luan(self, trang_id: str, obj_id: str, chu: str) -> dict:
        m = _mpg()
        ptok, err = await self._token_trang(trang_id)
        if err:
            return {"loi": err}
        d = await m._post(f"{obj_id}/comments", {"message": chu}, ptok)
        if _loi(d):
            return {"loi": _loi(d)}
        return {"loi": "", "id": d.get("id") or ""}

    async def so_lieu(self, trang_id: str, post_id: str) -> dict:
        """Tương tác (luôn thử) + tiếp cận, lượt bấm (cần quyền đọc số liệu Trang; thiếu thì ghi lý do)."""
        m = _mpg()
        ptok, err = await self._token_trang(trang_id)
        if err:
            return {"loi": err}
        out = {"loi": ""}
        d = await m._get(post_id, {"fields": "shares,comments.summary(true).limit(0),reactions.summary(true).limit(0)"}, ptok)
        if _loi(d):
            out["loi"] = _loi(d)
        else:
            out["chia_se"] = ((d.get("shares") or {}).get("count")) or 0
            out["binh_luan"] = (((d.get("comments") or {}).get("summary") or {}).get("total_count")) or 0
            out["cam_xuc"] = (((d.get("reactions") or {}).get("summary") or {}).get("total_count")) or 0
        i = await m._get(f"{post_id}/insights", {"metric": "post_impressions_unique,post_clicks"}, ptok)
        if _loi(i):
            out["ghi_chu"] = "chưa đọc được tiếp cận và lượt bấm: " + _loi(i)[:160]
        else:
            for row in i.get("data") or []:
                vals = row.get("values") or [{}]
                v = vals[0].get("value") if vals else None
                if row.get("name") == "post_impressions_unique":
                    out["tiep_can"] = v
                elif row.get("name") == "post_clicks":
                    out["luot_bam"] = v
        return out
