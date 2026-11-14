#!/usr/bin/env python3
"""FRIDAY OS - ve logo tu vong but long cua VIET ANH - Trusted Mentor.

Logo goc: vong but long + chu "A". Ban FRIDAY: giu vong but long, thay chu "A" bang chu
"FRIDAY" (font Be Vietnam Pro theo y anh Viet Anh 14/11/2026, mau muc cua logo goc), duoi co
dong "— OS —" mau vang.

Can Pillow + numpy (khong co trong .venv cua Javis):
    python3 -m venv /tmp/imgvenv && /tmp/imgvenv/bin/pip install pillow numpy
    /tmp/imgvenv/bin/python friday/make_logo.py

Ghi ra:
    friday/brand/logo-mark.png     vong + FRIDAY, nen trong (1024 px)
    friday/brand/logo-tile.png     vong + FRIDAY tren o giay kem bo goc (dung duoc ca nen toi lan sang)
    dashboard/logo.png             = logo-tile (anh /brand-logo mac dinh)
    dashboard/icon-192.png, icon-512.png   bieu tuong app
    dashboard/favicon.png          bieu tuong tab: vong + chu "F" (chu FRIDAY qua nho de doc o 32 px)
"""
from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT / "friday" / "brand"
RING = Path(os.environ.get(
    "FRIDAY_RING", Path.home() / ".claude/skills/slide-viet-anh/assets/logo/ring_ink.png"))
FONT_DIR = Path(os.environ.get("FRIDAY_FONT_DIR", Path.home() / "Library/Fonts"))
WEIGHT_FILE = {500: "Medium", 600: "SemiBold", 700: "Bold"}

INK = (40, 55, 57)        # mau muc do tu vong but long goc
GOLD = (180, 144, 96)     # #B49060
PAPER = (246, 241, 230)   # giay kem
S = 1024                  # canh anh lam viec


def font(px: int, weight: int) -> ImageFont.FreeTypeFont:
    name = WEIGHT_FILE.get(weight, "Regular")
    return ImageFont.truetype(str(FONT_DIR / f"BeVietnamPro-{name}.ttf"), px)


def ring(size: int) -> Image.Image:
    return Image.open(RING).convert("RGBA").resize((size, size), Image.LANCZOS)


def centered(draw, cx, cy, text, f, fill, spacing=0):
    if spacing:
        widths = [draw.textlength(ch, font=f) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = cx - total / 2
        for ch, w in zip(text, widths):
            draw.text((x, cy), ch, font=f, fill=fill, anchor="lm")
            x += w + spacing
    else:
        draw.text((cx, cy), text, font=f, fill=fill, anchor="mm")


def mark(word: str = "FRIDAY", tagline: bool = True) -> Image.Image:
    im = ring(S)
    d = ImageDraw.Draw(im)
    if word == "F":
        centered(d, S / 2, S / 2 + 10, "F", font(560, 700), INK)
        return im
    # chu FRIDAY: rong ~64% duong kinh vong, dam nhu chu "A" cua logo goc
    f = font(200, 600)
    spacing = 14
    w = sum(d.textlength(c, font=f) for c in word) + spacing * (len(word) - 1)
    scale = (S * 0.64) / w
    f = font(int(200 * scale), 600)
    spacing = int(14 * scale)
    cy = S / 2 - (30 if tagline else 0)
    centered(d, S / 2, cy, word, f, INK, spacing=spacing)
    if tagline:
        # "— OS —" nhu dong "— Trusted Mentor —" cua logo goc, mau vang
        g = font(64, 500)
        ty = cy + int(200 * scale * 0.62) + 40
        centered(d, S / 2, ty, "O S", g, GOLD)
        half = d.textlength("O S", font=g) / 2
        for sign in (-1, 1):
            x0 = S / 2 + sign * (half + 24)
            x1 = S / 2 + sign * (half + 110)
            d.line([(x0, ty), (x1, ty)], fill=GOLD, width=4)
    return im


def tile(m: Image.Image, size: int, pad: float = 0.06) -> Image.Image:
    """Logo tren o giay kem bo goc: doc duoc ca tren giao dien toi lan sang."""
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), PAPER + (255,))
    rmask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(rmask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
    base.paste(bg, (0, 0), rmask)
    inner = int(S * (1 - 2 * pad))
    base.alpha_composite(m.resize((inner, inner), Image.LANCZOS), (int(S * pad), int(S * pad)))
    return base.resize((size, size), Image.LANCZOS)


def main() -> None:
    BRAND.mkdir(parents=True, exist_ok=True)
    m = mark()
    m.save(BRAND / "logo-mark.png")
    t = tile(m, 512)
    t.save(BRAND / "logo-tile.png")
    t.save(ROOT / "dashboard" / "icon-512.png")
    tile(m, 192).save(ROOT / "dashboard" / "icon-192.png")
    # Trong app logo chi hien 22-64 px: chu FRIDAY khong doc duoc, nen dung ban chu "F"
    # (anh Viet Anh chon 14/11/2026). Logo FRIDAY day du o tren cho bieu tuong app co lon.
    f = mark("F", tagline=False)
    f.save(BRAND / "logo-f-mark.png")
    tile(f, 256, pad=0.02).save(BRAND / "logo-f-tile.png")
    tile(f, 512, pad=0.02).save(ROOT / "dashboard" / "logo.png")  # ban goc can 512x512
    tile(f, 64, pad=0.02).save(ROOT / "dashboard" / "favicon.png")
    # Ban luu de rebrand.py chep lai sau moi lan cap nhat (khong can Pillow luc cap nhat).
    import shutil
    (BRAND / "dashboard").mkdir(exist_ok=True)
    for name in ("logo.png", "favicon.png", "icon-192.png", "icon-512.png"):
        shutil.copyfile(ROOT / "dashboard" / name, BRAND / "dashboard" / name)
    print("FRIDAY OS logo: xong ->", BRAND)


if __name__ == "__main__":
    main()
