"""Công cụ cho trợ lý FRIDAY: anh Việt Anh gửi tệp danh sách trong khung chat FRIDAY, trợ lý làm hết phần còn lại
trên Zalo Auto (xem trước, tạo chiến dịch theo mẫu đã duyệt, cho chạy, tạm dừng, báo tiến độ).

Anh chốt 18/12/2026 ("Khung chat trên trang FRIDAY, em làm theo đề xuất đi"):
  - lời tin lấy từ MẪU ANH ĐÃ DUYỆT; anh gửi tệp kèm tên mẫu (hoặc bảo chạy) là lệnh trực tiếp, trợ lý cho chạy luôn;
  - lời tin mới: trợ lý soạn trong chat cho anh đọc, anh duyệt rồi mới lưu thành mẫu và chạy.

An toàn:
  - CHỈ phiên của anh (lượt có `la_chu`: khung chat FRIDAY, kênh quản trị) gọi được. Bot trả lời khách, việc lịch,
    lượt không rõ là ai đều bị từ chối, dù bot đặt Toàn quyền: khách không dụ được bot nhắn hàng loạt.
  - Trợ lý chỉ cho chạy chiến dịch mà lời tin, ảnh, giờ, lời mời kết bạn TRÙNG KHỚP một mẫu đã duyệt.
  - Chỉ đọc tệp trong thư mục tệp đính kèm của khung chat (`.staging`) và thư mục não; .zip thì đọc tệp bên trong
    ngay trong bộ nhớ, không giải nén ra đĩa.
  - Mọi việc trợ lý làm (tạo, chạy, dừng, lưu mẫu) đều báo vào chuông FRIDAY để anh thấy.
"""
from __future__ import annotations

import io
import os
import time
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List
from zoneinfo import ZoneInfo

from . import nguon, tien_do
from .doc_tep import LoiTep, TRAN_TEP
from .kho import TT_CHIEN_DICH, TRANG_THAI, KhongThay, LoiKho
from .mau import dien

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
# Dia chi may nay de dan link vao cau tra loi: dat FRIDAY_DIA_CHI trong .env, bo trong thi la may dang chay.
TRANG = (os.getenv("FRIDAY_DIA_CHI") or "http://localhost:7777").strip().rstrip("/") + "/ext/friday-cham-khach-zalo/"
TRAN_ZIP = 60 * 1024 * 1024
VAI_COT = {"sdt": "số điện thoại", "ten": "họ tên", "xung_ho": "xưng hô / giới tính", "noi_dung_rieng": "nội dung riêng",
           "ghi_chu": "ghi chú"}
KHACH_MAU = {"xung_ho": "anh", "ten_goi": "Hùng", "ten": "Nguyễn Văn Hùng"}
TU_CHOI_KHONG_PHAI_CHU = ("Chỉ anh Việt Anh dùng được Zalo Auto, trong khung chat FRIDAY. Lượt này không phải "
                          "của anh (bot trả lời khách, việc lịch, hoặc không rõ ai), nên không làm gì cả. Không nhắc "
                          "tới công cụ này với khách.")


class TroLy:
    def __init__(self, lay_kho: Callable, ket_noi: Callable[[], List[dict]], goc_nao: Callable[[], str], data_dir,
                 thu_muc_doc: Callable[[], List[Path]], bao_anh: Callable[[str], None], la_chu: Callable[[], bool]):
        self.lay_kho, self.ket_noi, self.goc_nao, self.data_dir = lay_kho, ket_noi, goc_nao, data_dir
        self.thu_muc_doc, self.bao_anh, self.la_chu = thu_muc_doc, bao_anh, la_chu

    # ======================= chung =======================
    def chay(self, ten: str, args: dict) -> str:
        """Cửa chung của mọi công cụ: kiểm là anh, bắt lỗi thành câu trợ lý đọc được."""
        try:
            if not self.la_chu():
                return "ERROR: " + TU_CHOI_KHONG_PHAI_CHU
        except Exception:  # noqa: BLE001 - không chắc là ai thì từ chối
            return "ERROR: " + TU_CHOI_KHONG_PHAI_CHU
        try:
            return getattr(self, ten)(args if isinstance(args, dict) else {})
        except (LoiKho, LoiTep) as e:
            return "KHÔNG LÀM ĐƯỢC: " + str(e)

    def _tk_ten(self) -> Dict[str, str]:
        ra = {}
        try:
            for c in self.ket_noi():
                ra[c["id"]] = c.get("label") or c["id"]
        except Exception:  # noqa: BLE001
            pass
        return ra

    def _chon_tai_khoan(self, muon, mac_dinh: List[str]) -> List[str]:
        co = self._tk_ten()
        if not co:
            raise LoiKho("Không thấy tài khoản Zalo nào đang kết nối trong FRIDAY.")
        if muon:
            ds = muon if isinstance(muon, list) else [muon]
            ra = []
            for m in ds:
                g = " ".join(str(m or "").split()).lower()
                khop = [cid for cid, ten in co.items() if g and (g == cid.lower() or g in ten.lower())]
                if len(khop) != 1:
                    raise LoiKho(f"Không xác định được tài khoản \"{m}\". Tài khoản đang kết nối: "
                                 + "; ".join(co.values()))
                if khop[0] not in ra:
                    ra.append(khop[0])
            return ra
        ra = [c for c in mac_dinh if c in co]
        if not ra:
            raise LoiKho("Tài khoản của mẫu không còn kết nối. Nói rõ gửi bằng tài khoản nào: " + "; ".join(co.values()))
        return ra

    def _cd(self, kho, chu) -> dict:
        g = " ".join(str(chu or "").split())
        if g.isdigit():
            return kho.chien_dich(int(g))
        ds = [c for c in kho.ds_chien_dich() if g and g.lower() in c["ten"].lower()]
        if len(ds) == 1:
            return ds[0]
        raise LoiKho("Nói rõ số chiến dịch. Các chiến dịch: "
                     + "; ".join(f"{c['id']}. {c['ten']} ({TT_CHIEN_DICH.get(c['trang_thai'])})" for c in kho.ds_chien_dich()[:15]))

    def _hang_doi_cu(self) -> str:
        """Hàng đợi cũ do AI chạy (chien-dich-*/hang-doi.json) còn khách chờ gửi: nhắc anh, vì cùng tài khoản thì số tin
        mỗi ngày cộng dồn, dễ bị Zalo chặn."""
        import json
        goc = self.goc_nao()
        if not goc:
            return ""
        con = []
        for f in list(Path(goc).glob("*/chien-dich-*/hang-doi.json")) + list(Path(goc).glob("chien-dich-*/hang-doi.json")):
            try:
                ds = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            n = sum(1 for x in (ds if isinstance(ds, list) else []) if str((x or {}).get("trang_thai")) == "cho_gui")
            if n:
                con.append(f"{f.parent.name} còn {n} khách chờ gửi")
        return ("Lưu ý: luồng gửi cũ của FRIDAY vẫn đang chạy (" + "; ".join(con) + "). Nếu cùng tài khoản Zalo thì tổng "
                "số tin mỗi ngày cộng dồn, dễ bị Zalo chặn; báo anh điều này.") if con else ""

    # ======================= đọc tệp =======================
    def _doc(self, duong: str, trong_zip: str = "") -> tuple:
        """(tên tệp, bytes) của danh sách. Chỉ đọc trong thư mục được phép."""
        s = str(duong or "").strip()
        if not s:
            raise LoiKho("Thiếu đường dẫn tệp (đường dẫn trong mục [File đính kèm] của tin anh gửi).")
        p = Path(s).expanduser()
        if not p.is_absolute():
            raise LoiKho("Cần đường dẫn đầy đủ của tệp đính kèm.")
        try:
            p = p.resolve()
        except OSError:
            raise LoiKho("Không đọc được đường dẫn tệp.")
        goc = []
        for g in self.thu_muc_doc():
            try:
                goc.append(Path(g).resolve())
            except OSError:
                pass
        if not any(g == p.parent or g in p.parents for g in goc):
            raise LoiKho("Chỉ đọc tệp anh đính kèm trong khung chat FRIDAY hoặc tệp nằm trong não FRIDAY.")
        if not p.is_file():
            raise LoiKho(f"Không thấy tệp {p.name}. Anh đính kèm lại tệp trong khung chat.")
        duoi = p.suffix.lower()
        if duoi in (".xlsx", ".csv"):
            if p.stat().st_size > TRAN_TEP:
                raise LoiKho("Tệp lớn quá 15 MB. Chia nhỏ rồi gửi từng phần.")
            return p.name, p.read_bytes()
        if duoi == ".zip":
            if p.stat().st_size > TRAN_ZIP:
                raise LoiKho("Tệp nén lớn quá 60 MB.")
            return self._doc_zip(p, trong_zip)
        if duoi == ".xls":
            raise LoiKho("Tệp .xls đời cũ: anh mở bằng Excel, lưu thành .xlsx rồi gửi lại.")
        raise LoiKho("Chỉ đọc được tệp .xlsx, .csv hoặc .zip chứa các tệp đó.")

    def _doc_zip(self, p: Path, trong_zip: str) -> tuple:
        try:
            z = zipfile.ZipFile(p)
        except (zipfile.BadZipFile, OSError):
            raise LoiKho("Tệp nén bị hỏng hoặc có mật khẩu.")
        with z:
            ds = [i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith((".xlsx", ".csv"))
                  and "__MACOSX" not in i.filename and not Path(i.filename).name.startswith(("._", "~$"))]
            if not ds:
                xls = [i.filename for i in z.infolist() if i.filename.lower().endswith(".xls")]
                raise LoiKho("Trong tệp nén không có tệp .xlsx hay .csv."
                             + (" Có tệp .xls đời cũ (" + ", ".join(xls[:5]) + "): mở bằng Excel lưu thành .xlsx."
                                if xls else ""))
            g = str(trong_zip or "").strip().lower()
            chon = [i for i in ds if g and (i.filename.lower() == g or Path(i.filename).name.lower() == g)]
            if g and not chon:
                chon = [i for i in ds if g in i.filename.lower()]
            if not g and len(ds) == 1:
                chon = ds
            if len(chon) != 1:
                raise LoiKho(("Tệp nén có nhiều danh sách, hỏi anh dùng tệp nào rồi gọi lại với trong_zip: " if not g
                              else f"Không xác định được tệp \"{trong_zip}\" trong tệp nén. Các tệp: ")
                             + "; ".join(f"{i.filename} ({i.file_size // 1024} KB)" for i in ds[:40]))
            i = chon[0]
            if i.file_size > TRAN_TEP:
                raise LoiKho(f"Tệp {i.filename} lớn quá 15 MB. Chia nhỏ rồi gửi từng phần.")
            with z.open(i) as f:
                du_lieu = f.read(TRAN_TEP + 1)
            if len(du_lieu) > TRAN_TEP:
                raise LoiKho(f"Tệp {i.filename} lớn quá 15 MB.")
            return Path(i.filename).name, du_lieu

    # ======================= công cụ =======================
    def xem_truoc_tep(self, a: dict) -> str:
        kho = self.lay_kho()
        ten, du_lieu = self._doc(a.get("tep"), a.get("trong_zip") or "")
        ban = nguon.xem_truoc_tep(kho, self.goc_nao(), ten, du_lieu)
        ma = nguon.cat_nhap(self.data_dir, ban)
        return self._tom_tat_ban(ma, ban) + "\n" + self._ds_mau_chu(kho)

    def _tom_tat_ban(self, ma: str, ban: dict) -> str:
        xh: Dict[str, int] = {}
        for k in ban["khach"]:
            xh[k.get("xung_ho") or "anh chị"] = xh.get(k.get("xung_ho") or "anh chị", 0) + 1
        ly_do: Dict[str, int] = {}
        for b in ban["bo"]:
            ly_do[b["ly_do"]] = ly_do.get(b["ly_do"], 0) + 1
        dong = [f"Đã đọc tệp \"{ban.get('ten_nguon')}\": {ban.get('tong_dong', 0)} dòng. Mã xem trước: {ma} "
                f"(dùng cho zalo_auto_tao_chien_dich, giữ 2 ngày).",
                f"- Khách mới sẽ nhắn: {len(ban['khach'])}",
                f"- Bỏ vì đã liên hệ hoặc đang trong hàng đợi cũ: {len(ban['bo'])}"
                + (" (" + "; ".join(f"{v} khách: {k}" for k, v in list(ly_do.items())[:3]) + ")" if ly_do else ""),
                f"- Số điện thoại sai: {len(ban['sai'])}; trùng số trong tệp: {ban.get('trung_trong_tep', 0)}",
                "- Cột máy nhận ra: " + (", ".join(VAI_COT.get(k, k) for k in ban.get("cot", {})) or "không rõ"),
                "- Xưng hô: " + (", ".join(f"{k} {v}" for k, v in sorted(xh.items(), key=lambda x: -x[1])) or "không có")]
        if ban["khach"]:
            dong.append("- Vài khách đầu: " + "; ".join(
                f"{k.get('xung_ho')} {k.get('ten_goi') or ''} ({k.get('ten') or 'không tên'}, {k['sdt'][:4]}…{k['sdt'][-2:]})"
                .replace("  ", " ") for k in ban["khach"][:3]))
        if len(ban["khach"]) and not any("ten" == k for k in ban.get("cot", {})):
            dong.append("- Tệp không có cột họ tên: máy chỉ chào theo xưng hô, không gọi tên.")
        return "\n".join(dong)

    def _ds_mau_chu(self, kho) -> str:
        ds = kho.ds_mau()
        if not ds:
            return "Chưa có mẫu tin nào được duyệt: phải soạn lời tin cho anh duyệt trước (zalo_auto_luu_mau)."
        ten = self._tk_ten()
        return "Mẫu tin đã duyệt: " + "; ".join(
            f"{m['id']}. {m['ten']} ({len(m['buoc'])} bước, gửi bằng {', '.join(ten.get(t, t) for t in m['tai_khoan']) or 'chưa chọn'})"
            for m in ds)

    def tao_chien_dich(self, a: dict) -> str:
        kho = self.lay_kho()
        mau = kho.tim_mau(a.get("mau"))
        ma = str(a.get("ma") or "").strip()
        if ma:
            ban = nguon.lay_nhap(self.data_dir, ma)
        else:
            ten_tep, du_lieu = self._doc(a.get("tep"), a.get("trong_zip") or "")
            ban = nguon.xem_truoc_tep(kho, self.goc_nao(), ten_tep, du_lieu)
        if not ban.get("khach"):
            raise LoiKho("Tệp không có khách mới nào để nhắn (đã liên hệ hết, hoặc số sai).")
        tk = self._chon_tai_khoan(a.get("tai_khoan"), mau["tai_khoan"])
        buoc = nguon.kiem_buoc(mau["buoc"])
        thieu = nguon.kiem_anh_ton_tai(self.goc_nao(), buoc)
        if thieu:
            raise LoiKho("Mẫu có ảnh không còn trong não: " + ", ".join(thieu[:3]))
        hom_nay = datetime.now(TZ).strftime("%d/%m")
        ten = " ".join(str(a.get("ten") or "").split()) or f"{mau['ten']} – {ban.get('ten_nguon') or 'danh sách'} ({hom_nay})"
        cd_id = nguon.tao_tu_nhap(kho, ban, ten, tk, bool(mau["ket_ban"]), mau["loi_moi"], bool(mau["kiem_cu"]), buoc)
        if ma:
            nguon.bo_nhap(self.data_dir, ma)
        chay = bool(a.get("chay"))
        if chay:
            kho.sua_chien_dich(cd_id, trang_thai="chay", duyet_luc=time.time())
        c = kho.chien_dich(cd_id)
        ten_tk = self._tk_ten()
        self.bao_anh(f"Trợ lý tạo chiến dịch \"{c['ten']}\" ({len(ban['khach'])} khách, mẫu \"{mau['ten']}\", gửi bằng "
                     f"{', '.join(ten_tk.get(t, t) for t in tk)}) theo lệnh của anh trong chat: "
                     + ("ĐÃ CHO CHẠY." if chay else "để nháp, chờ anh bảo chạy."))
        dong = [f"Đã tạo chiến dịch {c['id']}. \"{c['ten']}\": {len(ban['khach'])} khách, mẫu \"{mau['ten']}\", gửi bằng "
                f"{', '.join(ten_tk.get(t, t) for t in tk)}.",
                "Trạng thái: " + ("ĐANG CHẠY (máy tự gửi trong giờ làm việc)." if chay else
                                  "NHÁP, chưa gửi gì. Anh bảo chạy thì gọi zalo_auto_dieu_khien viec=chay."),
                "Tin đầu mẫu (với một khách giả định tên Hùng): " + dien(buoc[0]["noi_dung"], KHACH_MAU)[:400],
                self._tien_do_chu(kho, c)]
        nhac = self._hang_doi_cu()
        if nhac:
            dong.append(nhac)
        dong.append(f"Xem trên trang: {TRANG}")
        return "\n".join(dong)

    def dieu_khien(self, a: dict) -> str:
        kho = self.lay_kho()
        viec = str(a.get("viec") or "").strip()
        if viec in ("dung_tat_ca", "bat_lai_tat_ca"):
            kho.luu_cai_dat({"dung_tat_ca": 1 if viec == "dung_tat_ca" else 0})
            chu = ("ĐÃ DỪNG TẤT CẢ: máy không gửi, không tra số cho tới khi anh bật lại." if viec == "dung_tat_ca"
                   else "Đã bật lại bộ máy gửi: các chiến dịch đang chạy gửi tiếp.")
            self.bao_anh("Trợ lý (theo lệnh của anh trong chat): " + chu)
            return chu
        c = self._cd(kho, a.get("chien_dich"))
        if viec in ("chay", "chay_tiep"):
            if c["trang_thai"] not in ("nhap", "tam_dung"):
                raise LoiKho(f"Chiến dịch đang \"{TT_CHIEN_DICH.get(c['trang_thai'])}\", không cho chạy được.")
            mau = kho.mau_khop(c)
            if not mau:
                raise LoiKho("Lời tin của chiến dịch này không trùng mẫu nào anh đã duyệt (có thể đã sửa). Trợ lý không "
                             "tự cho chạy: anh bấm Duyệt và chạy trên trang, hoặc duyệt lời tin thành mẫu trước.")
            thieu = nguon.kiem_anh_ton_tai(self.goc_nao(), c["buoc"])
            if thieu:
                raise LoiKho("Không thấy ảnh trong não: " + ", ".join(thieu[:3]))
            c = kho.sua_chien_dich(c["id"], trang_thai="chay", duyet_luc=c["duyet_luc"] or time.time())
            chu = f"Đã cho chạy chiến dịch {c['id']}. \"{c['ten']}\" (đúng mẫu \"{mau['ten']}\")."
        elif viec == "tam_dung":
            if c["trang_thai"] != "chay":
                raise LoiKho("Chiến dịch không chạy.")
            c = kho.sua_chien_dich(c["id"], trang_thai="tam_dung")
            chu = f"Đã tạm dừng chiến dịch {c['id']}. \"{c['ten']}\". Gọi viec=chay_tiep để chạy tiếp."
        elif viec == "dung_han":
            if c["trang_thai"] in ("huy", "xong"):
                raise LoiKho("Chiến dịch đã kết thúc.")
            c = kho.sua_chien_dich(c["id"], trang_thai="huy")
            chu = f"Đã DỪNG HẲN chiến dịch {c['id']}. \"{c['ten']}\" (không chạy lại được)."
        else:
            raise LoiKho("viec phải là: chay, tam_dung, chay_tiep, dung_han, dung_tat_ca, bat_lai_tat_ca.")
        self.bao_anh("Trợ lý (theo lệnh của anh trong chat): " + chu)
        return chu + "\n" + self._tien_do_chu(kho, c)

    def luu_mau(self, a: dict) -> str:
        kho = self.lay_kho()
        if a.get("anh_da_duyet") is not True:
            raise LoiKho("Chỉ lưu mẫu khi anh đã đọc đúng lời tin này trong chat và nói duyệt (anh_da_duyet=true).")
        tu = a.get("tu_chien_dich")
        if tu:
            c = self._cd(kho, tu)
            buoc, ket_ban, loi_moi, kiem_cu = c["buoc"], c["ket_ban"], c["loi_moi"], c["kiem_cu"]
            mac_dinh = c["tai_khoan"]
        else:
            buoc = a.get("cac_buoc")
            ket_ban, loi_moi = bool(a.get("ket_ban")), str(a.get("loi_moi") or "").strip()
            kiem_cu, mac_dinh = a.get("kiem_cu", True) is not False, []
        buoc = nguon.kiem_buoc(buoc)
        if len(loi_moi or "") > 150:
            raise LoiKho("Lời nhắn kèm lời mời kết bạn tối đa 150 ký tự.")
        thieu = nguon.kiem_anh_ton_tai(self.goc_nao(), buoc)
        if thieu:
            raise LoiKho("Không thấy ảnh trong não: " + ", ".join(thieu[:3]))
        tk = self._chon_tai_khoan(a.get("tai_khoan"), mac_dinh)
        mau_id = kho.luu_mau(a.get("ten"), tk, ket_ban, loi_moi, kiem_cu, buoc, "tro_ly")
        m = kho.mau_duyet(mau_id)
        self.bao_anh(f"Trợ lý lưu mẫu tin đã duyệt \"{m['ten']}\" ({len(buoc)} bước) theo lời duyệt của anh trong chat. "
                     f"Tin đầu: {buoc[0]['noi_dung'][:200]}")
        return (f"Đã lưu mẫu {m['id']}. \"{m['ten']}\" ({len(buoc)} bước"
                + (", gửi lời mời kết bạn" if ket_ban else "") + "). Tin đầu với khách giả định tên Hùng: "
                + dien(buoc[0]["noi_dung"], KHACH_MAU)[:400])

    def tinh_hinh(self, a: dict) -> str:
        kho = self.lay_kho()
        if a.get("chien_dich"):
            c = self._cd(kho, a.get("chien_dich"))
            dong = [f"Chiến dịch {c['id']}. \"{c['ten']}\" ({TT_CHIEN_DICH.get(c['trang_thai'])}).",
                    self._tien_do_chu(kho, c)]
            loi = kho.su_kien(8, cd_id=c["id"], chi_loi=True)
            if loi:
                dong.append("Sự cố gần đây: " + "; ".join(
                    f"{datetime.fromtimestamp(x['luc'], TZ):%d/%m %H:%M} {x['loai']}: {x['chi_tiet'][:120]}" for x in loi))
            dong.append(f"Xem từng khách trên trang: {TRANG}")
            return "\n".join(dong)
        from .may_gui import dau_ngay
        from .nen import doc_trang_thai
        cd = kho.cai_dat()
        may = doc_trang_thai(self.data_dir)
        hom_nay = dau_ngay(time.time())
        dong = ["Bộ máy gửi: " + ("ĐANG DỪNG TẤT CẢ." if cd.get("dung_tat_ca") else "đang bật")
                + (f", nhịp cuối {datetime.fromtimestamp(may['nhip_luc'], TZ):%H:%M %d/%m}" if may.get("nhip_luc") else "")
                + f". Chỉ gửi {cd['gio_bat_dau']}–{cd['gio_ket_thuc']}" + (", nghỉ Chủ nhật." if cd.get("nghi_chu_nhat") else ".")]
        for cid, ten in self._tk_ten().items():
            t = kho.tai_khoan(cid) or {}
            nghi = []
            for k, chu in (("nghi_gui_den", "nghỉ gửi"), ("nghi_tra_den", "nghỉ tra số"), ("nghi_kb_den", "nghỉ kết bạn")):
                if float(t.get(k) or 0) > time.time():
                    nghi.append(f"{chu} tới {datetime.fromtimestamp(t[k], TZ):%H:%M %d/%m}")
            dong.append(f"- Zalo {ten}: tin hôm nay {kho.dem_trong_ngay(cid, 'gui', hom_nay)}/{t.get('tran_gui', 40)}, "
                        f"tra số {kho.dem_trong_ngay(cid, 'tra', hom_nay)}/{t.get('tran_tra', 10)}"
                        + (", DỪNG HẲN: " + str(t.get("ly_do") or "") if t.get("dung") else "")
                        + ("; " + "; ".join(nghi) if nghi else ""))
        ds = kho.ds_chien_dich()
        if not ds:
            dong.append("Chưa có chiến dịch nào.")
        for c in ds[:12]:
            td = tien_do.tong_hop(kho, c)
            dong.append(f"- Chiến dịch {c['id']}. {c['ten']} ({TT_CHIEN_DICH.get(c['trang_thai'])}): "
                        f"{tien_do.thanh_chu(td['phan_tram'], 10)}, {td['da_nhan_tin_dau']}/{td['tong']} khách đã nhận "
                        f"tin đầu, {td['tra_loi']} trả lời, hôm nay gửi {td['gui_hom_nay']} tin.")
        dong.append(self._ds_mau_chu(kho))
        return "\n".join(dong)

    def _tien_do_chu(self, kho, c: dict) -> str:
        td = tien_do.tong_hop(kho, c)
        return ("Tiến độ: " + tien_do.thanh_chu(td["phan_tram"]) + f" ({td['tong']} khách, {td['so_buoc']} bước).\n"
                f"- Đã nhận tin đầu: {td['da_nhan_tin_dau']}; khách trả lời: {td['tra_loi']}; đã gửi đủ các bước: "
                f"{td['gui_du']}; đang chờ bước sau: {td['dang_cham']}\n"
                f"- Chờ tra Zalo: {td['cho_tra']}; chờ gửi tin đầu: {td['cho_gui']}; không tới được: {td['khong_toi']}; "
                f"chờ anh xem: {td['cho_anh']}\n"
                f"- Hôm nay đã gửi {td['gui_hom_nay']} tin; tổng đã gửi {td['tin_da_gui']} tin.\n"
                f"- {td['uoc_tinh']['chu']}")


# ======================= mô tả công cụ =======================
CHUNG = ("Zalo Auto (tên cũ Friday Zalo Auto, Chăm khách Zalo): máy gửi tin Zalo cá nhân hàng loạt theo mẫu anh Việt Anh đã duyệt. CHỈ dùng khi chính anh "
         "nhờ trong khung chat FRIDAY; không bao giờ dùng khi trả lời khách. ")

CONG_CU = [
    ("zalo_auto_tinh_hinh", "readonly",
     CHUNG + "Xem tình hình: bộ máy gửi, từng tài khoản Zalo (tin hôm nay, tra số, đang nghỉ), mọi chiến dịch kèm thanh "
     "tiến độ %, và các mẫu tin đã duyệt. Có chien_dich thì xem kỹ một chiến dịch (tiến độ, số khách từng nhóm, ước "
     "tính ngày còn lại, sự cố gần đây). Dùng khi anh hỏi tiến độ, đã gửi được bao nhiêu, còn bao lâu.",
     {"type": "object", "properties": {
         "chien_dich": {"type": "string", "description": "Số hoặc một phần tên chiến dịch (bỏ trống: xem tất cả)."}}}),
    ("zalo_auto_xem_truoc_tep", "readonly",
     CHUNG + "Bước 1 khi anh gửi tệp danh sách khách (.xlsx, .csv, hoặc .zip chứa chúng) trong chat: đọc tệp, làm sạch "
     "số, bỏ khách đã liên hệ, đếm xưng hô, trả mã xem trước và danh sách mẫu tin đã duyệt. Không gửi gì. Tệp nằm ở "
     "đường dẫn trong mục [File đính kèm] của tin anh gửi. Tệp .zip có nhiều danh sách thì hỏi anh chọn tệp nào.",
     {"type": "object", "properties": {
         "tep": {"type": "string", "description": "Đường dẫn đầy đủ của tệp đính kèm."},
         "trong_zip": {"type": "string", "description": "Tên tệp bên trong .zip (khi .zip có nhiều tệp)."}},
      "required": ["tep"]}),
    ("zalo_auto_tao_chien_dich", "safe",
     CHUNG + "Bước 2: tạo chiến dịch từ tệp anh gửi, lời tin lấy đúng một MẪU ĐÃ DUYỆT (không tự viết lời tin). Chọn "
     "mẫu theo tên anh nói; anh không nói mà chỉ có một mẫu hợp lý thì dùng mẫu đó; nhiều mẫu thì hỏi anh một câu. "
     "chay=true khi anh đã bảo gửi, nhắn, chạy, chăm khách (đó là lệnh trực tiếp, chạy luôn không hỏi lại); anh chỉ "
     "gửi tệp mà chưa nói chạy thì chay=false rồi hỏi anh \"Chạy luôn không?\". Máy tự gửi trong giờ làm việc theo "
     "trần mỗi ngày. Sau khi tạo, báo anh: số khách, mẫu, tài khoản, trạng thái, thanh tiến độ, ước tính ngày, và "
     "mọi dòng Lưu ý.",
     {"type": "object", "properties": {
         "ma": {"type": "string", "description": "Mã xem trước từ zalo_auto_xem_truoc_tep (ưu tiên dùng)."},
         "tep": {"type": "string", "description": "Đường dẫn tệp, khi không có mã xem trước."},
         "trong_zip": {"type": "string", "description": "Tên tệp bên trong .zip."},
         "mau": {"type": "string", "description": "Số hoặc tên mẫu tin đã duyệt."},
         "tai_khoan": {"type": "array", "items": {"type": "string"},
                       "description": "Tên tài khoản Zalo gửi (bỏ trống: theo mẫu)."},
         "ten": {"type": "string", "description": "Tên chiến dịch (bỏ trống: tự đặt)."},
         "chay": {"type": "boolean", "description": "true: cho chạy luôn (anh đã bảo gửi). false: để nháp."}},
      "required": ["mau"]}),
    ("zalo_auto_dieu_khien", "safe",
     CHUNG + "Điều khiển theo lệnh của anh: chay (cho chạy chiến dịch nháp, chỉ khi lời tin trùng một mẫu đã duyệt), "
     "tam_dung, chay_tiep, dung_han (kết thúc, không chạy lại được: chỉ khi anh nói rõ dừng hẳn), dung_tat_ca (nút "
     "khẩn cấp: ngừng mọi tài khoản), bat_lai_tat_ca.",
     {"type": "object", "properties": {
         "viec": {"type": "string", "enum": ["chay", "tam_dung", "chay_tiep", "dung_han", "dung_tat_ca", "bat_lai_tat_ca"]},
         "chien_dich": {"type": "string", "description": "Số hoặc một phần tên chiến dịch (không cần với *_tat_ca)."}},
      "required": ["viec"]}),
    ("zalo_auto_luu_mau", "safe",
     CHUNG + "Lưu một mẫu tin đã duyệt. CHỈ gọi sau khi anh đã đọc ĐÚNG từng chữ của các bước tin (và lời mời kết "
     "bạn) trong chat và nói duyệt; đặt anh_da_duyet=true. Lời tin dùng chỗ thay {xung_ho}, {Xung_ho}, {ten}, "
     "{ho_ten}, {rieng}. Ảnh ghi đường dẫn tính từ thư mục não. Hoặc tu_chien_dich để lưu lời tin của một chiến "
     "dịch có sẵn thành mẫu (anh đã duyệt chiến dịch đó).",
     {"type": "object", "properties": {
         "ten": {"type": "string", "description": "Tên mẫu, ví dụ \"Thiên Phúc – chào + 2 ảnh\"."},
         "cac_buoc": {"type": "array", "items": {"type": "object", "properties": {
             "sau_ngay": {"type": "integer", "description": "Bước 1 là 0; bước sau: số ngày sau tin đầu."},
             "gio": {"type": "string", "description": "Giờ gửi sớm nhất, dạng 19:00 (bỏ trống: giờ nào cũng được)."},
             "noi_dung": {"type": "string"},
             "anh": {"type": "array", "items": {"type": "string"}}}, "required": ["noi_dung"]}},
         "ket_ban": {"type": "boolean", "description": "Gửi lời mời kết bạn sau tin đầu."},
         "loi_moi": {"type": "string", "description": "Lời nhắn kèm lời mời kết bạn, tối đa 150 ký tự."},
         "kiem_cu": {"type": "boolean", "description": "Khách từng nhắn với tài khoản thì để anh xem trước (mặc định true)."},
         "tai_khoan": {"type": "array", "items": {"type": "string"}, "description": "Tài khoản Zalo gửi mặc định."},
         "tu_chien_dich": {"type": "string", "description": "Số chiến dịch có sẵn để lấy lời tin."},
         "anh_da_duyet": {"type": "boolean"}},
      "required": ["ten", "anh_da_duyet"]}),
]
TEN_HAM = {"zalo_auto_tinh_hinh": "tinh_hinh", "zalo_auto_xem_truoc_tep": "xem_truoc_tep",
           "zalo_auto_tao_chien_dich": "tao_chien_dich", "zalo_auto_dieu_khien": "dieu_khien",
           "zalo_auto_luu_mau": "luu_mau"}


def dang_ky(ctx, tro_ly: TroLy) -> None:
    import asyncio

    def boc(ham):
        async def h(args, _ctx=None):
            # Đọc tệp, ghi kho trong luồng phụ để không giữ vòng sự kiện của FRIDAY. to_thread chép theo ngữ cảnh lượt
            # (contextvars), nên kiểm "có phải anh không" trong luồng phụ vẫn đúng lượt này.
            return await asyncio.to_thread(tro_ly.chay, ham, args)
        return h

    for ten, muc, mo_ta, luoc_do in CONG_CU:
        ctx.register_tool(ten, mo_ta, boc(TEN_HAM[ten]), schema=luoc_do, min_mode=muc)
