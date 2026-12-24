#!/usr/bin/env python3
"""FRIDAY OS - xuat logo va bieu tuong app tu bo nhan dien FRIDAY (bong hoa 6 canh).

Anh Viet Anh thay logo ngay 19/12/2026: bo vong but long + chu FRIDAY (ban 14/11/2026), dung
bo nhan dien FRIDAY: 5 canh xanh #032D23 + 1 canh champagne #B2987F, chu FRIDAY kieu co dien.
Tep goc cua bo nhan dien nam trong friday/brand/nguon/ (SVG de phong lon, PNG 1024 px de xuat).

Chi can Pillow (python3 tren Mac thuong da co; khong thi: python3 -m pip install pillow):
    python3 friday/make_logo.py

Ghi ra:
    friday/brand/dashboard/logo.png        bieu tuong hoa xanh, nen trong (512 px): anh /brand-logo
                                           mac dinh o thanh ben, man dang nhap, man cho
    friday/brand/dashboard/icon-192.png    bieu tuong app (App-Icon: nen xanh, canh nga) bo goc
    friday/brand/dashboard/icon-512.png
    friday/brand/dashboard/favicon.png     bieu tuong the trinh duyet (64 px), cung App-Icon
    friday/brand/dashboard/tab-icon.png    bieu tuong the trinh duyet mac dinh cua ban goc tu 0.7xx (128 px)
    friday/brand/dashboard/icon-maskable-192.png, -512.png
                                           bieu tuong Android tu cat (24/12/2026): nen xanh kin o vuong, hoa nam
                                           gon trong vung an toan (ban kinh 40% canh)
    friday/brand/app-icon-mac.png          bieu tuong app may Mac (1024 px, chua le theo luoi
                                           bieu tuong macOS), friday/make_app.sh dung
roi chep cac anh trong brand/dashboard/ vao dashboard/ (rebrand.py cung chep lai moi lan cap nhat,
khong can Pillow luc cap nhat).
"""
from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "friday" / "brand"
NGUON = BRAND / "nguon"
OUT = BRAND / "dashboard"

SYMBOL = NGUON / "FRIDAY-Symbol-Green.png"   # hoa xanh, nen trong
APP_ICON = NGUON / "App-Icon.png"            # nen xanh #032D23, canh nga #F8F5EE, canh champagne

# Bo goc 20% canh: nho hon goc iOS/Android tu cat (~22%), nen phan trong suot cua minh luon
# nam gon trong phan he dieu hanh cat bo, khong lo goc den tren man hinh dien thoai.
GOC = 0.20
SS = 4  # ve mat na lon gap 4 roi thu nho cho mep cong muot


def bo_goc(im: Image.Image, ty_le: float) -> Image.Image:
    """Giu nguyen anh, lam trong suot 4 goc theo hinh chu nhat bo tron."""
    w, h = im.size
    mask = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1),
                                           radius=int(min(w, h) * ty_le * SS), fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = im.convert("RGBA")
    out.putalpha(Image.composite(out.getchannel("A"), mask, mask))
    return out


def co(im: Image.Image, px: int) -> Image.Image:
    return im.resize((px, px), Image.LANCZOS)


def maskable(app: Image.Image, px: int) -> Image.Image:
    """App-Icon thu nho de diem xa tam nhat cua hoa nam trong 39% canh, nen xanh phu kin o vuong."""
    import math
    lam = 1024
    a = co(app.convert("RGB"), lam)
    nen = a.getpixel((4, 4))
    d = a.load()
    xa = max(math.hypot(x - lam / 2, y - lam / 2) for y in range(0, lam, 2) for x in range(0, lam, 2)
             if max(abs(d[x, y][i] - nen[i]) for i in range(3)) > 12)
    canh = min(lam, int(lam * 0.39 * lam / xa))
    out = Image.new("RGB", (lam, lam), nen)
    out.paste(co(a, canh), ((lam - canh) // 2, (lam - canh) // 2))
    return co(out.convert("RGBA"), px)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    symbol = Image.open(SYMBOL).convert("RGBA")
    app = bo_goc(Image.open(APP_ICON).convert("RGBA"), GOC)

    co(symbol, 512).save(OUT / "logo.png", optimize=True)
    for px, ten in ((512, "icon-512.png"), (192, "icon-192.png"), (128, "tab-icon.png"), (64, "favicon.png")):
        co(app, px).save(OUT / ten, optimize=True)
    for px in (192, 512):
        maskable(Image.open(APP_ICON), px).save(OUT / f"icon-maskable-{px}.png", optimize=True)

    # May Mac: bieu tuong 824/1024 o giua, bo goc ~22.5% (luoi bieu tuong macOS tu Big Sur).
    mac = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    o = bo_goc(co(Image.open(APP_ICON).convert("RGBA"), 824), 0.225)
    mac.alpha_composite(o, (100, 100))
    mac.save(BRAND / "app-icon-mac.png", optimize=True)

    for f in sorted(OUT.glob("*.png")):
        shutil.copyfile(f, ROOT / "dashboard" / f.name)
    print("FRIDAY OS logo: da ghi logo.png, icon-192/512.png, tab-icon.png, icon-maskable-192/512.png, favicon.png, app-icon-mac.png")


if __name__ == "__main__":
    main()
