import unittest
from pathlib import Path

from tests._tai import BAI_DAT, DNA_MAU, NaoTam, mod

kiem = mod("kiem")
dna = mod("dna")


class TestDna(unittest.TestCase):
    def setUp(self):
        self.nao = NaoTam()

    def tearDown(self):
        self.nao.don()

    def test_doc_cau_hinh(self):
        c = dna.doc(self.nao.goc)
        self.assertEqual(c["_loi"], "")
        self.assertEqual(set(c["trang"]), {"VH", "TM", "GG"})
        self.assertEqual(c["trang"]["TM"]["gio_dang"], "20:15")
        self.assertIn("Golden Goose", c["trang"]["TM"]["khong_nhac"])
        self.assertTrue(dna.san_pham(c, "ban-do-khoi-nghiep")["binh_luan_link"])
        self.assertEqual(dna.san_pham(c, "khong-co"), {})

    def test_thieu_trang_dna(self):
        (self.nao.goc / "wiki" / "DNA và sản phẩm.md").unlink()
        c = dna.doc(self.nao.goc)
        self.assertIn("chưa có trang", c["_loi"])
        self.assertEqual(c["cam_nang"], [])

    def test_yaml_hong(self):
        (self.nao.goc / "wiki" / "DNA và sản phẩm.md").write_text(
            "## Cấu hình máy đọc\n\n```yaml\ncam_nang: [a, b\n```\n", encoding="utf-8")
        self.assertIn("lỗi", dna.doc(self.nao.goc)["_loi"])

    def test_cache_theo_mtime(self):
        a = dna.doc(self.nao.goc)
        p = self.nao.goc / "wiki" / "DNA và sản phẩm.md"
        p.write_text(DNA_MAU.replace("phien_ban: 1", "phien_ban: 2") + "\n", encoding="utf-8")
        self.assertEqual(a["phien_ban"], 1)
        self.assertEqual(dna.doc(self.nao.goc)["phien_ban"], 2)

    def test_trang_dna_that_cua_anh_doc_duoc(self):
        """Đọc (chỉ đọc) trang DNA thật trong não: khối YAML phải hợp lệ."""
        that = Path.home() / "FRIDAY OS" / "brains" / "Brain Default"
        if not (that / dna.DNA_FILE).is_file():
            self.skipTest("không có não thật trên máy này")
        c = dna.doc(that)
        self.assertEqual(c["_loi"], "")
        self.assertEqual(set(c["trang"]), {"VH", "TM", "GG"})
        self.assertIn("1.369.000đ", c["con_so_duoc_phep"])


class TestKiem(unittest.TestCase):
    def setUp(self):
        self.nao = NaoTam()
        self.cfg = dna.doc(self.nao.goc)

    def tearDown(self):
        self.nao.don()

    def ma_loi(self, text, trang="TM"):
        return [(x["ma_loi"], x["muc_do"]) for x in kiem.kiem(text, trang, self.cfg)["loi"]]

    def test_bai_sach(self):
        kq = kiem.kiem(BAI_DAT, "TM", self.cfg)
        self.assertEqual(kq["loi"], [], kq)

    def test_cum_cam_nang_khong_phan_biet_hoa_thuong(self):
        self.assertIn(("cum_cam", "nang"), self.ma_loi(BAI_DAT + "\nHọc xong kiếm ngay, LÀM GIÀU NHANH."))

    def test_cum_nhe(self):
        self.assertIn(("cum_xem_lai", "nhe"), self.ma_loi(BAI_DAT + "\nBùng nổ doanh thu."))

    def test_khong_bat_cum_dinh_lien_chu(self):
        cfg = dict(self.cfg, cam_nang=["giàu nhanh"])
        kq = kiem.kiem(BAI_DAT + "\nGiàu nhanhchóng.", "TM", cfg)
        self.assertEqual([x for x in kq["loi"] if x["ma_loi"] == "cum_cam"], [])

    def test_ten_cam_va_noi_bo(self):
        loi = self.ma_loi(BAI_DAT + "\nAnh Nguyễn Văn Khách bên Phúc Trường Minh kể.")
        self.assertIn(("ten_cam", "nang"), loi)
        self.assertIn(("noi_bo", "nhe"), loi)

    def test_tron_nhan_dien(self):
        self.assertIn(("tron_nhan_dien", "nang"), self.ma_loi(BAI_DAT + "\nGolden Goose cũng làm vậy.", "TM"))
        self.assertIn(("tron_nhan_dien", "nang"), self.ma_loi(BAI_DAT + "\nTheo Trusted Mentor.", "GG"))
        self.assertNotIn(("tron_nhan_dien", "nang"), self.ma_loi(BAI_DAT + "\nGolden Goose chia sẻ.", "GG"))

    def test_so_tien(self):
        self.assertIn(("so_tien", "nang"), self.ma_loi(BAI_DAT + "\nHọc phí chỉ 990.000đ."))
        self.assertNotIn(("so_tien", "nang"), self.ma_loi(BAI_DAT + "\nHọc phí 1.369.000đ."))
        self.assertNotIn(("so_tien", "nang"), self.ma_loi(BAI_DAT + "\nMột ví dụ giả định: công ty bán 500 triệu đồng, thu 320 triệu."))
        self.assertIn(("so_tien", "nang"), self.ma_loi(BAI_DAT + "\nLãi 2 tỷ mỗi năm."))
        self.assertNotIn(("so_tien", "nang"), self.ma_loi(BAI_DAT + "\nĐọc 5 trang sách mỗi ngày."))

    def test_gach_dai_emoji_markdown(self):
        loi = self.ma_loi(BAI_DAT + "\nMột câu — có gạch dài 😀 và **chữ đậm**.")
        for m in ("gach_dai", "emoji", "markdown"):
            self.assertIn((m, "nhe"), loi)

    def test_do_dai_hashtag_link_dong_dau(self):
        cfg = dict(self.cfg, so_tu=[300, 600])
        kq = kiem.kiem("https://x.vn xem ngay\n" + BAI_DAT + " #a #b #c #d", "TM", cfg)
        ma = {x["ma_loi"] for x in kq["loi"]}
        self.assertTrue({"do_dai", "hashtag", "link_dong_dau"} <= ma, ma)

    def test_bai_trong(self):
        kq = kiem.kiem("   ", "TM", self.cfg)
        self.assertEqual(kq["so_nang"], 1)

    def test_loai_khac_khong_kiem_do_dai(self):
        kq = kiem.kiem("Chào anh", "TM", self.cfg, loai="tin-khach")
        self.assertEqual(kq["loi"], [])

    def test_tach_bai_dang(self):
        md = (self.nao.goc / "noi-dung/2026-11-27/TM-20261127.md").read_text(encoding="utf-8")
        t = kiem.tach_bai_dang(md)
        self.assertTrue(t.startswith("Cuối tháng"))
        self.assertNotIn("Không đăng phần này", t)
        self.assertEqual(kiem.tach_bai_dang("# Tiêu đề\nThân bài"), "Thân bài")

    def test_dem_tu(self):
        self.assertEqual(kiem.dem_tu("Một hai ba #tag https://a.b - !"), 3)


if __name__ == "__main__":
    unittest.main()
