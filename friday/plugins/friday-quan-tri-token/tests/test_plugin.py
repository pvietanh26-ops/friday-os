import importlib.util, inspect, json, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
GOC = Path(__file__).resolve().parent.parent
def nap():
    sp = importlib.util.spec_from_file_location("qtt", GOC / "__init__.py", submodule_search_locations=[str(GOC)])
    sys.modules["qtt"] = types.ModuleType("qtt"); sys.modules["qtt"].__path__ = [str(GOC)]
    sp = importlib.util.spec_from_file_location("qtt.plugin", GOC / "plugin.py"); m = importlib.util.module_from_spec(sp)
    sys.modules["qtt.plugin"] = m; sp.loader.exec_module(m); return m
P = nap(); N = P.nguong
def db(tong=50, luot=5, host="a.fridayos.vn", ngay="2026-12-31", mtime=1000, state="ok"):
    return {"ts": 1010, "today": "2026-12-31", "notes": [], "sites": [{"names": [host], "state": state, "mtime": mtime, "rows": [["2026-12-20", 999, 0, 1], [ngay, tong, 0, luot]]}]}
NG = lambda md=0, **r: {"mac_dinh": md, "rieng": {k.replace("_", ".") : v for k, v in r.items()}}
class T(unittest.TestCase):
    def test_luu_va_doc_lai(self):
        with tempfile.TemporaryDirectory() as t:
            k = N.Kho(Path(t) / "n.json"); self.assertEqual(k.doc(), {"mac_dinh": 0, "rieng": {}})
            k.dat("a.fridayos.vn", 5); k.dat(None, 9)
            self.assertEqual(N.Kho(Path(t) / "n.json").doc(), {"mac_dinh": 9, "rieng": {"a.fridayos.vn": 5}})
            k.dat("a.fridayos.vn", None); self.assertEqual(k.doc()["rieng"], {})
            for h, v in (("a.vn", -1), ("a.vn", True), ("a.vn", 1.5), ("a.vn", 10**13), ("<b>", 1), (5, 1), (None, None)):
                with self.assertRaises(N.Sai): k.dat(h, v)
            self.assertEqual([p.name for p in Path(t).iterdir()], ["n.json"])
    def test_bao_moi_muc_mot_lan_moi_tuan(self):
        c, s = N.can_bao(db(79), NG(100), {}); self.assertEqual(c, [])
        c, s = N.can_bao(db(80), NG(100), s); self.assertEqual(c, ["a đã dùng 80% ngưỡng token tuần 28/12 đến 03/01: 80 trên 100."])
        c, s = N.can_bao(db(90), NG(100), s); self.assertEqual(c, [])
        c, s = N.can_bao(db(100), NG(100), s); self.assertEqual(len(c), 1)
        c, s = N.can_bao(db(500), NG(100), s); self.assertEqual(c, [])
        c, s = N.can_bao(db(500), NG(400), s); self.assertEqual(len(c), 1)
        d = db(500, ngay="2027-01-04"); d["today"] = "2027-01-04"
        self.assertEqual(len(N.can_bao(d, NG(400), s)[0]), 1)
    def test_cong_tu_thu_hai(self):
        d = db(10); d["sites"][0]["rows"] = [["2026-12-27", 900, 0, 1], ["2026-12-28", 30, 5, 1], ["2026-12-30", 40, 5, 1], ["2026-12-31", 10**9, 0, 2]]
        self.assertEqual(N.tuan(d, d["sites"][0])[1:], (80, 1)); self.assertIn("Chưa tính 1 ngày", N.can_bao(d, NG(100), {})[0][0])
    def test_thanh_vien_moi_theo_mac_dinh(self):
        self.assertEqual(len(N.can_bao(db(100, host="moi.fridayos.vn"), NG(100), {})[0]), 1)
        self.assertEqual(N.can_bao(db(100), {"mac_dinh": 100, "rieng": {"a.fridayos.vn": 0}}, {})[0], [])
        self.assertEqual(N.can_bao(db(100), NG(0), {})[0], []); self.assertEqual(N.can_bao(db(100, state="denied"), NG(10), {})[0], [])
    def test_gui_nhom_mot_lan_du_nhieu_ban_cung_chay(self):
        import threading, time
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / "i.html").write_text("const db=" + json.dumps(db(90)) + ";"); k = N.Kho(t / "n.json"); k.dat(None, 100)
            nhom, chuong = [], []
            def gui(n, c): time.sleep(.05); nhom.append((n["thread_id"], c)); return ""
            with patch.object(P, "TRANG", t / "i.html"), patch.object(P, "bao", chuong.append), patch.object(P, "gui_nhom", gui):
                (t / "z.json").write_text('{"conn_id":"c","thread_id":"9","ten":"Nhóm"}')
                L = [threading.Thread(target=P.kiem_mot_lan, args=(k, t / "b.json", t / "z.json")) for _ in range(6)]
                [x.start() for x in L]; [x.join() for x in L]; P.kiem_mot_lan(k, t / "b.json", t / "z.json")
                self.assertEqual((len(nhom), len(chuong)), (1, 1)); self.assertEqual(nhom[0][0], "9"); self.assertTrue(nhom[0][1].startswith("FRIDAY OS: a đã dùng 90%"))
                (t / "b.json").unlink(); (t / "z.json").unlink(); P.kiem_mot_lan(k, t / "b.json", t / "z.json")
                self.assertEqual((len(nhom), len(chuong)), (1, 2))
    def test_web(self):
        from starlette.applications import Starlette
        from starlette.routing import Route
        from starlette.testclient import TestClient
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / "i.html").write_text("<script>\nconst db=" + json.dumps(db(100)) + ";\n</script>")
            R, U = [], []
            ctx = types.SimpleNamespace(data_dir=t, on_unload=U.append, register_http=lambda p, h, methods=("GET",), **k: R.append((p, h, methods, k)))
            chu = {"v": True}
            with patch.object(P, "TRANG", t / "i.html"), patch.object(P, "la_chu", lambda r: chu["v"]):
                P.register(ctx); self.assertTrue(all(not k for *_, k in R))
                def boc(h):
                    async def e(q):
                        x = h(q, ctx); return await x if inspect.isawaitable(x) else x
                    return e
                c = TestClient(Starlette(routes=[Route("/" + p, boc(h), methods=list(m)) for p, h, m, _ in R]))
                self.assertEqual(c.get("/").status_code, 200)
                self.assertEqual(c.post("/api/nguong", json={"host": "a.fridayos.vn", "gia_tri": 7}).json()["rieng"], {"a.fridayos.vn": 7})
                for b in ("x", "[]", '{"host":"a.vn"}', '{"host":"a.vn","gia_tri":"7"}', "9" * 2000): self.assertEqual(c.post("/api/nguong", content=b).status_code, 400, b[:20])
                self.assertEqual(c.get("/api/nguong").json()["rieng"], {"a.fridayos.vn": 7})
                chu["v"] = False
                for r in (c.get("/"), c.get("/api/nguong"), c.post("/api/nguong", json={"host": None, "gia_tri": 1})): self.assertEqual(r.status_code, 403)
                self.assertEqual(N.Kho(t / "nguong.json").doc()["mac_dinh"], 0)
                nhan = []
                with patch.object(P, "bao", nhan.append):
                    for _ in range(3): P.kiem_mot_lan(N.Kho(t / "nguong.json"), t / "da-bao.json", t / "khong.json")
                self.assertEqual(len(nhan), 1)
            U[0]()
if __name__ == "__main__": unittest.main()
