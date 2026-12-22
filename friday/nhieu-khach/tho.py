"""Thợ dựng máy: làm cho Docker khớp với sổ khách. Đây là phần DUY NHẤT cầm Docker socket, và nó không mở cổng mạng nào.

Mỗi khách: một container, một mạng riêng (chỉ có container đó và cổng), bốn volume. Khoá khách thì dừng container; dữ liệu
không bao giờ bị thợ xoá, trừ lúc khôi phục, mà trước đó thợ đã sao lưu bản hiện tại.

    python tho.py                              chạy mãi
    python tho.py ban-sao <slug>               xem các bản sao lưu
    python tho.py khoi-phuc <slug> <bản sao>   xếp việc khôi phục, thợ đang chạy sẽ làm
"""
from __future__ import annotations

import gzip
import hashlib
import ipaddress
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import httpx

import kho as k_

O_DIA = {"du-lieu": "/data", "nao": "/brains", "claude": "/home/javis/.claude", "codex": "/home/javis/.codex"}
SAO = {"du-lieu": "/data", "nao": "/brains"}          # hai chỗ giữ dữ liệu của khách
MAU_BAN = re.compile(r"\d{8}-\d{6}")


class Tho:
    def __init__(self, kho, docker: httpx.Client, mt: dict):
        self.kho, self.d = kho, docker
        self.anh, self.cong = mt.get("FRIDAY_ANH", "friday-khach:moi"), mt.get("FRIDAY_TEN_CONG", "friday-cong")
        self.models = mt["FRIDAY_AI_MODEL"]
        self.dai = ipaddress.ip_network(mt.get("FRIDAY_DAI_MANG", "10.231.0.0/16"))
        self.ram, self.cpu = int(mt.get("FRIDAY_RAM_MB", "1536")), float(mt.get("FRIDAY_CPU", "1"))
        self.sao = Path(mt.get("FRIDAY_SAO_LUU", "/sao-luu"))
        self.giu, self.nhip = int(mt.get("FRIDAY_GIU_BAN_SAO", "7")), int(mt.get("FRIDAY_NHIP_SAO_LUU_GIO", "24")) * 3600

    def goi(self, cach, duong, bo_qua=(), **kw):
        r = self.d.request(cach, duong, **kw)
        if r.status_code >= 400 and r.status_code not in bo_qua:
            try:
                chu = r.json().get("message", "")
            except ValueError:
                chu = r.text
            raise RuntimeError(f"Docker {r.status_code}: {chu[:300]}")
        return r

    @staticmethod
    def ten(k) -> str:
        return f"friday-k-{k['slug']}"

    def soi(self, ten):
        r = self.goi("GET", f"/containers/{ten}/json", (404,))
        return r.json() if r.status_code == 200 else None

    # ---- dựng ------------------------------------------------------------------------
    def mang(self, k) -> str:
        """Mạng /28 riêng. Tự chia địa chỉ vì dải mặc định của Docker chỉ đủ khoảng ba chục mạng."""
        ten = f"friday-n-{k['slug']}"
        r = self.goi("GET", f"/networks/{ten}", (404,))
        if r.status_code == 404:
            if (k["id"] + 1) * 16 > self.dai.num_addresses:
                raise RuntimeError("Hết dải địa chỉ mạng, hãy nới FRIDAY_DAI_MANG")
            sub = ipaddress.ip_network((int(self.dai.network_address) + k["id"] * 16, 28))
            self.goi("POST", "/networks/create", json={"Name": ten, "Driver": "bridge", "Labels": {"friday.khach": str(k["id"])},
                                                        "IPAM": {"Config": [{"Subnet": str(sub), "Gateway": str(sub[1])}]}})
            r = self.goi("GET", f"/networks/{ten}")
        cong = self.soi(self.cong)
        if not cong:
            raise RuntimeError(f"Chưa thấy container cổng {self.cong}")
        if ten not in cong["NetworkSettings"]["Networks"]:
            self.goi("POST", f"/networks/{ten}/connect", json={"Container": cong["Id"], "EndpointConfig": {"Aliases": ["friday-cong"]}})
        return ten

    def cau_hinh(self, k, mang: str) -> dict:
        anh = self.goi("GET", f"/images/{self.anh}/json").json()["Id"]
        env = {"JAVIS_REQUIRE_LOGIN": "1", "JAVIS_ADMIN_USER": "friday", "JAVIS_ADMIN_PASSWORD": self.kho.mk_ban(k),
               "JAVIS_AUTO_INSTALL_CLIS": "0", "JAVIS_CLAUDE_AUTO_UPDATE": "0", "TZ": "Asia/Ho_Chi_Minh",
               "FRIDAY_AI_BASE": "http://friday-cong:8081/v1", "FRIDAY_AI_KHOA": self.kho.khoa_ai(k), "FRIDAY_AI_MODEL": self.models}
        c = {"Image": anh, "Hostname": "friday", "Env": [f"{a}={b}" for a, b in env.items()],
             "HostConfig": {"NetworkMode": mang, "RestartPolicy": {"Name": "unless-stopped"},
                            "Mounts": [{"Type": "volume", "Source": self.o(k, x), "Target": y} for x, y in O_DIA.items()],
                            "Memory": self.ram * 2**20, "MemorySwap": self.ram * 2**20, "NanoCpus": int(self.cpu * 1e9), "PidsLimit": 512,
                            "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"],
                            "LogConfig": {"Type": "json-file", "Config": {"max-size": "10m", "max-file": "3"}}}}
        dau = hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()
        c["Labels"] = {"friday.khach": str(k["id"]), "friday.dau": dau}
        return c

    @staticmethod
    def o(k, x) -> str:
        return f"friday-{k['slug']}-{x}"

    def dung_may(self, ten) -> None:
        self.goi("POST", f"/containers/{ten}/stop", (304, 404), params={"t": 25})

    def tao_may(self, k, c) -> None:
        self.goi("POST", "/containers/create", params={"name": self.ten(k)}, json=c)

    def khop(self, k) -> None:
        ten, may = self.ten(k), self.soi(self.ten(k))
        if may and may["State"].get("Paused"):              # thợ tắt đúng lúc đang sao lưu
            self.goi("POST", f"/containers/{ten}/unpause")
            may = self.soi(ten)
        if k["trang_thai"] != "bat":
            if may and may["State"]["Running"]:
                self.dung_may(ten)
            self.kho.ghi_may(k["id"], "dung")
            return
        c = self.cau_hinh(k, self.mang(k))
        if may and may["Config"]["Labels"].get("friday.dau") != c["Labels"]["friday.dau"]:
            self.dung_may(ten)
            self.goi("DELETE", f"/containers/{ten}", (404,))
            may = None
        if not may:
            self.tao_may(k, c)
            may = self.soi(ten)
        if not may["State"]["Running"]:
            self.goi("POST", f"/containers/{ten}/start", (304,))
            self.kho.ghi_may(k["id"], "cho")
            return
        song = (may["State"].get("Health") or {}).get("Status", "healthy")
        if song == "unhealthy" or may["RestartCount"] > 5 and song != "healthy":
            self.kho.ghi_may(k["id"], "loi", "FRIDAY của khách này không trả lời. Xem: docker logs " + ten)
        else:
            self.kho.ghi_may(k["id"], "chay" if song == "healthy" else "cho")

    # ---- sao lưu ----------------------------------------------------------------------
    def ds_ban(self, slug) -> list:
        g = self.sao / slug
        return sorted(p.name for p in g.iterdir() if p.is_dir() and MAU_BAN.fullmatch(p.name)) if g.is_dir() else []

    def sao_luu(self, k, don: bool = True) -> str:
        """Tạm dừng container vài giây để các file khớp nhau, chép ra, rồi cho chạy tiếp."""
        ten, may = self.ten(k), self.soi(self.ten(k))
        if not may:
            raise RuntimeError("Chưa có máy để sao lưu")
        goc = self.sao / k["slug"]
        goc.mkdir(parents=True, exist_ok=True, mode=0o700)
        for x in goc.glob(".*.do"):
            shutil.rmtree(x)
        ban = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        tam = goc / f".{ban}.do"
        tam.mkdir(mode=0o700)
        chay = may["State"]["Running"]
        if chay:
            self.goi("POST", f"/containers/{ten}/pause")
        try:
            for x, duong in SAO.items():
                with self.d.stream("GET", f"/containers/{ten}/archive", params={"path": duong + "/."}) as r:
                    if r.status_code != 200:
                        raise RuntimeError(f"Không đọc được {duong} ({r.status_code})")
                    with gzip.open(tam / f"{x}.tar.gz", "wb", compresslevel=1) as f:
                        for m in r.iter_bytes(2**20):
                            f.write(m)
        finally:
            if chay:
                self.goi("POST", f"/containers/{ten}/unpause")
        tam.rename(goc / ban)
        self.kho.ghi_sao_luu(k["id"])
        for cu in self.ds_ban(k["slug"])[:-self.giu] if don and self.giu > 0 else []:
            shutil.rmtree(goc / cu)
        return ban

    def khoi_phuc(self, k, ban: str) -> None:
        if ban not in self.ds_ban(k["slug"]):
            raise RuntimeError("Không có bản sao lưu này")
        for x in SAO:                       # đọc hết một lượt trước khi đụng vào dữ liệu đang có
            with gzip.open(self.sao / k["slug"] / ban / f"{x}.tar.gz") as f:
                while f.read(2**20):
                    pass
        self.sao_luu(k, don=False)
        ten = self.ten(k)
        self.dung_may(ten)
        self.goi("DELETE", f"/containers/{ten}", (404,))
        for x in SAO:
            self.goi("DELETE", f"/volumes/{self.o(k, x)}", (404,))
        self.tao_may(k, self.cau_hinh(k, self.mang(k)))
        for x, duong in SAO.items():
            with gzip.open(self.sao / k["slug"] / ban / f"{x}.tar.gz") as f:
                self.goi("PUT", f"/containers/{ten}/archive", params={"path": duong}, content=iter(lambda f=f: f.read(2**20), b""))

    # ---- vòng chạy --------------------------------------------------------------------
    def mot_vong(self) -> None:
        for k in self.kho.ds_khach():
            try:
                if k["viec"]:
                    self.kho.ghi_viec(k["id"], "")          # xoá trước: việc hỏng thì báo, không lặp lại mãi
                    ten, _, ban = k["viec"].partition(":")
                    print(f"[tho] {k['slug']}: {k['viec']}", flush=True)
                    self.sao_luu(k) if ten == "sao-luu" else self.khoi_phuc(k, ban)
                self.khop(k)
                if k["trang_thai"] == "bat" and time.time() - max(k["sao_luu_luc"], k["tao_luc"]) > self.nhip:
                    self.sao_luu(k)
            except (RuntimeError, OSError, EOFError, httpx.HTTPError) as x:
                print(f"[tho] {k['slug']}: {type(x).__name__}: {x}", flush=True)
                self.kho.ghi_may(k["id"], "loi", str(x) or type(x).__name__)


def main() -> None:
    so = os.environ.get("FRIDAY_SO", "/so/friday.db")
    while not os.path.exists(so):          # để cổng tạo sổ: thợ chạy bằng root, tạo trước thì cổng không ghi được
        time.sleep(1)
    kho = k_.tu_moi_truong()
    tho = Tho(kho, httpx.Client(transport=httpx.HTTPTransport(uds="/var/run/docker.sock"), base_url="http://docker", timeout=600), dict(os.environ))
    a = sys.argv[1:]
    if a:
        k = kho.khach_slug(a[1]) if len(a) > 1 else None
        if not k or a[0] not in ("ban-sao", "khoi-phuc"):
            raise SystemExit(__doc__)
        if a[0] == "ban-sao":
            print("\n".join(tho.ds_ban(k["slug"])) or "Chưa có bản nào")
        elif len(a) != 3 or a[2] not in tho.ds_ban(k["slug"]):
            raise SystemExit("Không có bản sao lưu này. Xem: python tho.py ban-sao " + k["slug"])
        else:
            kho.ghi_viec(k["id"], "khoi-phuc:" + a[2])
            print("Đã xếp việc. Thợ sao lưu bản hiện tại trước rồi mới khôi phục.")
        return
    while True:
        try:
            tho.mot_vong()
        except Exception as x:  # noqa: BLE001 - thợ phải sống tiếp
            print(f"[tho] {type(x).__name__}: {x}", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
