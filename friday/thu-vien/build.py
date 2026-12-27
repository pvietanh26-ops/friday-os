#!/usr/bin/env python3
"""Dựng trang thư viện library.fridayos.vn từ noi-dung/*.md.

    python3 friday/thu-vien/build.py            # ra friday/thu-vien/dist/
    python3 friday/thu-vien/build.py --kiem     # chỉ kiểm nội dung

Không cần thư viện ngoài. Cú pháp nội dung: xem README.md cùng thư mục.
"""
import html
import re
import shutil
import sys
import unicodedata
from pathlib import Path

GOC = Path(__file__).resolve().parent
NOI_DUNG, MAU, DIST = GOC / "noi-dung", GOC / "mau", GOC / "dist"
KHO = "https://github.com/pvietanh26-ops/friday-os"
TAI_LIEU = KHO + "/blob/friday/docs/"
# Cẩm nang gốc có 5 nhóm, số câu mỗi nhóm như dưới. Mỗi câu phải có đúng một chỗ trong thư viện.
CAU_GOC = {f"{n}.{i}" for n, so in enumerate((23, 12, 21, 20, 16)) for i in range(so)}
NHAN = {"LƯU Ý": "luu-y", "MẸO": "meo", "RỦI RO": "rui-ro"}
PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor"/></svg>'


def khong_dau(s):
    s = unicodedata.normalize("NFD", s.lower()).replace("đ", "d")
    return "".join(c for c in s if not unicodedata.combining(c))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", khong_dau(s)).strip("-")[:60].strip("-")


def inline(s):
    ma = []

    def cat(m):
        ma.append(f"<code>{html.escape(m[1])}</code>")
        return f"\0{len(ma) - 1}\0"

    s = html.escape(re.sub(r"`([^`]+)`", cat, s), quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)

    def link(m):
        ngoai = "" if m[2].startswith("#") else ' target="_blank" rel="noopener"'
        dich = "#" + m[2][2:].replace("/", "--") if m[2].startswith("#/") else m[2]
        return f'<a href="{html.escape(dich)}"{ngoai}>{m[1]}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)
    return re.sub(r"\0(\d+)\0", lambda m: ma[int(m[1])], s)


def bang(dong):
    hang = [[o.strip() for o in d.strip().strip("|").split("|")] for d in dong]
    dau, than = hang[0], hang[2:]
    th = "".join(f'<th scope="col">{inline(o)}</th>' for o in dau)
    tr = "".join(
        "<tr>" + "".join(f'<td data-cot="{html.escape(dau[i])}">{inline(o)}</td>' for i, o in enumerate(h)) + "</tr>"
        for h in than)
    return f'<div class="bang"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def than_bai(dong):
    ra, tai_lieu, i = [], [], 0
    while i < len(dong):
        d = dong[i]
        if not d.strip():
            i += 1
        elif d.startswith("```"):
            j = dong.index("```", i + 1)
            ma = html.escape("\n".join(dong[i + 1:j]))
            ra.append(f'<div class="ma"><button type="button" class="chep">Chép</button><pre tabindex="0"><code>{ma}</code></pre></div>')
            i = j + 1
        elif d.startswith(":::"):
            loai, j = d[3:].strip(), dong.index(":::", i + 1)
            o = "".join("<li><h3>{}</h3><p>{}</p></li>".format(*(inline(x.replace("**", "")) for x in k.split("|", 1)))
                        for k in dong[i + 1:j])
            tag = "ol" if loai == "flow" else "ul"
            ra.append(f'<{tag} class="{loai}">{o}</{tag}>')
            i = j + 1
        elif d.startswith("|"):
            j = i
            while j < len(dong) and dong[j].startswith("|"):
                j += 1
            ra.append(bang(dong[i:j]))
            i = j
        elif d.startswith("> "):
            nhan, chu = d[2:].split(": ", 1)
            ra.append(f'<aside class="nho {NHAN[nhan]}"><strong>{nhan.capitalize()}</strong><p>{inline(chu)}</p></aside>')
            i += 1
        elif d.startswith("@noi "):
            ra.append(f'<figure class="noi"><figcaption>Nhắn thử với Friday</figcaption><blockquote>{inline(d[5:])}</blockquote>'
                      '<button type="button" class="chep">Chép</button></figure>')
            i += 1
        elif d.startswith("@video "):
            ma, ten = d[7:].split("|", 1)
            ra.append(f'<a class="video" href="https://www.youtube.com/watch?v={ma}" target="_blank" rel="noopener">'
                      f'<span class="nut">{PLAY}</span><span><b>{inline(ten)}</b><small>Xem trên YouTube, do đội ngũ Javis OS làm</small></span></a>')
            i += 1
        elif d.startswith("@list "):
            o = []
            while i < len(dong) and dong[i].startswith("@list "):
                ma, so, ten, khi = dong[i][6:].split("|")
                o.append(f'<li><a href="https://www.youtube.com/watch?v={ma}" target="_blank" rel="noopener"><span class="so">{so}</span>'
                         f'<span><b>{inline(ten)}</b><small>{inline(khi)}</small></span><span class="nut">{PLAY}</span></a></li>')
                i += 1
            ra.append(f'<ol class="ds-video">{"".join(o)}</ol>')
        elif d.startswith("@doc "):
            duong, ten = d[5:].split("|", 1)
            url = KHO + "/blob/friday/" + duong[3:] if duong.startswith("../") else TAI_LIEU + duong
            tai_lieu.append((duong, f'<li><a href="{url}" target="_blank" rel="noopener">{inline(ten)}</a></li>'))
            i += 1
        elif re.match(r"(\d+\.|-) ", d):
            so, o = d[0].isdigit(), []
            mau = r"\d+\. " if so else r"- "
            while i < len(dong) and re.match(mau, dong[i]):
                o.append(f"<li><div>{inline(re.sub('^' + mau, '', dong[i]))}</div></li>")
                i += 1
            ra.append(f'<ol class="buoc">{"".join(o)}</ol>' if so else f'<ul class="cham">{"".join(o)}</ul>')
        else:
            ra.append(f"<p>{inline(d)}</p>")
            i += 1
    return "\n".join(ra), tai_lieu


def doc():
    phan, dem = [], 0
    for f in sorted(NOI_DUNG.glob("*.md"), key=lambda p: int(p.name.split("-")[0])):
        p = b = m = trong_ma = None
        for d in f.read_text("utf-8").splitlines():
            if d.startswith("```"):
                trong_ma = not trong_ma
            if not trong_ma and d.startswith("# "):
                ten, mo_ta = d[2:].split("|")
                p = {"so": len(phan) + 1, "ten": ten, "mo_ta": mo_ta, "bai": []}
                phan.append(p)
            elif not trong_ma and d.startswith("## "):
                sl, ten, dan, phut = d[3:].split("|")
                dem += 1
                b = {"so": f"{dem:02d}", "slug": sl, "ten": ten, "dan": dan, "phut": phut, "muc": [], "phan": p}
                p["bai"].append(b)
            elif not trong_ma and d.startswith("### "):
                k = re.match(r"### (?:\[([\d. ]+)\] )?(.+)", d)
                m = {"goc": (k[1] or "").split(), "ten": k[2], "id": slug(k[2]), "dong": []}
                b["muc"].append(m)
            elif m is not None and b["muc"]:
                m["dong"].append(d)
    return phan


def kiem(phan):
    loi, bai = [], [b for p in phan for b in p["bai"]]
    goc = [g for b in bai for m in b["muc"] for g in m["goc"]]
    if sorted(goc) != sorted(CAU_GOC):
        loi.append(f"câu gốc thiếu {sorted(CAU_GOC - set(goc))}, trùng {sorted({g for g in goc if goc.count(g) > 1})}")
    slugs = [b["slug"] for b in bai]
    if len(set(slugs)) != len(slugs):
        loi.append("trùng slug bài")
    for b in bai:
        ids = [m["id"] for m in b["muc"]]
        if len(set(ids)) != len(ids):
            loi.append(f"trùng mục trong {b['slug']}")
        for m in b["muc"]:
            chu = "\n".join(m["dong"])
            for s in re.findall(r"\(#/([^)]+)\)", chu):
                bai_dich, _, muc_dich = s.partition("/")
                if bai_dich not in slugs or (muc_dich and muc_dich not in [x["id"] for y in bai if y["slug"] == bai_dich for x in y["muc"]]):
                    loi.append(f"{b['slug']}: link nội bộ hỏng #/{s}")
            for t in re.findall(r"^@doc ([^|]+)", chu, re.M):
                if not (GOC.parents[1] / "docs" / t).resolve().is_file():
                    loi.append(f"{b['slug']}: không có tài liệu {t}")
            if "\u2014" in chu + m["ten"]:
                loi.append(f"{b['slug']}: có gạch ngang dài")
    return loi, bai


def dung(phan, bai):
    menu, trang, muc_luc = [], [], []
    for p in phan:
        ds = "".join(f'<li><a href="#{b["slug"]}"><span>{b["so"]}</span>{inline(b["ten"])}</a></li>' for b in p["bai"])
        menu.append(f'<section><h2><small>Phần {p["so"]}</small>{p["ten"]}</h2><ul>{ds}</ul></section>')
        the = "".join(f'<li><a href="#{b["slug"]}"><span class="so">{b["so"]}</span><span>{inline(b["ten"])}</span></a></li>' for b in p["bai"])
        muc_luc.append(f'<section><div><small>Phần {p["so"]}</small><h3>{p["ten"]}</h3><p>{p["mo_ta"]}</p></div><ul>{the}</ul></section>')
    for i, b in enumerate(bai):
        muc, tl = [], {}
        for m in b["muc"]:
            than, t = than_bai(m["dong"])
            tl.update(t)
            muc.append(f'<section class="muc" id="{b["slug"]}--{m["id"]}"><h2>{inline(m["ten"])}'
                       f'<a class="neo" href="#{b["slug"]}--{m["id"]}" aria-label="Link tới mục này">#</a></h2>{than}</section>')
        trong = ""
        if len(b["muc"]) > 2:
            o = "".join(f'<li><a href="#{b["slug"]}--{m["id"]}">{inline(m["ten"])}</a></li>' for m in b["muc"])
            trong = f'<nav class="trong-bai" aria-label="Trong bài này"><b>Trong bài này</b><ul>{o}</ul></nav>'
        them = f'<aside class="doc-them"><b>Đọc sâu hơn</b><ul>{"".join(tl.values())}</ul><p>Tài liệu gốc do tác giả Javis OS viết. Chỗ ghi "Javis", bạn hiểu là Friday.</p></aside>' if tl else ""
        nut = ""
        if i:
            nut += f'<a href="#{bai[i-1]["slug"]}"><small>Bài trước</small>{inline(bai[i-1]["ten"])}</a>'
        if i + 1 < len(bai):
            nut += f'<a class="sau" href="#{bai[i+1]["slug"]}"><small>Bài tiếp theo</small>{inline(bai[i+1]["ten"])}</a>'
        trang.append(f'<article class="trang" data-trang="{b["slug"]}" data-ten="{html.escape(b["ten"])}" data-phan="{b["phan"]["ten"]}" hidden>'
                     f'<header><p class="mat">Bài {b["so"]} · {b["phan"]["ten"]} · {b["phut"]} phút đọc</p><h1 tabindex="-1">{inline(b["ten"])}</h1>'
                     f'<p class="dan">{inline(b["dan"])}</p></header>{trong}{"".join(muc)}{them}<nav class="chuyen" aria-label="Chuyển bài">{nut}</nav></article>')
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(MAU, DIST, ignore=shutil.ignore_patterns("khung.html"))
    so_muc = sum(len(b["muc"]) for b in bai)
    ra = (MAU / "khung.html").read_text("utf-8")
    logo = (GOC.parent / "brand/nguon/FRIDAY-Symbol-Ivory.svg").read_text("utf-8")
    hoa = re.sub(r"<svg [^>]*>", '<svg viewBox="0 0 1000 1000" aria-hidden="true" class="hoa">', logo, count=1)
    hoa = re.sub(r"<\?xml.*?\?>", "", hoa).replace('fill="#F8F5EE"', 'fill="currentColor"')
    for k, v in {"MENU": "".join(menu), "TRANG": "\n".join(trang), "MUC_LUC": "".join(muc_luc), "HOA": hoa.strip(),
                 "SO_BAI": str(len(bai)), "SO_MUC": str(so_muc), "SO_PHAN": str(len(phan))}.items():
        ra = ra.replace("{{" + k + "}}", v)
    (DIST / "index.html").write_text(ra, "utf-8")
    print(f"{len(phan)} phần, {len(bai)} bài, {so_muc} mục -> {DIST}")


if __name__ == "__main__":
    phan = doc()
    loi, bai = kiem(phan)
    if loi:
        sys.exit("LỖI:\n" + "\n".join(loi))
    if "--kiem" in sys.argv:
        print("Nội dung đạt.")
    else:
        dung(phan, bai)
