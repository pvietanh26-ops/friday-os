import unittest

from tests._nap import nap

dem = nap("dem")
import quota_scheduler  # noqa: E402  (sau _nap: server/ đã ở sys.path, JAVIS_STATE_DIR tạm)
import usage_store  # noqa: E402


class TestDem(unittest.TestCase):
    def setUp(self):
        quota_scheduler.reset()
        self.nhan = []

    def tearDown(self):
        dem.go_dem()
        quota_scheduler.reset()

    def ghi(self, token, luc):
        self.nhan.append(token)

    def test_dem_sau_record(self):
        dem.cai_dem(self.ghi)
        usage_store.record("cli", "opus", 1000, 50)
        self.assertEqual(self.nhan, [1050])

    def test_cai_hai_lan_khong_dem_hai_lan(self):
        nhan1 = []
        dem.cai_dem(lambda t, l: nhan1.append(t))
        dem.cai_dem(self.ghi)
        quota_scheduler.observe("p", "m", 10)
        self.assertEqual((nhan1, self.nhan), ([], [10]))

    def test_ghi_loi_khong_lam_hong_observe(self):
        def hong(t, l):
            raise RuntimeError("hỏng")
        dem.cai_dem(hong)
        quota_scheduler.observe("p", "m", 10)
        self.assertEqual(quota_scheduler.used("p", "m"), 10)

    def test_snapshot_chi_dem_phan_tang(self):
        dem.cai_dem(self.ghi)
        quota_scheduler.observe_snapshot("cli", "opus", "obs-1", [(1.0, 100)])
        quota_scheduler.observe_snapshot("cli", "opus", "obs-1", [(1.0, 100), (2.0, 30)])
        quota_scheduler.observe_snapshot("cli", "opus", "obs-1", [(1.0, 100), (2.0, 30)])
        self.assertEqual(self.nhan, [100, 30])

    def test_go_dem_tra_ham_goc(self):
        goc = quota_scheduler.observe
        dem.cai_dem(self.ghi)
        self.assertIsNot(quota_scheduler.observe, goc)
        dem.go_dem()
        self.assertIs(quota_scheduler.observe, goc)


if __name__ == "__main__":
    unittest.main()
