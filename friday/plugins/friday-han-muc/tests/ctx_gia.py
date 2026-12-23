"""Ctx giả theo PluginContext của FRIDAY, và một TestClient gọi các route đã đăng ký."""
from __future__ import annotations

import inspect
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent


class CtxGia:
    def __init__(self, thu_muc: Path):
        self.slug = "friday-han-muc"
        self.dir = GOC
        self._data = Path(thu_muc) / "data"
        self.http = []
        self.unload = []

    @property
    def data_dir(self):
        self._data.mkdir(parents=True, exist_ok=True)
        return self._data

    def register_http(self, path, handler, methods=("GET",), public=False, no_cookie=False):
        if no_cookie and not public:
            raise ValueError("no_cookie chỉ đi kèm public=True")
        self.http.append({"path": str(path).strip("/"), "handler": handler, "methods": tuple(methods),
                          "public": public, "no_cookie": no_cookie})

    def on_unload(self, fn):
        self.unload.append(fn)

    def route(self, path):
        for r in self.http:
            if r["path"] == path:
                return r
        return None


def client(ctx):
    from starlette.applications import Starlette
    from starlette.routing import Route
    from starlette.testclient import TestClient

    def boc(h):
        async def ep(request):
            kq = h(request, ctx)
            return await kq if inspect.isawaitable(kq) else kq
        return ep

    app = Starlette(routes=[Route("/" + r["path"], boc(r["handler"]), methods=list(r["methods"]))
                            for r in ctx.http])
    return TestClient(app)
