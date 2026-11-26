"""Nghiệp vụ hộp duyệt: thêm bài, duyệt, sửa, trả về sửa, loại, bỏ hẹn, tự duyệt, việc sau khi đăng.

Facebook đi qua một đối tượng `fb` truyền vào (FacebookThat khi chạy thật, bản giả khi test).
Mọi quyết định ghi vào lịch sử của bài và nhật ký `nhat-ky.jsonl` trong thư mục dữ liệu plugin.
"""
from __future__ import annotations

import difflib
import json
from datetime import timedelta
from pathlib import Path

from . import dna, kiem, lich
from .kho import (CAI_DAT_MAC_DINH, CON_SUA_DUOC, LOAI_HOP_LE, NHOM_LY_DO, Kho, LoiKho, chuan_cai_dat,
                  ghi_lich_su, ma_hop_le, xet_tu_duyet)

GIAO_FACEBOOK = {"da_hen_gio", "da_dang"}
LAN_THU_BINH_LUAN = 3


class NghiepVu:
    def __init__(self, vault, data_dir, fb=None, now_fn=lich.bay_gio):
        self.kho = Kho(vault)
        self.vault = Path(vault)
        self.data_dir = Path(data_dir)
        self.fb = fb
        self.now = now_fn

    # ---------- cài đặt, nhật ký ----------
    def _duong_cai_dat(self) -> Path:
        return self.data_dir / "cai-dat.json"

    def cai_dat(self) -> dict:
        try:
            d = json.loads(self._duong_cai_dat().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = dict(CAI_DAT_MAC_DINH)
        return chuan_cai_dat(d)

    def luu_cai_dat(self, moi: dict) -> dict:
        cu = self.cai_dat()
        gop = chuan_cai_dat({**cu, **(moi or {})})
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._duong_cai_dat().write_text(json.dumps(gop, ensure_ascii=False, indent=2), encoding="utf-8")
        if gop != cu:
            self.nhat_ky("doi_cai_dat", "", {"truoc": cu, "sau": gop})
        return gop

    def nhat_ky(self, viec: str, ma: str, chi_tiet=None) -> None:
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.data_dir / "nhat-ky.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"luc": lich.iso(self.now()), "viec": viec, "ma": ma,
                                    "chi_tiet": chi_tiet or {}}, ensure_ascii=False, default=str) + "\n")
        except OSError:
            pass

    def dna(self) -> dict:
        return dna.doc(self.vault)

    # ---------- thêm bài ----------
    def them(self, args: dict) -> dict:
        args = dict(args or {})
        cfg = self.dna()
        nguon = str(args.get("file") or "").strip()
        fm_nguon, md_nguon = {}, ""
        if nguon:
            p = self.kho.trong_nao(nguon)
            if not p or not p.is_file():
                raise LoiKho(f"không thấy file bài '{nguon}' trong não")
            md_nguon = p.read_text(encoding="utf-8")
            from .kho import tach
            fm_nguon, _ = tach(md_nguon)
            nguon = self.kho.tuong_doi(p)
        ma = str(args.get("ma") or fm_nguon.get("ma_bai") or (Path(nguon).stem if nguon else "")).strip()
        if not ma_hop_le(ma):
            raise LoiKho("cần 'ma' hợp lệ (chữ, số, gạch nối), ví dụ TM-20261127")
        noi_dung = kiem.chuan(str(args.get("noi_dung") or "")).strip() or (kiem.tach_bai_dang(md_nguon) if md_nguon else "")
        if not noi_dung:
            raise LoiKho("bài không có nội dung: truyền 'noi_dung' hoặc 'file' có mục '## Bài đăng'")
        trang = str(args.get("trang") or ma.split("-")[0]).strip().upper()
        if cfg["trang"] and trang not in cfg["trang"]:
            raise LoiKho(f"trang '{trang}' không có trong trang DNA (đang có: {', '.join(cfg['trang'])})")
        loai = str(args.get("loai") or "bai-fanpage").strip()
        if loai not in LOAI_HOP_LE:
            raise LoiKho(f"loại '{loai}' không hợp lệ")
        anh = str(args.get("anh") or "").strip()
        if not anh and nguon:
            for duoi in (".png", ".jpg", ".jpeg"):
                cand = self.kho.trong_nao(str(Path(nguon).with_suffix(duoi)))
                if cand and cand.is_file():
                    anh = self.kho.tuong_doi(cand)
                    break
        if anh:
            pa = self.kho.trong_nao(anh)
            if not pa or not pa.is_file():
                raise LoiKho(f"không thấy ảnh '{anh}' trong não")
            anh = self.kho.tuong_doi(pa)
        tieu_de = str(args.get("tieu_de") or "").strip()
        if not tieu_de and md_nguon:
            for dong in md_nguon.splitlines():
                if dong.startswith("# "):
                    tieu_de = dong[2:].strip()
                    break
        tieu_de = tieu_de or str(fm_nguon.get("chu_de") or "") or noi_dung.splitlines()[0][:90]
        ngay = str(args.get("ngay_dang_du_kien") or fm_nguon.get("ngay_dang_du_kien") or "").strip()
        san_pham = str(args.get("san_pham") or "").strip()
        if san_pham and not dna.san_pham(cfg, san_pham):
            raise LoiKho(f"sản phẩm '{san_pham}' không có trong trang DNA")
        cham = _chuan_cham(args.get("cham"))
        kq = kiem.kiem(noi_dung, trang, cfg, loai)
        now = self.now()
        cd = self.cai_dat()

        def _fn(cu):
            if cu and cu.get("trang_thai") in GIAO_FACEBOOK:
                raise LoiKho(f"bài {ma} đã giao Facebook ({cu.get('trang_thai')}); bỏ hẹn trên trang duyệt trước khi gửi bản mới")
            it = dict(cu or {})
            it.update({
                "type": "hop-duyet", "ma": ma, "trang": trang, "loai": loai, "tieu_de": tieu_de,
                "nguon": nguon, "anh": anh, "ngay_dang_du_kien": ngay, "san_pham": san_pham,
                "cham": cham, "loi_ma": kq["loi"], "so_tu": kq["so_tu"], "dna_phien_ban": cfg.get("phien_ban", 0),
                "trang_thai": "cho_duyet", "tao_luc": (cu or {}).get("tao_luc") or lich.iso(now),
                "het_han": lich.iso(now + timedelta(hours=cd["het_han_gio"])),
                "gio_dang": "", "duyet_boi": "", "ly_do": "", "nhom_ly_do": "",
                "phien_ban": int((cu or {}).get("phien_ban") or 0) + 1,
                "noi_dung": noi_dung,
            })
            ghi_lich_su(it, "nhan_ban_moi" if cu else "vao_hop", "friday",
                        f"điểm {cham.get('diem', '?')}, lỗi mã {kq['so_nang']} nặng / {kq['so_nhe']} nhẹ")
            duoc, ly_do = xet_tu_duyet(it, cd)
            it["tu_duyet_xet"] = ly_do
            if duoc:
                ngay_d = _ngay(ngay)
                gio = lich.goi_y_gio(cfg["trang"].get(trang, {}).get("gio_dang", ""), ngay_d,
                                     lambda d: self._dem_ngay(trang, d, bo_qua=ma), cd["toi_da_moi_ngay"],
                                     now, cd["gio_yen_lang"])
                if gio:
                    it.update({"trang_thai": "da_duyet", "duyet_boi": "tu-dong", "gio_dang": lich.iso(gio)})
                    ghi_lich_su(it, "tu_dong_duyet", "tu-dong", f"{ly_do}; giờ đăng {lich.iso(gio)}")
                else:
                    it["tu_duyet_xet"] = "đủ điều kiện nhưng không còn giờ trống trong 30 ngày"
            return it

        it = self.kho.tao_hoac_cap_nhat(ma, _fn)
        self.nhat_ky("them", ma, {"trang_thai": it["trang_thai"], "diem": cham.get("diem"),
                                  "loi_nang": kq["so_nang"], "loi_nhe": kq["so_nhe"]})
        if it["trang_thai"] == "da_duyet":
            self.nhat_ky("tu_dong_duyet", ma, {"diem": cham.get("diem"), "nguong": cd["nguong"], "gio_dang": it["gio_dang"]})
        return {"ma": ma, "trang_thai": it["trang_thai"], "loi_nang": kq["so_nang"], "loi_nhe": kq["so_nhe"],
                "tu_duyet": it.get("tu_duyet_xet", ""), "gio_dang": it.get("gio_dang", ""),
                "duong": f"{self.kho.tuong_doi(self.kho.duong(ma))}"}

    def _dem_ngay(self, trang: str, d, bo_qua: str = "") -> int:
        n = 0
        for it in self.kho.ds(trang_thai=["da_duyet", "da_hen_gio", "da_dang"], trang=trang):
            if it.get("ma") == bo_qua:
                continue
            g = lich.doc_iso(it.get("gio_dang"))
            if g and g.date() == d:
                n += 1
        return n

    # ---------- anh thao tác trên trang duyệt ----------
    def sua(self, ma: str, noi_dung: str, ai: str = "anh") -> dict:
        noi_dung = kiem.chuan(str(noi_dung or "")).strip()
        if not noi_dung:
            raise LoiKho("nội dung sửa đang trống")
        cfg = self.dna()

        def _fn(it):
            if it.get("trang_thai") not in CON_SUA_DUOC:
                raise LoiKho(f"bài đang '{it.get('trang_thai')}', không sửa được (bỏ hẹn trước)")
            cu = it.get("noi_dung", "")
            if cu == noi_dung:
                return it
            self.kho.luu_ban_goc(ma, cu)
            kq = kiem.kiem(noi_dung, it.get("trang"), cfg, it.get("loai") or "bai-fanpage")
            ti_le = difflib.SequenceMatcher(None, cu, noi_dung).ratio()
            it.update({"noi_dung": noi_dung, "loi_ma": kq["loi"], "so_tu": kq["so_tu"],
                       "phien_ban": int(it.get("phien_ban") or 0) + 1, "anh_da_sua": True})
            if it.get("trang_thai") == "da_duyet":
                it.update({"trang_thai": "cho_duyet", "duyet_boi": "", "gio_dang": ""})
            ghi_lich_su(it, "anh_sua", ai, f"giữ {ti_le:.0%} bản trước")
            return it

        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("sua", ma, {"ai": ai})
        return _tom_tat(it)

    def tra_ve_sua(self, ma: str, nhom: str, ly_do: str, ai: str = "anh") -> dict:
        nhom, ly_do = _kiem_ly_do(nhom, ly_do)

        def _fn(it):
            if it.get("trang_thai") in GIAO_FACEBOOK:
                raise LoiKho("bài đã giao Facebook, bỏ hẹn trước")
            it.update({"trang_thai": "can_sua", "nhom_ly_do": nhom, "ly_do": ly_do, "gio_dang": "", "duyet_boi": ""})
            ghi_lich_su(it, "tra_ve_sua", ai, f"{nhom}: {ly_do}")
            return it

        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("tra_ve_sua", ma, {"nhom": nhom, "ly_do": ly_do})
        return _tom_tat(it)

    def loai(self, ma: str, nhom: str, ly_do: str, ai: str = "anh") -> dict:
        nhom, ly_do = _kiem_ly_do(nhom, ly_do)

        def _fn(it):
            if it.get("trang_thai") in GIAO_FACEBOOK:
                raise LoiKho("bài đã giao Facebook, bỏ hẹn trước khi loại")
            it.update({"trang_thai": "da_loai", "nhom_ly_do": nhom, "ly_do": ly_do, "gio_dang": "", "duyet_boi": ""})
            ghi_lich_su(it, "loai", ai, f"{nhom}: {ly_do}")
            return it

        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("loai", ma, {"nhom": nhom, "ly_do": ly_do})
        return _tom_tat(it)

    async def duyet(self, ma: str, gio_dang: str = "", noi_dung: str | None = None, san_pham: str | None = None,
                    xac_nhan_loi_nang: bool = False, ai: str = "anh") -> dict:
        if noi_dung is not None and str(noi_dung).strip():
            hien = self.kho.doc(ma) or {}
            if kiem.chuan(str(noi_dung)).strip() != (hien.get("noi_dung") or ""):
                self.sua(ma, noi_dung, ai=ai)
        cfg = self.dna()
        cd = self.cai_dat()
        now = self.now()
        if san_pham is not None and str(san_pham).strip() and not dna.san_pham(cfg, str(san_pham).strip()):
            raise LoiKho(f"sản phẩm '{san_pham}' không có trong trang DNA")
        hien = self.kho.doc(ma)
        if not hien:
            raise LoiKho(f"không có bài {ma}")
        if hien.get("trang_thai") not in CON_SUA_DUOC:
            raise LoiKho(f"bài đang '{hien.get('trang_thai')}', không duyệt lại được")
        so_nang = sum(1 for x in (hien.get("loi_ma") or []) if x.get("muc_do") == kiem.NANG)
        if so_nang and not xac_nhan_loi_nang:
            raise LoiKho(f"bài còn {so_nang} lỗi nặng; xem cờ đỏ rồi xác nhận nếu vẫn duyệt")
        trang = str(hien.get("trang") or "")
        if gio_dang:
            gio = lich.doc_iso(gio_dang)
            if not gio:
                raise LoiKho("giờ đăng không đọc được")
        else:
            gio = lich.goi_y_gio(cfg["trang"].get(trang, {}).get("gio_dang", ""), _ngay(hien.get("ngay_dang_du_kien")),
                                 lambda d: self._dem_ngay(trang, d, bo_qua=ma), cd["toi_da_moi_ngay"], now,
                                 cd["gio_yen_lang"])
            if not gio:
                raise LoiKho("không tìm được giờ trống trong 30 ngày, chọn giờ tay")
        ly = lich.kiem_gio_hen(gio, now)
        if ly:
            raise LoiKho(ly)
        if lich.trong_gio_yen_lang(gio, cd["gio_yen_lang"]):
            a, b = cd["gio_yen_lang"]
            raise LoiKho(f"giờ đăng rơi vào giờ yên lặng {a}h-{b}h; đổi giờ hoặc chỉnh ở Cài đặt")

        def _fn(it):
            it.update({"trang_thai": "da_duyet", "duyet_boi": ai, "gio_dang": lich.iso(gio),
                       "ly_do": "", "nhom_ly_do": ""})
            if san_pham is not None:
                it["san_pham"] = str(san_pham).strip()
            ghi_lich_su(it, "duyet", ai, f"giờ đăng {lich.iso(gio)}" + (" (đã xác nhận lỗi nặng)" if so_nang else ""))
            return it

        self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("duyet", ma, {"ai": ai, "gio_dang": lich.iso(gio), "xac_nhan_loi_nang": bool(so_nang)})
        return await self.day_len_facebook(ma)

    async def day_len_facebook(self, ma: str) -> dict:
        """Bài 'da_duyet' → hẹn giờ trên Facebook. Lỗi thì sang 'loi_dang' kèm lý do."""
        it = self.kho.doc(ma)
        if not it or it.get("trang_thai") != "da_duyet":
            raise LoiKho(f"bài {ma} không ở trạng thái đã duyệt")
        if self.fb is None:
            return self._loi_dang(ma, "chưa có kết nối Facebook trong plugin")
        cfg = self.dna()
        tcfg = cfg["trang"].get(str(it.get("trang") or ""), {})
        if not tcfg:
            return self._loi_dang(ma, f"trang '{it.get('trang')}' không có trong trang DNA")
        anh = self.kho.trong_nao(it.get("anh")) if it.get("anh") else None
        if it.get("anh") and (not anh or not anh.is_file()):
            return self._loi_dang(ma, f"không thấy ảnh {it.get('anh')}")
        gio = lich.doc_iso(it.get("gio_dang"))
        ly = lich.kiem_gio_hen(gio, self.now()) if gio else "chưa có giờ đăng"
        if ly:
            return self._loi_dang(ma, ly)
        kq = await self.fb.hen_gio(tcfg, it.get("noi_dung", ""), anh, gio)
        if kq.get("loi"):
            return self._loi_dang(ma, kq["loi"])

        def _fn(x):
            if x.get("trang_thai") != "da_duyet":
                raise LoiKho("trạng thái đổi trong lúc gửi Facebook")
            x.update({"trang_thai": "da_hen_gio", "fb_trang_id": kq.get("trang_id") or "",
                      "fb_trang_ten": kq.get("trang_ten") or "", "fb_post_id": kq.get("post_id") or "",
                      "fb_photo_id": kq.get("photo_id") or "", "loi_dang": ""})
            ghi_lich_su(x, "hen_gio_facebook", "friday", f"Trang {kq.get('trang_ten')}, giờ {x.get('gio_dang')}")
            return x

        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("hen_gio", ma, {"post_id": it.get("fb_post_id"), "photo_id": it.get("fb_photo_id")})
        return _tom_tat(it)

    def _loi_dang(self, ma: str, ly_do: str) -> dict:
        def _fn(x):
            x.update({"trang_thai": "loi_dang", "loi_dang": str(ly_do)[:400]})
            ghi_lich_su(x, "loi_dang", "friday", ly_do)
            return x
        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("loi_dang", ma, {"ly_do": ly_do})
        return _tom_tat(it)

    async def bo_hen(self, ma: str, ai: str = "anh") -> dict:
        it = self.kho.doc(ma)
        if not it:
            raise LoiKho(f"không có bài {ma}")
        if it.get("trang_thai") != "da_hen_gio":
            raise LoiKho("chỉ bỏ hẹn được bài đang 'Đã hẹn giờ'")
        obj = it.get("fb_photo_id") or it.get("fb_post_id")
        if obj and self.fb is not None:
            kq = await self.fb.xoa(it.get("fb_trang_id") or "", obj)
            if kq.get("loi"):
                raise LoiKho("Facebook chưa xoá được bài hẹn: " + kq["loi"])

        def _fn(x):
            x.update({"trang_thai": "cho_duyet", "gio_dang": "", "duyet_boi": "", "fb_post_id": "",
                      "fb_photo_id": "", "het_han": lich.iso(self.now() + timedelta(hours=self.cai_dat()["het_han_gio"]))})
            ghi_lich_su(x, "bo_hen", ai, "đã xoá bài hẹn trên Facebook")
            return x

        it = self.kho.cap_nhat(ma, _fn)
        self.nhat_ky("bo_hen", ma, {"ai": ai})
        return _tom_tat(it)

    # ---------- việc nền ----------
    def quet_het_han(self) -> int:
        now = self.now()
        n = 0
        for it in self.kho.ds(trang_thai="cho_duyet"):
            hh = lich.doc_iso(it.get("het_han"))
            if hh and hh < now:
                def _fn(x):
                    if x.get("trang_thai") != "cho_duyet":
                        return x
                    x["trang_thai"] = "het_han"
                    ghi_lich_su(x, "het_han", "friday", "quá hạn chờ duyệt")
                    return x
                self.kho.cap_nhat(it["ma"], _fn)
                n += 1
        return n

    async def mot_vong_nen(self) -> dict:
        """Một vòng việc nền: hết hạn, đẩy bài đã duyệt lên Facebook, xác minh bài đã lên, bình luận
        link, chụp số liệu. Trả số việc đã làm."""
        dem = {"het_han": self.quet_het_han(), "hen_gio": 0, "da_len": 0, "binh_luan": 0, "so_lieu": 0}
        if self.fb is None:
            return dem
        now = self.now()
        cfg = self.dna()
        cd = self.cai_dat()
        for it in self.kho.ds(trang_thai="da_duyet"):
            ma = it["ma"]
            gio = lich.doc_iso(it.get("gio_dang"))
            if gio and lich.kiem_gio_hen(gio, now) and it.get("duyet_boi") == "tu-dong":
                trang = it.get("trang", "")
                moi = lich.goi_y_gio(cfg["trang"].get(trang, {}).get("gio_dang", ""), None,
                                     lambda d, t=trang, m=ma: self._dem_ngay(t, d, bo_qua=m),
                                     cd["toi_da_moi_ngay"], now, cd["gio_yen_lang"])
                if moi:
                    def _fn(x, moi=moi):
                        x["gio_dang"] = lich.iso(moi)
                        ghi_lich_su(x, "doi_gio", "tu-dong", "giờ cũ đã qua khi máy tắt")
                        return x
                    self.kho.cap_nhat(ma, _fn)
            await self.day_len_facebook(ma)
            dem["hen_gio"] += 1
        for it in self.kho.ds(trang_thai="da_hen_gio"):
            gio = lich.doc_iso(it.get("gio_dang"))
            if not gio or now < gio + timedelta(minutes=2):
                continue
            tt = await self.fb.tinh_trang(it.get("fb_trang_id") or "", it.get("fb_post_id") or "",
                                         it.get("fb_photo_id") or "")
            if tt.get("loi") or not tt.get("da_len"):
                continue

            def _fn(x, tt=tt):
                x.update({"trang_thai": "da_dang", "fb_post_id": tt.get("post_id") or x.get("fb_post_id"),
                          "fb_link": tt.get("link") or "", "gio_len": tt.get("luc") or x.get("gio_dang")})
                ghi_lich_su(x, "da_len", "friday", tt.get("link") or "")
                return x
            self.kho.cap_nhat(it["ma"], _fn)
            self.nhat_ky("da_len", it["ma"], {"link": tt.get("link")})
            dem["da_len"] += 1
        for it in self.kho.ds(trang_thai="da_dang"):
            dem["binh_luan"] += await self._binh_luan_link(it, cfg)
            dem["so_lieu"] += await self._chup_so_lieu(it, now)
        return dem

    async def _binh_luan_link(self, it: dict, cfg: dict) -> int:
        sp = dna.san_pham(cfg, it.get("san_pham") or "")
        if (not sp or not sp.get("binh_luan_link") or not sp.get("link") or it.get("binh_luan_id")
                or str(it.get("trang") or "") not in sp.get("trang", [])
                or int(it.get("binh_luan_lan_thu") or 0) >= LAN_THU_BINH_LUAN):
            return 0
        obj = it.get("fb_post_id") or it.get("fb_photo_id")
        if not obj:
            return 0
        chu = (sp.get("cau_binh_luan") + " " if sp.get("cau_binh_luan") else "") + lich.gan_utm(sp["link"], it["ma"])
        kq = await self.fb.binh_luan(it.get("fb_trang_id") or "", obj, chu)

        def _fn(x):
            if kq.get("loi"):
                x["binh_luan_lan_thu"] = int(x.get("binh_luan_lan_thu") or 0) + 1
                x["binh_luan_loi"] = kq["loi"][:300]
                ghi_lich_su(x, "binh_luan_loi", "friday", kq["loi"])
            else:
                x.update({"binh_luan_id": kq.get("id") or "da-gui", "binh_luan_chu": chu, "binh_luan_loi": ""})
                ghi_lich_su(x, "binh_luan_link", "friday", chu)
            return x
        self.kho.cap_nhat(it["ma"], _fn)
        self.nhat_ky("binh_luan", it["ma"], {"loi": kq.get("loi", ""), "chu": chu})
        return 0 if kq.get("loi") else 1

    async def _chup_so_lieu(self, it: dict, now) -> int:
        gio_len = lich.doc_iso(it.get("gio_len") or it.get("gio_dang"))
        post = it.get("fb_post_id")
        if not gio_len or not post:
            return 0
        can = lich.moc_den_han(gio_len, it.get("so_lieu") or {}, now)
        if not can:
            return 0
        sl = await self.fb.so_lieu(it.get("fb_trang_id") or "", post)
        if sl.get("loi") and not any(k in sl for k in ("cam_xuc", "tiep_can")):
            return 0
        sl = {k: v for k, v in sl.items() if k != "loi"}
        sl["luc"] = lich.iso(now)

        def _fn(x):
            d = dict(x.get("so_lieu") or {})
            for moc in can:
                d[moc] = sl
            x["so_lieu"] = d
            return x
        self.kho.cap_nhat(it["ma"], _fn)
        return len(can)


def _chuan_cham(c) -> dict:
    """Kết quả chấm của AI theo skill cham-diem-noi-dung. Sai khuôn thì coi như CHƯA chấm."""
    if isinstance(c, str):
        try:
            c = json.loads(c)
        except ValueError:
            return {}
    if not isinstance(c, dict):
        return {}
    out = {"pass": c.get("pass") is True}
    try:
        out["diem"] = max(0.0, min(100.0, float(c.get("diem"))))
    except (TypeError, ValueError):
        out["pass"] = False
        out["diem"] = None
    ct = []
    for x in c.get("chi_tiet") or []:
        if isinstance(x, dict):
            ct.append({"muc": str(x.get("muc") or "")[:80], "diem": x.get("diem"), "toi_da": x.get("toi_da"),
                       "ly_do": str(x.get("ly_do") or "")[:300]})
    out["chi_tiet"] = ct[:20]
    out["ly_do"] = str(c.get("ly_do") or "")[:600]
    out["rubric"] = str(c.get("rubric") or "")[:20]
    return out


def _kiem_ly_do(nhom: str, ly_do: str) -> tuple:
    nhom = str(nhom or "").strip()
    ly_do = str(ly_do or "").strip()
    if nhom not in NHOM_LY_DO:
        raise LoiKho("chọn nhóm lý do: " + ", ".join(NHOM_LY_DO))
    if len(ly_do) < 3:
        raise LoiKho("ghi lý do cụ thể để lần sau Friday viết đúng hơn")
    return nhom, ly_do[:600]


def _ngay(s):
    from datetime import date
    try:
        return date.fromisoformat(str(s).strip()[:10])
    except (TypeError, ValueError):
        return None


def _tom_tat(it: dict) -> dict:
    return {k: it.get(k) for k in ("ma", "trang", "trang_thai", "gio_dang", "duyet_boi", "fb_post_id",
                                   "fb_photo_id", "loi_dang", "ly_do", "nhom_ly_do") if k in it}
