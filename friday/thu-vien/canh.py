"""Hoạt cảnh của thư viện. Mỗi cảnh là một hình SVG 640x380, các vật hiện, bay vào hoặc mất đi theo bước.

Dùng trong nội dung:  ::: canh <tên>   rồi mỗi dòng "Tên bước|Câu giải thích".
Số dòng phải bằng số bước của cảnh. Màu lấy từ CSS: giay, mau, net, mo, do, toi.
"""
import html
import re


def g(tu, trong, den=99, bay=(0, 14), them=""):
    """Một vật hiện từ bước `tu` tới hết bước `den`. `bay`: vị trí lệch trước khi hiện, (x, y, xoay)."""
    x, y, r = (*bay, 0)[:3]
    return f'<g class="vat {them}" data-tu="{tu}" data-den="{den}" style="--x:{x}px;--y:{y}px;--r:{r}deg">{trong}</g>'


def o(x, y, w, h, lop="giay", r=10):
    return f'<rect class="{lop}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'


def chu(x, y, s, lop="toi", co=20, neo="middle"):
    return f'<text class="{lop}" x="{x}" y="{y}" font-size="{co}" text-anchor="{neo}">{html.escape(s)}</text>'


def the(x, y, w, h, s, lop="giay", mau="toi", co=20):
    """Tấm thẻ có chữ ở giữa. Xuống dòng bằng |."""
    d = s.split("|")
    y0 = y + h / 2 + co * .35 - (len(d) - 1) * co * .62
    return o(x, y, w, h, lop) + "".join(chu(x + w / 2, round(y0 + i * co * 1.24, 1), t, mau, co) for i, t in enumerate(d))


def net(d, lop="net"):
    return f'<path class="{lop}" d="{d}"/>'


def dong(x, y, rong, buoc=14, lop="ke"):
    """Các dòng kẻ giả chữ trên tờ giấy."""
    return "".join(net(f"M{x} {y + i * buoc}h{w}", lop) for i, w in enumerate(rong))


def thu(x, y, w=92, lop="giay"):
    h = round(w * .64)
    return o(x, y, w, h, lop, 7) + net(f"M{x + 6} {y + 8}l{w / 2 - 6} {h * .48:.0f}l{w / 2 - 6} -{h * .48:.0f}", "ke")


def nguoi(x, y, s, lop="mau", mau="tren-mau", r=36, co=17):
    return f'<circle class="{lop}" cx="{x}" cy="{y}" r="{r}"/>' + chu(x, y + co * .35, s, mau, co)


def khoa(x, y):
    return o(x - 20, y - 6, 40, 32, "giay", 6) + net(f"M{x - 12} {y - 6}v-10a12 12 0 0 1 24 0v10")


def may(x, y, s, lop, mau="toi"):
    """Màn hình máy tính."""
    return o(x, y, 190, 118, lop, 10) + o(x + 70, y + 118, 50, 14, "mo-dac", 0) + o(x + 46, y + 130, 98, 8, "mo-dac", 4) + \
        "".join(chu(x + 95, y + 64 - (len(s.split("|")) - 1) * 13 + i * 26, t, mau, 20) for i, t in enumerate(s.split("|")))


def quyen():
    nha = net("M70 150L320 40L570 150V350H70Z", "tuong") + net("M250 150V350M400 150V350M70 150H570", "net-mo")
    return 4, [
        g(1, nha + chu(160, 325, "Ảnh, giấy tờ", "sang", 17) + chu(325, 325, "tap-claude", "sang", 18) + chu(485, 325, "Tệp khách", "sang", 17), bay=(0, 24)),
        g(2, o(252, 152, 146, 196, "mau", 0) + chu(325, 325, "tap-claude", "tren-mau", 18), bay=(0, 0)),
        g(2, net("M292 196a13 13 0 1 0 .1 0M305 209h50m-12 0v14m-14 -14v10", "net-dam"), 2, (120, -90, 40)),
        g(3, nguoi(325, 222, "Claude", "giay", "toi", 38), 99, (0, -150)),
        g(4, khoa(160, 232) + khoa(485, 232), bay=(0, -26)),
    ]


def giao_viec():
    ten = ["Bối cảnh", "Việc", "Nguyên liệu", "Tiêu chuẩn", "Giới hạn"]
    v = [o(372, 36, 210, 308, "giay", 12)]
    ke = [[150], [174, 160], [174, 168, 120], [174, 150], [90]]
    y = 60
    for i, t in enumerate(ten):
        v.append(g(i + 1, the(46, 36 + i * 63, 220, 54, f"{i + 1}. {t}", "giay" if i % 2 else "mau", "toi" if i % 2 else "tren-mau"), bay=(-160, 0, -4)))
        v.append(g(i + 1, net(f"M274 {63 + i * 63}C320 {63 + i * 63} 320 {y + 6} 364 {y + 6}", "net-mo"), bay=(0, 0)))
        v.append(g(i + 1, dong(390, y, ke[i], 20, "ke-dam"), bay=(-30, 0)))
        y += len(ke[i]) * 20 + 14
    v.append(g(5, the(392, 298, 170, 36, "Gần đúng ý", "mau", "tren-mau", 18), bay=(0, 30)))
    return 5, v


def ban():
    """Cái bàn ngữ cảnh đầy dần rồi được dọn."""
    def muc(b, w, lop, den=99):
        return g(b, o(60, 352, w, 14, lop, 7), den, (0, 0))
    v = [o(40, 268, 560, 22, "go", 6), net("M80 290v50M560 290v50", "net-go"), o(60, 352, 520, 14, "vach", 7),
         g(1, the(70, 212, 130, 54, "CLAUDE.md", "mau", "tren-mau", 18), bay=(0, -170, -6)), muc(1, 70, "mau", 1),
         g(2, the(214, 206, 104, 60, "Tệp 1", co=18) + the(330, 206, 104, 60, "Tệp 2", co=18), 3, (0, -190, 8)), muc(2, 210, "mau", 2)]
    for i, (x, y, r) in enumerate([(88, 152, -5), (206, 146, 4), (322, 146, -3), (440, 206, 3), (440, 146, -6), (150, 92, 5), (268, 86, -4), (386, 88, 6)]):
        v.append(g(3, f'<g transform="rotate({r} {x + 55} {y + 27})">' + the(x, y, 110, 54, ["Bạn nói", "Claude nói"][i % 2], co=16) + "</g>", 3, (0, -150 - i * 22, 14)))
    v += [muc(3, 500, "do", 3), g(3, chu(320, 332, "Gần đầy", "do-chu", 19), 3, (0, 6)),
          g(4, the(214, 196, 190, 70, "Bản tóm tắt|vài dòng", co=18), bay=(0, -140, -3)), muc(4, 130, "mau"),
          g(4, chu(320, 332, "Còn rộng", "sang", 19), bay=(0, 6))]
    return 4, v


def token():
    v, r = [], 74
    for i in range(4):
        y = 34 + i * 66
        v.append(g(i + 1 if i < 3 else 3, chu(46, y + 30, ["Câu 1", "Câu 2", "Câu 3", "Câu 4"][i], "sang", 18, "start"), bay=(-20, 0)))
        for k in range(i + 1):
            x = 122 + k * (r + 8)
            moi = k == i
            b = min(i + 1, 3)
            v.append(g(b, o(x, y, r, 44, "mau", 8) + (chu(x + r / 2, y + 28, "mới", "tren-mau", 16) if moi else ""), 99 if moi else 3, (0, -50 if not moi else 0)))
            if not moi:
                v.append(g(4, o(x, y, r, 44, "giay-mo", 8), 4, (0, 0)))
                v.append(g(5, o(x, y, r, 44, "do", 8), 99, (0, 0)))
    v += [g(1, chu(46, 340, "Mỗi khối màu là phần phải trả đủ giá", "sang", 18, "start"), 3),
          g(4, chu(46, 340, "Phần mờ là đọc từ bộ đệm, rẻ hơn nhiều", "sang", 18, "start"), 4),
          g(5, chu(46, 340, "Đổi model: các phần cũ tính lại đủ giá", "do-chu", 18, "start"))]
    return 5, v


def bo_nho():
    trai = nguoi(130, 250, "Claude", "giay", "toi", 44)
    return 4, [
        chu(130, 44, "Hôm nay", "sang", 20), chu(510, 44, "Ngày mai", "sang", 20), net("M320 24V356", "net-mo dut"),
        g(1, trai, bay=(-60, 0)), g(1, the(40, 82, 200, 74, "Báo giá làm tròn|tới nghìn đồng", co=19), 2, (0, 40)),
        g(2, nguoi(510, 250, "Claude", "giay", "toi", 44), bay=(80, 0)), g(2, the(420, 92, 180, 60, "Báo giá nào?", "do", "tren-do", 19), 2, (0, 40)),
        g(3, o(258, 170, 124, 150, "mau", 10) + net("M276 170v150", "net-dam") + chu(328, 206, "CLAUDE", "tren-mau", 17) + chu(328, 226, ".md", "tren-mau", 17) + dong(290, 250, [76, 60, 70], 18, "ke-dam"), bay=(-130, -70, -14)),
        g(4, net("M390 250C420 250 430 250 456 250m-12 -9l12 9l-12 9", "net"), bay=(-20, 0)),
        g(4, the(414, 82, 196, 74, "Đã làm tròn|tới nghìn đồng", co=19), bay=(0, 40)),
    ]


def skill():
    def dia(x, y, lop="giay"):
        return f'<ellipse class="{lop}" cx="{x}" cy="{y}" rx="62" ry="20"/><ellipse class="mau" cx="{x}" cy="{y - 6}" rx="36" ry="14"/>'
    tu = o(330, 30, 270, 180, "go", 8) + net("M465 30v180M448 118v22M482 118v22", "net-toi")
    return 4, [
        tu, o(40, 316, 560, 16, "go", 5),
        g(1, dia(110, 296), bay=(0, -60)), g(1, dia(110, 252), bay=(0, -90)), g(1, dia(110, 208), bay=(0, -120)),
        g(1, chu(110, 160, "Làm tay 3 lần", "sang", 19)),
        g(2, o(206, 58, 104, 136, "giay", 6) + chu(258, 86, "Công thức", "toi", 16) + dong(222, 106, [72, 60, 70, 50], 17), 2, (0, 60, -8)),
        g(3, '<g transform="rotate(-3 397 118)">' + o(346, 48, 102, 136, "giay", 6) + chu(397, 76, "Công thức", "toi", 16) + dong(361, 96, [72, 60, 70, 50], 17) + "</g>" + net("M385 42h24", "net-dan"), bay=(-150, 10, -10)),
        g(4, the(190, 236, 200, 44, "/bao-cao-ban-hang", "mau", "tren-mau", 17), bay=(-60, 0)),
        g(4, net("M394 258h40m-12 -9l12 9l-12 9"), bay=(-20, 0)), g(4, dia(512, 296), bay=(0, -110)),
    ]


def duet():
    v = [g(1, thu(40 + (i % 3) * 104, 46 + (i // 3) * 74), 1 if i not in (1, 5) else 99, (0, -170 - 26 * i, -12 + i * 4)) for i in range(9)]
    v += [g(2, thu(40 + (i % 3) * 104, 46 + (i // 3) * 74, lop="giay-mo"), 2, (0, 0)) for i in range(9) if i not in (1, 5)]
    v += [g(2, o(140, 42, 100, 67, "vien", 9) + o(244, 116, 100, 67, "vien", 9), 99, (0, 0)),
          g(1, chu(190, 330, "Hộp thư sáng nay", "sang", 19)),
          g(3, o(40, 210, 300, 88, "giay") + chu(58, 238, "Nháp trả lời", "toi", 17, "start") + dong(58, 256, [250, 190], 18), 99, (0, 70)),
          o(430, 24, 160, 326, "may-dt", 22), o(442, 48, 136, 276, "man", 8),
          g(4, the(452, 66, 116, 86, "2 thư cần bạn.|Em gửi nhé?", "giay", "toi", 15), 99, (0, 60)),
          g(5, the(478, 238, 90, 44, "Gửi đi", "mau", "tren-mau", 17), 99, (0, 40)),
          g(5, f'<circle class="mau" cx="340" cy="210" r="19"/>' + net("M331 210l7 7l12 -14", "net-dam"), 99, (0, 0))]
    return 5, v


def ban_tin():
    def dong_ho(b, s, den):
        return g(b, the(40, 36, 150, 62, s, "vien-nen", "sang", 30), den, (0, -18))
    return 4, [
        net("M30 326H610", "net-mo"),
        dong_ho(1, "07:00", 2), dong_ho(3, "07:00", 3), dong_ho(4, "09:00", 99),
        g(1, may(225, 170, "Đang mở|và thức", "giay"), 2, (0, 0)),
        g(2, o(462, 150, 130, 160, "giay", 8) + chu(527, 182, "Bản tin", "toi", 19) + dong(480, 204, [94, 80, 90, 60, 84], 19), 2, (-150, 20, 8)),
        g(3, may(225, 170, "Đang ngủ", "may-tat", "sang"), 3, (0, 0)),
        g(3, the(462, 200, 130, 60, "Lỡ giờ", "do", "tren-do", 19), 3),
        g(4, may(225, 170, "Vừa mở lại", "giay"), 99, (0, 0)),
        g(4, o(462, 130, 130, 180, "giay", 8) + chu(527, 162, "Bản tin", "toi", 19) + dong(480, 184, [94, 80, 90, 60], 19) + the(476, 262, 102, 34, "chạy bù", "mau", "tren-mau", 16), 99, (-150, 20, 8)),
        g(2, chu(320, 356, "Bản tin nằm sẵn trong thư mục", "sang", 18), 2), g(3, chu(320, 356, "Máy ngủ thì việc không chạy", "sang", 18), 3),
        g(4, chu(320, 356, "Mở máy lên, chạy bù đúng một lần", "sang", 18)),
    ]


def bo_nao():
    canh = "".join(f'<ellipse class="{"giay" if i else "mau"}" cx="330" cy="132" rx="25" ry="44" transform="rotate({i * 60} 330 188)"/>' for i in range(6))
    return 4, [
        g(1, canh + '<circle class="tam" cx="330" cy="188" r="13"/>' + chu(330, 306, "Bộ não", "sang", 20), bay=(0, 0)),
        g(1, the(40, 50, 150, 46, "Sản phẩm", co=18), 1, (-120, 0)), g(1, the(40, 110, 150, 46, "Khách hàng", co=18), 1, (-150, 0)),
        g(1, the(40, 170, 150, 46, "Giọng của bạn", co=18), 1, (-180, 0)),
        g(2, the(240, 326, 180, 38, "Đã rút ý chính", "mau", "tren-mau", 18), 2, (0, -90)),
        g(3, the(36, 160, 170, 62, "Áo size M|còn không?", "giay", "toi", 18), bay=(-80, 0)),
        g(3, net("M214 190h44m-12 -9l12 9l-12 9"), bay=(-20, 0)),
        g(4, net("M400 190h44m-12 -9l12 9l-12 9"), bay=(-20, 0)),
        g(4, the(452, 146, 160, 88, "Còn 4 cái,|giá trong|bảng hàng", "mau", "tren-mau", 18), bay=(-60, 0)),
    ]


def ngay_dem():
    return 3, [
        g(1, '<circle class="mau" cx="320" cy="56" r="24"/>' + net("M320 18v-8M354 56h8M286 56h-8M344 32l6 -6M296 32l-6 -6"), 1, (0, 60)),
        g(2, '<path class="giay" d="M330 28a30 30 0 1 0 14 46a26 26 0 0 1 -14 -46z"/>', 99, (0, 60)),
        chu(145, 330, "Máy tính của bạn", "sang", 20), chu(495, 330, "VPS", "sang", 20),
        g(1, may(50, 134, "Friday|đang chạy", "giay"), 1, (0, 0)), g(2, may(50, 134, "Tắt máy", "may-tat", "sang"), 99, (0, 0)),
        o(425, 120, 140, 152, "giay", 10) + "".join(o(437, 134 + i * 44, 116, 36, "mo-dac", 6) for i in range(3)),
        g(1, "".join(f'<circle class="mau nhay" cx="535" cy="{152 + i * 44}" r="6"/>' for i in range(3)), bay=(0, 0)),
        g(3, the(250, 176, 150, 60, "Khách nhắn|lúc 2 giờ sáng", "giay", "toi", 16), 99, (0, 50)),
        g(3, the(440, 178, 110, 40, "Đã trả lời", "mau", "tren-mau", 16), 99, (0, 30)),
    ]


def chatbot():
    return 5, [
        o(40, 30, 220, 320, "man vien-man", 18), chu(150, 60, "Zalo", "sang", 17),
        g(1, the(54, 82, 160, 44, "Có ship không?", co=17), bay=(0, 40)),
        g(2, o(400, 40, 190, 130, "giay", 10) + chu(495, 70, "Bộ não của bot", "toi", 18) + dong(420, 92, [150, 130, 146, 90], 18), bay=(60, 0)),
        g(2, net("M270 104h118m-12 -9l12 9l-12 9"), bay=(-30, 0)),
        g(3, the(92, 138, 154, 44, "Có, 30 nghìn", "mau", "tren-mau", 17), bay=(120, -20)),
        g(4, the(54, 206, 176, 62, "Tôi muốn mua|100 cái", co=17), bay=(0, 40)),
        g(5, nguoi(495, 268, "Bạn", "mau", "tren-mau", 42, 20), bay=(0, 60)), g(5, net("M240 240C320 240 370 262 440 266m-14 -8l14 8l-12 10"), bay=(-30, 0)),
        g(5, chu(495, 338, "Bạn vào trả lời", "sang", 18)),
    ]


CANH = {"quyen": quyen, "giao-viec": giao_viec, "ban": ban, "token": token, "bo-nho": bo_nho, "skill": skill,
        "duet": duet, "ban-tin": ban_tin, "bo-nao": bo_nao, "ngay-dem": ngay_dem, "chatbot": chatbot}


def ve(ten, so_dong):
    """SVG của cảnh, để sẵn ở bước cuối cho trình duyệt không chạy JavaScript."""
    so, vat = CANH[ten]()
    if so != so_dong:
        raise SystemExit(f"LỖI: cảnh {ten} có {so} bước, nội dung viết {so_dong} dòng")
    hien = lambda m: m[0].replace('class="vat ', 'class="vat hien ') if int(m[1]) <= so <= int(m[2]) else m[0]
    than = re.sub(r'<g class="vat [^>]*?data-tu="(\d+)" data-den="(\d+)"', hien, "".join(vat))
    return f'<svg viewBox="0 0 640 380" aria-hidden="true">{than}</svg>'
