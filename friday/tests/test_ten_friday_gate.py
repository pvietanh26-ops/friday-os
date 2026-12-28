"""FRIDAY OS - goi Gate hien ten "Friday Gate" (28/12/2026).

    .venv/bin/python friday/tests/test_ten_friday_gate.py [thu-muc-goi-javis.gate-that]

Ten goc nam trong goi va danh muc Store cua tac gia, FRIDAY chi doi luc hien. Khoa: moi cho nguoi dung thay deu la
Friday Gate; ma goi, duong dan, JSON gui cho AI ben ngoai va cac goi khac giu nguyen.
"""
import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
_TMP = Path(tempfile.mkdtemp(prefix="friday-gate-ten-"))
os.environ["JAVIS_STATE_DIR"] = str(_TMP / "state")
os.environ["BRAINS_DIR"] = str(_TMP / "brains")
(_TMP / "brains" / "Brain Default").mkdir(parents=True)
(_TMP / "state").mkdir()

from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
import pack_updates  # noqa: E402
import packs  # noqa: E402
import packs_store  # noqa: E402
import plugins_host  # noqa: E402

fails = []


def check(name, cond, info=None):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond or info is None else f"  ({info!r})"))
    if not cond:
        fails.append(name)


# 1. Ham doi ten
check("ten goi Gate", packs.friday_ten("javis.gate", {"vi": "Javis Gate", "en": "Javis Gate"}) ==
      {"vi": "Friday Gate", "en": "Friday Gate"})
check("goi khac giu nguyen", packs.friday_ten("javis.zalo", "Javis Zalo") == "Javis Zalo")
giu = "/Javis/x javis.theme X-Javis-Token Javis Core"
check("duong dan, khoa, ten giao thuc giu nguyen", packs.friday_ten("javis-gate", giu) == giu)

# 2. The trong Store va thong bao ban moi
goi = lambda i, ten: {"id": i, "name": {"vi": ten, "en": ten}, "description": {"vi": f"{ten} cho Javis."},  # noqa: E731
                      "version": "2.3.2", "download": {"url": "https://x.vn/a.zip"}, "author": {"name": "Javis"}}


async def _lay(lam_moi=False):
    return {"ok": True, "packs": [goi("javis.gate", "Javis Gate"), goi("javis.khac", "Javis Khác")], "store": {}}


packs_store.lay = _lay
main.cfgmod.gate_active = lambda: False
main.cfgmod.valid_session = lambda t: True
c = TestClient(main.app, base_url="http://127.0.0.1:8080")
the = {g["id"]: g for g in c.get("/packs/store").json()["packs"]}
check("the Store: Friday Gate", the["javis.gate"]["name"]["vi"] == "Friday Gate", the["javis.gate"])
check("the Store: mo ta", the["javis.gate"]["description"]["vi"] == "Friday Gate cho Friday.")
check("the Store: tac gia va ma goi giu nguyen",
      the["javis.gate"]["author"]["name"] == "Javis" and the["javis.gate"]["id"] == "javis.gate")
check("the Store: goi khac giu nguyen", the["javis.khac"]["name"]["vi"] == "Javis Khác")
check("thong bao ban moi", pack_updates._name(goi("javis.gate", "Javis Gate")) == "Friday Gate")

# 3. Goi da cai va trang Plugin
d = _TMP / "javis-gate"
d.mkdir()
(d / "plugin.yaml").write_text("name: Javis Gate\nname_en: Javis Gate\ndescription: Cổng của Javis.\n", encoding="utf-8")
(d / "plugin.py").write_text("def register(ctx):\n    pass\n", encoding="utf-8")
packs._quet = lambda: ([{"id": "javis.gate", "name": {"vi": "Javis Gate"}, "description": {"vi": "x"}, "dir": str(_TMP)}],)
check("goi da cai", packs.installed()[0]["name"] == {"vi": "Friday Gate"})
plugins_host._iter_plugin_dirs = lambda v=None: [("pack", d)]
p = plugins_host.describe()[0]
check("trang Plugin", (p["name"], p["description"], p["slug"]) == ("Friday Gate", "Cổng của Friday.", "javis-gate"), p)


# 4. Trang rieng cua Gate: HTML doi chu, JSON va chuyen huong khong
class _LP:
    def __init__(self, slug):
        self.slug, self.ctx = slug, None


def goi_trang(slug, kq):
    async def h(req, ctx):
        return kq
    return asyncio.run(main._goi_plugin_http(None, _LP(slug), h, False))


r = goi_trang("javis-gate", HTMLResponse("<h1>Javis Gate</h1><script>localStorage.getItem('javis.theme')</script>",
                                         status_code=403, headers={"X-Frame-Options": "DENY"}))
check("trang Gate doi chu", b"<h1>Friday Gate</h1>" in r.body and b"javis.theme" in r.body)
check("do dai dung, ma va header giu nguyen",
      int(r.headers["content-length"]) == len(r.body) and r.status_code == 403 and r.headers["x-frame-options"] == "DENY")
check("JSON cho AI giu nguyen", b"Javis" in goi_trang("javis-gate", JSONResponse({"resource_name": "Javis"})).body)
check("chuyen huong giu nguyen",
      goi_trang("javis-gate", RedirectResponse("https://a.vn/?state=Javis")).headers["location"].endswith("state=Javis"))
check("trang cua plugin khac giu nguyen", b"Javis" in goi_trang("khac", HTMLResponse("Javis")).body)

# 5. Goi that (neu dua thu muc vao): moi chu "Javis" tren trang Gate da doi, chi con khoa ky thuat
if len(sys.argv) > 1:
    import importlib.util
    import re
    f = Path(sys.argv[1]) / "plugins" / "javis-gate" / "plugin.py"
    s = importlib.util.spec_from_file_location("gate_that", f)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    for than in (m._trang("<h1>Javis Gate</h1>"), m._trang_loi("Mở trang Javis Gate để cho phép lại.", 400)):
        body = goi_trang("javis-gate", than).body.decode()
        check("goi that: khong con chu Javis", not re.search(r"\bJavis\b", body) and "<title>Friday Gate</title>" in body,
              re.findall(r".{30}\bJavis\b.{20}", body))

print("\nHONG: " + "; ".join(fails) if fails else "\nTat ca dat.")
sys.exit(1 if fails else 0)
