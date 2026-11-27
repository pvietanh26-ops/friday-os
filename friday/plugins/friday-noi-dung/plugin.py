"""FRIDAY OS - plugin "Nội dung và duyệt" (friday-noi-dung).

Thêm cho mọi bộ não AI của Friday:
- `noidung_kiem`   kiểm bài bằng mã theo trang DNA của anh (cụm cấm, tên cấm, trộn nhận diện, số tiền...);
- `hopduyet_them`  đưa bài vào hộp duyệt (kèm kết quả chấm của AI), có tự duyệt nếu anh bật;
- `hopduyet_xem`   xem bài trong hộp, lý do anh loại/sửa, số liệu sau khi đăng;
- `anh_ghep_chu`   ghép tiêu đề, phụ đề, logo lên ảnh nền bằng mã (chữ luôn đúng dấu).
Trang duyệt: /ext/friday-noi-dung/ (phải đăng nhập Friday). Duyệt và loại CHỈ bấm được trên trang này.
Luồng nền 5 phút: hẹn giờ trên Facebook, xác minh bài đã lên, bình luận link (nếu anh bật), số liệu.

Mã gốc nằm ở `friday/plugins/friday-noi-dung/`; `friday/plugins/cai-dat.sh` chép sang `server/plugins/`.
"""
from __future__ import annotations

import json
from pathlib import Path

import sys as _sys

# Nạp lại plugin (tắt bật, cập nhật mã): lõi FRIDAY chạy lại file này nhưng các module con (web, nghiep_vu...)
# còn bản cũ trong sys.modules, nên `from . import ...` sẽ lấy mã CŨ. Xoá chúng trước để luôn nạp mã mới trên đĩa.
for _m in [_m for _m in list(_sys.modules) if _m.startswith(__name__ + ".")]:
    _sys.modules.pop(_m, None)

from . import anh as anh_mod
from . import fb, kiem, nen, web
from .kho import TRANG_THAI, LoiKho
from .nghiep_vu import NghiepVu


def _nao_mac_dinh() -> Path | None:
    try:
        import brain_ident
        return Path(brain_ident.default_dir())
    except Exception:  # noqa: BLE001
        pass
    try:
        import default_brain
        return Path(default_brain.path(default_brain.brains_dir_from_env()))
    except Exception:  # noqa: BLE001
        return None


def _nao(ctx) -> Path | None:
    return Path(ctx.vault_root) if getattr(ctx, "vault_root", None) else _nao_mac_dinh()


def _nv(ctx) -> NghiepVu:
    v = _nao(ctx)
    if not v:
        raise LoiKho("không xác định được não")
    return NghiepVu(v, ctx.data_dir, fb=fb.FacebookThat())


def _json(d) -> str:
    return json.dumps(d, ensure_ascii=False, default=str)


def register(ctx):
    # ---------- tool: kiểm bằng mã ----------
    def t_kiem(args, c):
        args = args or {}
        try:
            nv = _nv(c)
            text = str(args.get("noi_dung") or "")
            if not text and args.get("file"):
                p = nv.kho.trong_nao(str(args["file"]))
                if not p or not p.is_file():
                    return "ERROR: không thấy file trong não"
                text = kiem.tach_bai_dang(p.read_text(encoding="utf-8"))
            cfg = nv.dna()
            kq = kiem.kiem(text, str(args.get("trang") or ""), cfg, str(args.get("loai") or "bai-fanpage"))
            kq["dna"] = cfg.get("_loi") or f"trang DNA phiên bản {cfg.get('phien_ban')}"
            return _json(kq)
        except LoiKho as e:
            return f"ERROR: {e}"

    ctx.register_tool(
        name="noidung_kiem",
        description=("Kiểm một bài Fanpage BẰNG MÃ theo trang 'DNA và sản phẩm' trong não: cụm từ hứa hẹn thu nhập, "
                     "tên cấm, trộn nhận diện giữa các trang, số tiền chưa chốt mà không ghi giả định, gạch ngang dài, "
                     "emoji, độ dài, hashtag. Trả danh sách lỗi mức 'nang' (cờ đỏ) và 'nhe'. Dùng trước khi chấm "
                     "và trước khi đưa bài vào hộp duyệt."),
        handler=t_kiem, min_mode="readonly",
        schema={"type": "object", "properties": {
            "noi_dung": {"type": "string", "description": "Toàn văn bài sẽ đăng"},
            "file": {"type": "string", "description": "Hoặc đường file bài trong não (lấy mục '## Bài đăng')"},
            "trang": {"type": "string", "description": "Mã trang: VH, TM hoặc GG"},
            "loai": {"type": "string", "description": "bai-fanpage (mặc định)"}}})

    # ---------- tool: đưa vào hộp duyệt ----------
    def t_them(args, c):
        try:
            return _json(_nv(c).them(args or {}))
        except LoiKho as e:
            return f"ERROR: {e}"

    ctx.register_tool(
        name="hopduyet_them",
        description=("Đưa một bài Fanpage vào HỘP DUYỆT của anh (trang /ext/friday-noi-dung/). Truyền 'file' (bài trong não, "
                     "lấy mục '## Bài đăng', ảnh cùng tên tự kèm) hoặc 'noi_dung'; 'cham' là JSON kết quả skill "
                     "cham-diem-noi-dung {pass, diem, chi_tiet, ly_do, rubric}. Plugin tự kiểm lại bằng mã. Gửi lại cùng "
                     "'ma' là nộp bản mới. KHÔNG đăng gì: chỉ anh duyệt trên trang (hoặc tự duyệt nếu anh đã bật)."),
        handler=t_them, min_mode="safe",
        schema={"type": "object", "properties": {
            "ma": {"type": "string", "description": "Mã bài, ví dụ TM-20261127 (bỏ trống thì lấy theo tên file)"},
            "file": {"type": "string"}, "noi_dung": {"type": "string"},
            "trang": {"type": "string", "description": "VH, TM hoặc GG (bỏ trống thì lấy phần đầu của mã)"},
            "tieu_de": {"type": "string"}, "anh": {"type": "string", "description": "Đường ảnh trong não"},
            "ngay_dang_du_kien": {"type": "string", "description": "YYYY-MM-DD"},
            "san_pham": {"type": "string", "description": "Mã sản phẩm trong trang DNA để bình luận link (nếu anh bật)"},
            "cham": {"type": "object", "description": "Kết quả chấm của skill cham-diem-noi-dung"}}})

    # ---------- tool: xem hộp ----------
    def t_xem(args, c):
        args = args or {}
        try:
            nv = _nv(c)
            if args.get("ma"):
                it = nv.kho.doc(str(args["ma"]))
                return _json(it) if it else "ERROR: không có bài này"
            tu = None
            if args.get("so_ngay"):
                from datetime import timedelta
                tu = nv.now() - timedelta(days=max(1, min(90, int(args["so_ngay"]))))
            tt = args.get("trang_thai")
            if isinstance(tt, str) and tt:
                tt = [x.strip() for x in tt.split(",") if x.strip()]
            ds = nv.kho.ds(trang_thai=tt or None, trang=args.get("trang") or None, tu=tu)
            gon = [{k: it.get(k) for k in ("ma", "trang", "trang_thai", "tieu_de", "gio_dang", "duyet_boi",
                                         "nhom_ly_do", "ly_do", "anh_da_sua", "so_lieu", "fb_link", "nguon")}
                   | {"diem": (it.get("cham") or {}).get("diem"),
                      "loi_nang": sum(1 for x in it.get("loi_ma") or [] if x.get("muc_do") == "nang")}
                   for it in ds[:200]]
            return _json({"so_bai": len(ds), "trang_thai_co_the": TRANG_THAI, "ds": gon})
        except (LoiKho, ValueError) as e:
            return f"ERROR: {e}"

    ctx.register_tool(
        name="hopduyet_xem",
        description=("Xem bài trong hộp duyệt Fanpage: lọc theo trạng thái (cho_duyet, can_sua, da_duyet, da_hen_gio, "
                     "da_dang, da_loai, het_han, loi_dang), theo trang, theo số ngày gần đây; hoặc một bài theo 'ma' "
                     "(kèm lịch sử, lý do anh loại/sửa, số liệu 1h/6h/24h/72h). Chỉ đọc."),
        handler=t_xem, min_mode="readonly",
        schema={"type": "object", "properties": {
            "ma": {"type": "string"}, "trang_thai": {"type": "string", "description": "Một hay nhiều, cách dấu phẩy"},
            "trang": {"type": "string"}, "so_ngay": {"type": "integer"}}})

    # ---------- tool: ghép chữ lên ảnh ----------
    def t_anh(args, c):
        args = args or {}
        try:
            nv = _nv(c)
            nen_p = nv.kho.trong_nao(str(args.get("nen") or ""))
            if not nen_p or not nen_p.is_file():
                return "ERROR: không thấy ảnh nền trong não ('nen')"
            trang = str(args.get("trang") or "").upper()
            cfg = nv.dna()
            logo_rel = str(args.get("logo") or (cfg["trang"].get(trang, {}).get("logo") or "")).strip()
            logo = None
            if logo_rel and logo_rel.lower() != "khong":
                logo = nv.kho.trong_nao(logo_rel)
                if not logo or not logo.is_file():
                    return f"ERROR: không thấy logo '{logo_rel}' trong não"
            ra_rel = str(args.get("ra") or "").strip()
            if ra_rel:
                ra = nv.kho.trong_nao(ra_rel)
                if not ra or ra.suffix.lower() != ".png":
                    return "ERROR: 'ra' phải là file .png nằm trong não"
            else:
                ten = nen_p.stem[:-4] if nen_p.stem.endswith("-nen") else nen_p.stem + "-chu"
                ra = nen_p.with_name(ten + ".png")
            kq = anh_mod.ghep(nen_p, ra, str(args.get("tieu_de") or ""), str(args.get("phu_de") or ""), logo, trang,
                              str(args.get("kho") or "4:5"), str(args.get("vi_tri") or "tren"))
            if kq.get("loi"):
                return "ERROR: " + kq["loi"]
            kq["duong"] = nv.kho.tuong_doi(Path(kq["duong"]))
            return _json(kq)
        except LoiKho as e:
            return f"ERROR: {e}"

    ctx.register_tool(
        name="anh_ghep_chu",
        description=("Ghép TIÊU ĐỀ (tối đa 8 từ, in hoa), phụ đề và logo thật của trang lên một ẢNH NỀN KHÔNG CHỮ trong não, "
                     "bằng mã nên chữ tiếng Việt luôn đúng dấu; xuất PNG 1080x1350 (4:5). Ảnh nền tên 'XX-nen.png' thì ra "
                     "'XX.png'. Dùng sau khi tạo ảnh nền bằng javis_generate_image (dặn GPT không vẽ chữ)."),
        handler=t_anh, min_mode="safe",
        schema={"type": "object", "properties": {
            "nen": {"type": "string", "description": "Đường ảnh nền trong não"},
            "tieu_de": {"type": "string"}, "phu_de": {"type": "string"},
            "trang": {"type": "string", "description": "VH, TM hoặc GG (màu và logo theo trang)"},
            "logo": {"type": "string", "description": "Đường logo trong não; 'khong' để bỏ logo"},
            "ra": {"type": "string", "description": "Đường file .png kết quả trong não"},
            "kho": {"type": "string", "description": "4:5 (mặc định), 1:1, 16:9, 9:16"},
            "vi_tri": {"type": "string", "description": "tren (mặc định) hoặc duoi"}},
            "required": ["nen", "tieu_de"]})

    # ---------- trang web + luồng nền ----------
    def _nv_mac_dinh():
        v = _nao_mac_dinh()
        return NghiepVu(v, ctx.data_dir, fb=fb.FacebookThat()) if v else None

    web.dang_ky(ctx, _nv_mac_dinh)
    nen.bat(ctx, _nv_mac_dinh)
