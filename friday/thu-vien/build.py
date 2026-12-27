#!/usr/bin/env python3
"""Dựng trang thư viện library.fridayos.vn từ noi-dung/<khu>/*.md.

    python3 friday/thu-vien/build.py            # ra friday/thu-vien/dist/
    python3 friday/thu-vien/build.py --kiem     # chỉ kiểm nội dung

Không cần thư viện ngoài. Cú pháp nội dung: xem README.md cùng thư mục.
"""
import datetime
import html
import re
import shutil
import sys
import unicodedata
from pathlib import Path

import canh

GOC = Path(__file__).resolve().parent
NOI_DUNG, MAU, DIST = GOC / "noi-dung", GOC / "mau", GOC / "dist"
KHO = "https://github.com/pvietanh26-ops/friday-os"
# Cẩm nang gốc có 5 nhóm, số câu mỗi nhóm như dưới. Mỗi câu phải có đúng một chỗ trong khu Friday OS,
# trừ 13 câu về khóa học, video và cộng đồng của bên khác đã bỏ khỏi thư viện.
CAU_BO = {f"0.{i}" for i in (0, 1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 14, 22)}
CAU_GOC = {f"{n}.{i}" for n, so in enumerate((23, 12, 21, 20, 16)) for i in range(so)} - CAU_BO
CAM = re.compile("javis", re.I)  # tên không được xuất hiện trên trang
# Hai khu lớn. Mỗi khu có thư mục nội dung, màu, mục lục và số bài riêng.
KHU = [
    {"ma": "friday", "trang": "friday-os", "ten": "Friday OS", "phu": "Cài đặt, dùng, chatbot, gỡ lỗi", "goi": "Friday",
     "tua": "Đội trợ lý AI ngay trên máy của bạn",
     "dan": "Từ lúc chưa cài tới khi Friday trả lời khách thay bạn. Cần gì mở bài đó, không phải đọc từ đầu.",
     "duoc": [("Cài xong và dùng được", "Nhờ AI cài giúp, trên máy tính hoặc VPS"),
              ("Có đội trợ lý hiểu việc của bạn", "Bộ não, kỹ năng, nhắc hẹn, việc nền"),
              ("Tự xử lý khi có lỗi", "Tra theo triệu chứng, làm theo từng bước")]},
    {"ma": "claude", "trang": "claude", "ten": "Claude", "phu": "Duet & Code", "goi": "Claude",
     "tua": "Giao việc cho Claude, từ con số không",
     "dan": "Bạn không cần biết lập trình. Học lần lượt, mỗi bài làm một việc nhỏ ngay trên máy.",
     "duoc": [("Một trợ lý lo email và lịch", "Claude Duet, bật trong 10 phút"),
              ("Ba việc thật làm xong", "Báo cáo từ Excel, bản tin sáng, một trang web"),
              ("Một hệ thống của riêng bạn", "Tài liệu, quy tắc, quy trình, lịch chạy")]},
]
NHAN = {"LƯU Ý": "luu-y", "MẸO": "meo", "RỦI RO": "rui-ro"}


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


def so_do(loai, dong):
    """Các khối ::: loại ... ::: trong nội dung."""
    o = [[x.strip() for x in k.split("|")] for k in dong if k.strip()]
    tran = lambda x: inline(x.replace("**", ""))
    if loai == "vaora":
        def cot(ten):
            return "".join(f"<li>{inline(k[1])}</li>" for k in o if k[0] == ten)
        giua = next(k for k in o if k[0] == "giua")
        phu = f"<span>{inline(giua[2])}</span>" if len(giua) > 2 and giua[2] else ""
        return (f'<div class="vaora"><ul aria-label="Đầu vào">{cot("vao")}</ul><i aria-hidden="true"></i>'
                f'<p class="giua"><b>{inline(giua[1])}</b>{phu}</p><i aria-hidden="true"></i><ul aria-label="Kết quả">{cot("ra")}</ul></div>')
    if loai == "chon":
        nhanh = "".join(f'<li><span class="neu">{inline(k[0])}</span><span class="thi">{inline(k[1])}</span></li>' for k in o[1:])
        return f'<div class="chon"><p class="hoi">{inline(o[0][0])}</p><ul>{nhanh}</ul></div>'
    if loai.startswith("canh "):
        buoc = "".join(f'<li><button type="button"><b>{tran(k[0])}</b><span>{inline(k[1])}</span></button></li>' for k in o)
        return (f'<figure class="canh"><div class="san-khau">{canh.ve(loai[5:], len(o))}</div><ol>{buoc}</ol>'
                '<button type="button" class="lai" hidden>Xem lại từ đầu</button></figure>')
    if loai == "chay":
        buoc = "".join(f"<li><b>{tran(k[0])}</b><span>{inline(k[1])}</span></li>" for k in o)
        return f'<div class="chay"><ol>{buoc}</ol><button type="button" class="lai" hidden>Xem lại từ đầu</button></div>'
    if loai not in ("flow", "cards"):
        raise SystemExit(f"LỖI: không có loại sơ đồ {loai}")
    tag = "ol" if loai == "flow" else "ul"
    muc = "".join(f"<li><h3>{tran(k[0])}</h3><p>{inline(k[1])}</p></li>" for k in o)
    return f'<{tag} class="{loai} n{len(o)}">{muc}</{tag}>'


def nhung(link):
    """Địa chỉ trình phát và tên nơi chứa video. Link khác YouTube, Drive thì không nhúng được."""
    yt = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/|embed/))([\w-]{11})(?![\w-])", link)
    dr = re.search(r"drive\.google\.com/(?:file/d/|open\?id=)([\w-]{20,})", link)
    if yt:
        return f"https://www.youtube-nocookie.com/embed/{yt[1]}?autoplay=1&rel=0", "YouTube"
    if dr:
        return f"https://drive.google.com/file/d/{dr[1]}/preview", "Google Drive"
    return None, None


def video(d):
    """`link|tên|mô tả` thành khung video. Bấm mới tải trình phát, để trang nhẹ."""
    link, ten, *mo_ta = [x.strip() for x in d.split("|")]
    khung, nguon = nhung(link)
    if not khung:
        raise SystemExit(f"LỖI: @video chỉ nhận link YouTube hoặc Google Drive: {link}")
    phu = f"<span>{inline(mo_ta[0])}</span>" if mo_ta else ""
    lien = html.escape(link)
    doc = " doc" if "/shorts/" in link else ""
    return (f'<figure class="video{doc}"><a class="phat" href="{lien}" target="_blank" rel="noopener" data-nhung="{html.escape(khung)}">'
            '<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="31"/><path d="M26 20.5v23l19-11.5z"/></svg>'
            f'<b>{html.escape(ten)}</b></a><figcaption>{phu}<a href="{lien}" target="_blank" rel="noopener">Mở trên {nguon}</a></figcaption></figure>')


def than_bai(dong, goi):
    ra, i = [], 0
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
            j = dong.index(":::", i + 1)
            ra.append(so_do(d[3:].strip(), dong[i + 1:j]))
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
            ra.append(f'<figure class="noi"><figcaption>Nhắn thử với {goi}</figcaption><blockquote>{inline(d[5:])}</blockquote>'
                      '<button type="button" class="chep">Chép</button></figure>')
            i += 1
        elif d.startswith("@video "):
            ra.append(video(d[7:]))
            i += 1
        elif d.startswith("@cau "):
            ra.append('<p class="cau">' + re.sub("==(.+?)==", r"<mark>\1</mark>", inline(d[5:])) + "</p>")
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
    return "\n".join(ra)


def doc(khu):
    phan, dem = [], 0
    for f in sorted((NOI_DUNG / khu["ma"]).glob("*.md"), key=lambda p: int(p.name.split("-")[0])):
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
                b = {"so": f"{dem:02d}", "slug": sl, "ten": ten, "dan": dan, "phut": phut, "muc": [], "phan": p, "khu": khu}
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
            if CAM.search(chu + m["ten"] + b["ten"] + b["dan"]):
                loi.append(f"{b['slug']}: có tên không dùng trên trang")
            if "\u2014" in chu + m["ten"]:
                loi.append(f"{b['slug']}: có gạch ngang dài")
    return loi, bai


# Nhóm trên trang Hỏi đáp: tên, các phần của khu Friday OS nằm trong nhóm, hình vẽ của biểu tượng.
NHOM_HOI = [
    ("Bắt đầu và cài đặt", ("Làm quen", "Cài đặt"), '<path d="M12 4v11m0 0 4.5-4.5M12 15l-4.5-4.5M5 19.5h14"/>'),
    ("Dùng hằng ngày", ("Dùng hằng ngày", "Đội trợ lý", "Zalo, nội dung, hạn mức"), '<path d="M4.5 6.5h15v10h-9l-4 3.5v-3.5h-2zM8.5 10h7M8.5 13h4"/>'),
    ("Kết nối và chatbot", ("Kết nối", "Chatbot cho khách"), '<path d="M9 3.5V8m6-4.5V8M6.5 8h11v3.5a5.5 5.5 0 0 1-11 0zM12 17v3.5"/>'),
    ("Chi phí và an toàn", ("Model AI và chi phí", "An toàn và vận hành"), '<path d="M12 3.5 19 6v5.5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6zM9 12l2.200 2.200L15.200 10"/>'),
    ("Gỡ lỗi", ("Gỡ lỗi và hỗ trợ",), '<path d="M12 4 21 19.5H3zM12 10v4.5M12 17v.2"/>'),
]


def hoi_dap(phan):
    """Gom mọi mục có số câu gốc của khu Friday OS thành một trang hỏi đáp, trả lời lấy thẳng từ bài."""
    con = {p["ten"]: p for p in phan if p["bai"][0]["khu"]["ma"] == "friday"}
    the, nhom, dem = "", "", 0
    for n, (ten, gom, hinh) in enumerate(NHOM_HOI, 1):
        cau = [(b, m) for t in gom for b in con.pop(t)["bai"] for m in b["muc"] if m["goc"]]
        dem += len(cau)
        icon = f'<svg viewBox="0 0 24 24" aria-hidden="true">{hinh}</svg>'
        o = "".join(f'<details data-nhom="{n}"><summary>{inline(m["ten"])}</summary><div class="dap">{than_bai(m["dong"], "Friday")}'
                    f'<p class="xem"><a href="#{b["slug"]}--{m["id"]}">Xem trong bài {b["so"]}: {inline(b["ten"])}</a></p></div></details>' for b, m in cau)
        the += f'<li><button type="button" class="nhom-{n}" data-toi="{n}">{icon}<b>{ten}</b><small>{len(cau)} câu</small></button></li>'
        nhom += f'<section class="hd nhom-{n}" id="nhom-hoi-{n}"><h2 tabindex="-1">{icon}{ten}</h2>{o}</section>'
    if con:
        raise SystemExit(f"LỖI: phần chưa xếp vào nhóm hỏi đáp: {', '.join(con)}")
    return ('<article class="trang nha co-loc trang-hoi" data-trang="hoi-dap" data-ten="Hỏi đáp" hidden><header class="chao">{{HOA}}'
            '<h1 tabindex="-1">Hỏi đáp Friday</h1><p class="dan">Các câu hay hỏi, từ cài đặt tới chatbot.</p>'
            f'<p class="so-lieu">{dem} câu hỏi · {len(NHOM_HOI)} nhóm</p></header>'
            '<div class="loc"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>'
            '<input type="search" placeholder="Gõ để tìm: VPS, mật khẩu, Telegram" aria-label="Tìm câu hỏi" autocomplete="off"></div>'
            f'<ul class="the-nhom">{the}</ul><p class="so-cau" role="status"></p>{nhom}</article>')


def buoi_hoc(tep):
    """Danh sách buổi học, buổi mới nhất lên đầu."""
    buoi = []
    for d in open(tep, encoding="utf-8").read().splitlines():
        if d.startswith("## "):
            luc, khoa, ten, link = [x.strip() for x in d[3:].split("|")]
            if not link.startswith("https://"):
                raise SystemExit(f"LỖI: buổi học cần link https: {ten}")
            _, _, gio = luc.partition(" ")
            buoi.append((datetime.datetime.strptime(luc, "%d/%m/%Y %H:%M" if gio else "%d/%m/%Y"), khoa, ten, link, [], gio))
        elif buoi and d.startswith("- "):
            buoi[-1][4].append(d[2:])
    if not buoi:
        return "<p>Chưa có buổi nào.</p>"
    buoi.sort(key=lambda x: x[0], reverse=True)
    thu = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    nhom = list(dict.fromkeys(b[1].split(" · ")[0] for b in buoi))
    the = ""
    for luc, khoa, ten, link, y, gio in buoi:
        khung = nhung(link)[0]
        dl = f' data-nhung="{html.escape(khung)}"' if khung else ""
        ds = f'<ul class="y">{"".join(f"<li>{inline(x)}</li>" for x in y)}</ul>' if y else ""
        the += (f'<li class="buoi" data-nhom="{html.escape(khoa.split(" · ")[0])}"><time datetime="{luc:%Y-%m-%d}"><b>{luc:%d}</b>Th{luc:%m}</time>'
                f'<div><h2>{inline(ten)}</h2><p>{inline(khoa)} · {thu[luc.weekday()]}, {luc:%d/%m/%Y}{' · ' + gio if gio else ''}</p>{ds}</div>'
                f'<a class="xem-ngay" href="{html.escape(link)}" target="_blank" rel="noopener"{dl} aria-label="Xem ngay: {html.escape(ten)}">Xem ngay</a></li>')
    chon = ""
    if len(nhom) > 1:
        chon = ('<select aria-label="Chọn khóa"><option value="">Tất cả</option>'
                + "".join(f"<option>{html.escape(n)}</option>" for n in nhom) + "</select>")
    return (f'<p class="mat">{len(buoi)} buổi · mới nhất {buoi[0][0]:%d/%m/%Y}</p>'
            f'<div class="loc"><input type="search" placeholder="Tìm ngày, khóa hoặc chủ đề" aria-label="Lọc buổi học" autocomplete="off">{chon}</div>'
            f'<p class="so-cau" role="status"></p><ul class="ds-buoi">{the}</ul>')


def cua_buoi_hoc():
    """Trang Buổi học ai cũng thấy: chỉ có ô mật khẩu. Danh sách nằm ở /thanh-vien/, máy chủ giữ khóa."""
    return ('<article class="trang" data-trang="buoi-hoc" data-ten="Buổi học" hidden><header><h1 tabindex="-1">Buổi học</h1>'
            '<p class="dan">Lỡ buổi nào, xem lại buổi đó.</p></header>'
            '<form class="cua-khoa"><label for="mk-thanh-vien">Mật khẩu thành viên</label>'
            '<input id="mk-thanh-vien" name="mk" type="password" autocomplete="current-password" required aria-describedby="loi-mk">'
            '<button type="submit">Vào xem</button><p id="loi-mk" role="status">Phần này dành cho thành viên. Chưa có mật khẩu thì nhắn Việt Anh.</p></form>'
            '<div class="ds-khoa" hidden></div></article>')


def dung(phan, bai):
    menu, trang = [], []
    for k in KHU:
        ma, trong = k["ma"], [b for b in bai if b["khu"] is k]
        nhom_menu, nhom = "", ""
        for p in (p for p in phan if p["bai"][0]["khu"] is k):
            ds = "".join(f'<li><a href="#{b["slug"]}"><span>{b["so"]}</span>{inline(b["ten"])}</a></li>' for b in p["bai"])
            nhom_menu += f'<section><h2><small>Phần {p["so"]}</small>{p["ten"]}</h2><ul>{ds}</ul></section>'
            hang = "".join(f'<li><a href="#{b["slug"]}"><span class="so">{b["so"]}</span><span><b>{inline(b["ten"])}</b>'
                           f'<small>{inline(b["dan"])}</small></span><span class="phut">{b["phut"]} phút</span></a></li>' for b in p["bai"])
            nhom += f'<section><div><small>Phần {p["so"]}</small><h3>{p["ten"]}</h3><p>{p["mo_ta"]}</p></div><ul class="hang">{hang}</ul></section>'
        menu.append(f'<div class="nhom" data-khu="{ma}"><p class="ten-khu"><a href="#{k["trang"]}">{k["ten"]}</a></p>{nhom_menu}</div>')
        duoc = "".join(f"<li><h3>{t}</h3><p>{c}</p></li>" for t, c in k["duoc"])
        phut = sum(int(b["phut"]) for b in trong)
        trang.append(f'<article class="trang nha" data-trang="{k["trang"]}" data-khu="{ma}" data-ten="{k["ten"]}" hidden>'
                     f'<header class="chao"><p class="mat">{k["ten"]} · {k["phu"]}</p><h1 tabindex="-1">{k["tua"]}</h1><p class="dan">{k["dan"]}</p>'
                     f'<p class="so-lieu">{len(trong)} bài · đọc khoảng {phut} phút</p>'
                     f'<a class="hoc-tiep" href="#{trong[0]["slug"]}">Bắt đầu bài 01</a>'
                     f'<p class="tien-do" hidden><span></span><progress max="{len(trong)}" value="0" aria-label="Số bài đã học"></progress></p></header>'
                     f'<section class="duoc"><h2>Học xong bạn có gì</h2><ul class="cards">{duoc}</ul></section>'
                     f'<section class="muc-luc"><h2>Các bài</h2>{nhom}</section></article>')
        for i, b in enumerate(trong):
            muc = "".join(f'<section class="muc" id="{b["slug"]}--{m["id"]}"><h2>{inline(m["ten"])}'
                          f'<a class="neo" href="#{b["slug"]}--{m["id"]}" aria-label="Link tới mục này">#</a></h2>'
                          f'{than_bai(m["dong"], k["goi"])}</section>' for m in b["muc"])
            trong_bai = ""
            if len(b["muc"]) > 3:
                o = "".join(f'<li><a href="#{b["slug"]}--{m["id"]}">{inline(m["ten"])}</a></li>' for m in b["muc"])
                trong_bai = f'<nav class="trong-bai" aria-label="Trong bài này"><b>Trong bài này</b><ul>{o}</ul></nav>'
            nut = ""
            if i:
                nut += f'<a href="#{trong[i-1]["slug"]}"><small>Bài trước</small>{inline(trong[i-1]["ten"])}</a>'
            if i + 1 < len(trong):
                nut += f'<a class="sau" href="#{trong[i+1]["slug"]}"><small>Bài tiếp theo</small>{inline(trong[i+1]["ten"])}</a>'
            trang.append(f'<article class="trang" data-trang="{b["slug"]}" data-khu="{ma}" data-ten="{html.escape(b["ten"])}" data-phan="{k["ten"]} · {b["phan"]["ten"]}" hidden>'
                         f'<header><p class="mat"><a href="#{k["trang"]}">{k["ten"]}</a> · Bài {b["so"]} · {b["phut"]} phút đọc</p><h1 tabindex="-1">{inline(b["ten"])}</h1>'
                         f'<p class="dan">{inline(b["dan"])}</p></header>{trong_bai}{muc}'
                         f'<button type="button" class="da-hoc" aria-pressed="false">Đánh dấu đã học</button>'
                         f'<nav class="chuyen" aria-label="Chuyển bài">{nut}</nav></article>')
    trang += [hoi_dap(phan), cua_buoi_hoc()]
    phu = '<a href="#hoi-dap">Hỏi đáp</a><a href="#buoi-hoc">Buổi học</a>'
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(MAU, DIST, ignore=shutil.ignore_patterns("khung.html"))
    so_muc = sum(len(b["muc"]) for b in bai)
    ra = (MAU / "khung.html").read_text("utf-8")
    logo = (GOC.parent / "brand/nguon/FRIDAY-Symbol-Ivory.svg").read_text("utf-8")
    hoa = re.sub(r"<svg [^>]*>", '<svg viewBox="0 0 1000 1000" aria-hidden="true" class="hoa">', logo, count=1)
    hoa = re.sub(r"<\?xml.*?\?>", "", hoa).replace('fill="#F8F5EE"', 'fill="currentColor"')
    for k, v in {"MENU": "".join(menu), "TRANG": "\n".join(trang), "PHU": phu, "HOA": hoa.strip(),
                 "SO_BAI": str(len(bai))}.items():
        ra = ra.replace("{{" + k + "}}", v)
    if CAM.search(ra) or "{{" in ra:
        raise SystemExit("LỖI: trang còn tên không dùng, hoặc còn chỗ trống {{...}} chưa điền")
    (DIST / "index.html").write_text(ra, "utf-8")
    print(f"{len(phan)} phần, {len(bai)} bài, {so_muc} mục -> {DIST}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--buoi-hoc"]:
        ds = buoi_hoc(sys.argv[2])
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            f.write(ds)
        sys.exit()
    phan = [p for k in KHU for p in doc(k)]
    loi, bai = kiem(phan)
    if loi:
        sys.exit("LỖI:\n" + "\n".join(loi))
    if "--kiem" in sys.argv:
        print("Nội dung đạt.")
    else:
        dung(phan, bai)
