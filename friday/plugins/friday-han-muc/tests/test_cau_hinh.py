import json
import os
import socket
import tempfile
import unittest
from pathlib import Path

from tests._nap import nap

cau_hinh = nap("cau_hinh")


def _tep(noi_dung):
    d = Path(tempfile.mkdtemp(prefix="fhm-ch-"))
    p = d / "friday-han-muc.json"
    p.write_text(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung), encoding="utf-8")
    return str(p)


class TestCauHinh(unittest.TestCase):
    def test_duong_mac_dinh_va_bien_moi_truong(self):
        cu = os.environ.pop("FRIDAY_HAN_MUC_CAU_HINH", None)
        try:
            self.assertEqual(cau_hinh.duong_cau_hinh(), "/etc/friday-han-muc.json")
            os.environ["FRIDAY_HAN_MUC_CAU_HINH"] = "/tmp/x.json"
            self.assertEqual(cau_hinh.duong_cau_hinh(), "/tmp/x.json")
        finally:
            os.environ.pop("FRIDAY_HAN_MUC_CAU_HINH", None)
            if cu is not None:
                os.environ["FRIDAY_HAN_MUC_CAU_HINH"] = cu

    def test_khong_co_tep_la_chu(self):
        self.assertEqual(cau_hinh.doc_cau_hinh("/khong/co/tep.json"), {"vai": "chu"})

    def test_tep_dung_la_nhan_vien(self):
        ch = cau_hinh.doc_cau_hinh(_tep({"vai": "nhan_vien", "may_chu": "https://chu.example.com/",
                                         "ma_noi": "abc"}))
        self.assertEqual(ch["vai"], "nhan_vien")
        self.assertEqual(ch["may_chu"], "https://chu.example.com")
        self.assertEqual(ch["ma_noi"], "abc")
        self.assertEqual(ch["dia_chi"], socket.gethostname())

    def test_tep_co_dia_chi(self):
        ch = cau_hinh.doc_cau_hinh(_tep({"vai": "nhan_vien", "may_chu": "http://127.0.0.1:8123",
                                         "ma_noi": "abc", "dia_chi": "lan.example.com"}))
        self.assertEqual((ch["vai"], ch["dia_chi"]), ("nhan_vien", "lan.example.com"))

    def test_tep_hong_la_nhan_vien_loi(self):
        for nd in ("{khong phai json",
                   {"vai": "nhan_vien", "may_chu": "https://x"},
                   {"vai": "nhan_vien", "may_chu": "ftp://x", "ma_noi": "a"},
                   {"vai": "nhan_vien", "may_chu": "http://10.0.0.1", "ma_noi": "a"},
                   {"vai": "khac", "may_chu": "https://x", "ma_noi": "a"}):
            ch = cau_hinh.doc_cau_hinh(_tep(nd))
            self.assertEqual(ch["vai"], "nhan_vien_loi", nd)
            self.assertTrue(ch["loi"])

    def test_ma_may_on_dinh(self):
        d = Path(tempfile.mkdtemp(prefix="fhm-may-"))
        a = cau_hinh.ma_may(d)
        self.assertTrue(a)
        self.assertEqual(a, cau_hinh.ma_may(d))


if __name__ == "__main__":
    unittest.main()
