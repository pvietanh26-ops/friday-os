/* Trang Friday Zalo Auto (chỉ chủ FRIDAY, đã đăng nhập).
 * Không dùng innerHTML: tên Zalo, tên khách trong tệp là chữ người ngoài đặt. */
"use strict";
(function () {
  const BASE = "/ext/friday-cham-khach-zalo/";
  const $ = (id) => document.getElementById(id);
  function el(tag, attrs, ...con) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v;
      else if (k === "text") e.textContent = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else if (k === "value") e.value = v;
      else if (k === "checked") e.checked = !!v;
      else e.setAttribute(k, v === true ? "" : String(v));
    }
    for (const c of con.flat(Infinity)) {
      if (c === null || c === undefined || c === false || c === "") continue;
      e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return e;
  }
  let hen = null;
  function bao(chu, loi) {
    const b = $("thong-bao"); b.textContent = chu; b.className = "thong-bao" + (loi ? " loi" : ""); b.hidden = false;
    clearTimeout(hen); hen = setTimeout(() => { b.hidden = true; }, loi ? 7000 : 2600);
  }
  async function goi(duong, body) {
    const o = { method: body === undefined ? "GET" : "POST", credentials: "same-origin", cache: "no-store" };
    if (body !== undefined) { o.headers = { "Content-Type": "application/json" }; o.body = JSON.stringify(body); }
    const r = await fetch(BASE + duong, o);
    let d = {}; try { d = await r.json(); } catch (e) { d = {}; }
    if (r.status === 401) throw new Error("Cần đăng nhập FRIDAY trước (mở trang chính FRIDAY, đăng nhập, rồi tải lại trang này).");
    if (!r.ok) throw new Error(d.loi || d.error || ("Lỗi " + r.status));
    return d;
  }
  async function lam(nut, viec) {
    if (nut) nut.disabled = true;
    try { return await viec(); } catch (e) { bao(e.message, true); return null; } finally { if (nut) nut.disabled = false; }
  }
  const luc = (ts) => ts ? new Date(ts * 1000).toLocaleString("vi-VN", { hour12: false }) : "";
  const o = (nhan, nut) => el("label", { class: "o" }, el("span", { text: nhan }), nut);
  const muc = (tieuDe, phu, ...con) => el("section", { class: "muc" }, el("h2", { text: tieuDe }),
    phu ? el("p", { class: "phu", text: phu }) : null, ...con);
  const nutBam = (chu, fn, lop) => el("button", { class: "nut " + (lop || ""), type: "button", onclick: function () { fn(this); } }, chu);

  // Thanh tiến độ. Bề rộng đặt qua CSSOM (e.style), vì CSP của trang chặn thuộc tính style viết trong thẻ.
  function thanhTienDo(td, lon) {
    const pt = Math.max(0, Math.min(100, Number((td || {}).phan_tram) || 0));
    const day = el("div", { class: "tien-do-day" + (pt >= 100 ? " xong" : "") });
    day.style.width = pt + "%";
    return el("div", { class: "tien-do" + (lon ? " lon" : ""), title: pt + "% hoàn thành" },
      el("div", { class: "tien-do-ray" }, day), el("span", { class: "tien-do-so", text: pt + "%" }));
  }
  function oTienDo(td) {
    const so = (nhan, v, lop) => el("div", { class: "o-so " + (lop || "") }, el("b", { text: String(v) }), el("span", { text: nhan }));
    return el("div", { class: "o-tien-do" },
      thanhTienDo(td, true),
      el("div", { class: "luoi-so" },
        so("đã nhận tin đầu", td.da_nhan_tin_dau + "/" + td.tong), so("khách trả lời", td.tra_loi, "xanh"),
        so("gửi đủ " + td.so_buoc + " bước", td.gui_du), so("chờ bước sau", td.dang_cham),
        so("chờ tra Zalo", td.cho_tra), so("chờ gửi tin đầu", td.cho_gui),
        so("không tới được", td.khong_toi, "cam"), so("chờ anh xem", td.cho_anh, td.cho_anh ? "cam" : "")),
      el("p", { class: "mo", text: "Hôm nay đã gửi " + td.gui_hom_nay + " tin · tổng đã gửi " + td.tin_da_gui + " tin · " +
        ((td.uoc_tinh || {}).chu || "") }),
      el("p", { class: "mo", text: "% hoàn thành tính theo số tin: mỗi khách có " + td.so_buoc + " phần (mỗi bước một phần); khách đã xong việc (gửi đủ, trả lời, không tới được, bỏ) tính đủ phần." }));
  }

  let TQ = null;            // tổng quan lần cuối
  const MAU_NHAN = { dang_cham: "xanh", xong: "xanh", tra_loi: "xanh", cho_gui: "", cho_tra: "", khong_zalo: "",
    chan_la: "cam", tu_choi: "cam", cho_anh: "cam", loi: "do", bo: "" };
  const nhanTT = (tt) => el("span", { class: "nhan " + (MAU_NHAN[tt] || ""), text: (TQ && TQ.trang_thai_khach[tt]) || tt });

  // ======================= THẺ =======================
  let theHienTai = "tong";
  function chuyen(the) {
    theHienTai = the;
    document.querySelectorAll(".the button").forEach((b) => b.classList.toggle("chon", b.dataset.the === the));
    ve();
  }
  document.querySelectorAll(".the button").forEach((b) => b.addEventListener("click", () => chuyen(b.dataset.the)));

  // Bấm nhanh nhiều thẻ: chỉ lần vẽ mới nhất được hiện, lần cũ về muộn thì bỏ.
  let luotVe = 0;
  async function ve(idCd) {
    const t = $("trang"), luot = ++luotVe;
    try { TQ = await goi("api/tong-quan"); } catch (e) { if (luot === luotVe) t.replaceChildren(el("p", { class: "loi", text: e.message })); return; }
    if (luot !== luotVe) return;
    if (idCd) return veChienDich(idCd, luot);
    if (theHienTai === "moi") return veTao();
    if (theHienTai === "cai") return veCaiDat();
    return veTong();
  }

  // ======================= TỔNG QUAN =======================
  function trangThaiTk(tk) {
    const bay = Date.now() / 1000;
    if (tk.dung) return el("span", { class: "nhan do", text: "Dừng hẳn" });
    const nghi = [];
    if (tk.nghi_gui_den > bay) nghi.push("nghỉ gửi tới " + luc(tk.nghi_gui_den));
    if (tk.nghi_tra_den > bay) nghi.push("nghỉ tra số tới " + luc(tk.nghi_tra_den));
    if (tk.nghi_kb_den > bay) nghi.push("nghỉ kết bạn tới " + luc(tk.nghi_kb_den));
    return nghi.length ? el("span", { class: "nhan cam", text: nghi.join(" · ") }) : el("span", { class: "nhan xanh", text: "Sẵn sàng" });
  }
  function veTong() {
    const cd = TQ.cai_dat, may = TQ.may || {};
    const dau = muc("Bộ máy gửi",
      "Máy chỉ gửi trong " + cd.gio_bat_dau + "–" + cd.gio_ket_thuc + (cd.nghi_chu_nhat ? ", nghỉ Chủ nhật" : "") +
      ", mỗi tài khoản cách " + cd.cach_tin_min + "–" + cd.cach_tin_max + " giây giữa hai tin, tra " + cd.lo_tra +
      " số một lần, cách " + cd.cach_tra_phut + " phút.",
      el("div", { class: "hang" },
        cd.dung_tat_ca ? el("span", { class: "nhan do", text: "ĐANG DỪNG TẤT CẢ" }) : el("span", { class: "nhan xanh", text: "Đang bật" }),
        el("span", { class: "mo", text: may.nhip_luc ? "Nhịp cuối: " + luc(may.nhip_luc) + " · " + (may.ket_qua || "") : "Máy chưa chạy nhịp nào (vừa bật thì chờ 20 giây)." }),
        may.loi ? el("span", { class: "loi", text: "Lỗi nhịp cuối: " + may.loi.slice(-160) }) : null,
        cd.dung_tat_ca ? nutBam("Bật lại", (n) => lam(n, async () => { await goi("api/cai-dat", { dung_tat_ca: 0 }); ve(); }), "vang")
          : nutBam("Dừng tất cả", (n) => lam(n, async () => { await goi("api/cai-dat", { dung_tat_ca: 1 }); ve(); }), "do")));

    const tk = muc("Tài khoản Zalo",
      "Các tài khoản đang kết nối trong FRIDAY. Muốn thêm tài khoản thì kết nối ở trang Kết nối của FRIDAY (quét mã QR), rồi tải lại trang này.",
      TQ.tai_khoan.length ? el("table", {},
        el("thead", {}, el("tr", {}, ["Tài khoản", "Tin hôm nay", "Tra số hôm nay", "Trạng thái", ""].map((x) => el("th", { text: x })))),
        el("tbody", {}, TQ.tai_khoan.map((t) => el("tr", {},
          el("td", {}, t.ten, el("div", { class: "mo", text: t.ly_do || "" })),
          el("td", { class: "so" }, t.gui_hom_nay + " / ", soSua(t, "tran_gui")),
          el("td", { class: "so" }, t.tra_hom_nay + " / ", soSua(t, "tran_tra")),
          el("td", {}, trangThaiTk(t)),
          el("td", {}, t.dung ? nutBam("Bật lại", (n) => suaTk(n, t, { dung: 0 }), "nho vang")
            : nutBam("Dừng", (n) => suaTk(n, t, { dung: 1 }), "nho do"), " ",
            (t.nghi_gui_den || t.nghi_tra_den || t.nghi_kb_den) > Date.now() / 1000
              ? nutBam("Hết nghỉ", (n) => { if (confirm("Cho tài khoản này làm việc lại ngay? Zalo vừa chặn thì nên để nghỉ.")) suaTk(n, t, { het_nghi: 1 }); }, "nho phu-nut") : null)))))
        : el("p", { class: "canh-bao", text: "Chưa có tài khoản Zalo nào đang kết nối trong FRIDAY." }));

    const ds = muc("Chiến dịch", "Bấm một dòng để xem từng khách, duyệt, tạm dừng hay tải báo cáo.",
      TQ.chien_dich.length ? el("table", {},
        el("thead", {}, el("tr", {}, ["Tên", "Trạng thái", "Tiến độ", "Khách", "Đã nhận tin", "Đã trả lời", "Chờ", "Không tới được"].map((x) => el("th", { text: x })))),
        el("tbody", {}, TQ.chien_dich.map((c) => {
          const d = c.dem || {};
          const n = (...k) => k.reduce((s, x) => s + (d[x] || 0), 0);
          return el("tr", { class: "bam", onclick: () => ve(c.id) },
            el("td", {}, c.ten), el("td", {}, el("span", { class: "nhan " + (c.trang_thai === "chay" ? "xanh" : c.trang_thai === "nhap" ? "cam" : ""), text: c.trang_thai_chu })),
            el("td", { class: "cot-tien-do" }, thanhTienDo(c.tien_do)),
            el("td", { class: "so", text: c.tong }), el("td", { class: "so", text: n("dang_cham", "xong", "tra_loi") }),
            el("td", { class: "so", text: n("tra_loi") }), el("td", { class: "so", text: n("cho_tra", "cho_gui", "cho_anh") }),
            el("td", { class: "so", text: n("khong_zalo", "chan_la", "tu_choi", "loi") }));
        })))
        : el("p", { class: "phu", text: "Chưa có chiến dịch nào. Bấm \"Tạo chiến dịch\" ở trên." }));
    const tenTk = (id) => (TQ.tai_khoan.find((t) => t.conn_id === id) || {}).ten || id;
    const mau = muc("Mẫu tin đã duyệt",
      "Trợ lý FRIDAY chỉ cho chạy chiến dịch theo các mẫu này. Anh gửi tệp danh sách trong khung chat FRIDAY, nói tên mẫu (ví dụ \"chạy mẫu Thiên Phúc\") là trợ lý làm hết. Thêm mẫu: mở một chiến dịch, bấm \"Lưu lời tin làm mẫu đã duyệt\"; hoặc duyệt lời tin trợ lý soạn trong chat.",
      (TQ.mau || []).length ? (TQ.mau || []).map((m) => el("div", { class: "buoc" },
        el("div", { class: "hang" }, el("b", { text: m.id + ". " + m.ten }),
          el("span", { class: "mo", text: m.buoc.length + " bước · gửi bằng " + (m.tai_khoan.map(tenTk).join(", ") || "chưa chọn") +
            (m.ket_ban ? " · kết bạn" : "") + " · " + (m.nguon === "tro_ly" ? "duyệt trong chat" : "duyệt trên trang") + " " + luc(m.tao_luc) }),
          nutBam("Xoá mẫu", (n) => { if (confirm("Xoá mẫu \"" + m.ten + "\"? Trợ lý sẽ không dùng mẫu này nữa. Chiến dịch đang chạy không bị ảnh hưởng.")) lam(n, async () => { await goi("api/xoa-mau", { id: m.id }); bao("Đã xoá mẫu."); ve(); }); }, "nho do")),
        el("div", { class: "xem-tin" }, (m.buoc[0] || {}).noi_dung || ""),
        m.buoc.length > 1 ? el("div", { class: "mo", text: m.buoc.slice(1).map((b, i) => "Bước " + (i + 2) + ": sau " + b.sau_ngay + " ngày" + (b.gio ? ", từ " + b.gio : "") + (b.anh.length ? ", " + b.anh.length + " ảnh" : "")).join(" · ") }) : null))
        : el("p", { class: "phu", text: "Chưa có mẫu nào." }));
    $("trang").replaceChildren(dau, tk, ds, mau);
  }
  function soSua(t, k) {
    const i = el("input", { type: "number", min: 0, max: k === "tran_gui" ? 200 : 100, value: t[k], style: "width:70px" });
    i.addEventListener("change", () => suaTk(null, t, { [k]: Number(i.value) }));
    return i;
  }
  async function suaTk(nut, t, moi) {
    await lam(nut, async () => { await goi("api/tai-khoan", Object.assign({ conn_id: t.conn_id }, moi)); bao("Đã lưu."); ve(); });
  }

  // ======================= TẠO CHIẾN DỊCH =======================
  let BAN = null;          // bản xem trước
  let BUOC = [{ sau_ngay: 0, gio: "", noi_dung: "", anh: [] }];
  function veTao() {
    const tkChon = el("select", {}, TQ.tai_khoan.map((t) => el("option", { value: t.conn_id, text: t.ten })));
    const loai = el("select", {},
      el("option", { value: "tep", text: "Tệp Excel/CSV có số điện thoại (phải tra số ra Zalo)" }),
      el("option", { value: "nhom", text: "Thành viên một nhóm Zalo (không cần tra số)" }),
      el("option", { value: "hop_thu", text: "Khách đã nhắn riêng với tài khoản (không cần tra số)" }),
      el("option", { value: "loi_moi", text: "Người đang gửi lời mời kết bạn (không cần tra số)" }));
    const tep = el("input", { type: "file", accept: ".xlsx,.csv,.txt" });
    const nhom = el("select", {}, el("option", { value: "", text: "Chọn tài khoản trước" }));
    const ngay = el("input", { type: "number", min: 1, max: 365, value: 30, style: "width:90px" });
    const vungTep = o("Tệp danh sách (.xlsx hoặc .csv, cột số điện thoại, nên có cột họ tên và xưng hô)", tep);
    const vungNhom = o("Nhóm Zalo (lấy từ Hộp thư FRIDAY)", nhom);
    const vungNgay = o("Khách nhắn trong bao nhiêu ngày qua", ngay);
    const vungTk = o("Tài khoản Zalo", tkChon);
    async function napNhom() {
      const d = await lam(null, () => goi("api/nhom?conn_id=" + encodeURIComponent(tkChon.value)));
      nhom.replaceChildren(el("option", { value: "", text: d && d.nhom.length ? "Chọn nhóm" : "Không thấy nhóm nào trong Hộp thư" }),
        ...((d && d.nhom) || []).map((g) => el("option", { value: g.id, text: g.ten || g.id })));
    }
    function hien() {
      const l = loai.value;
      vungTep.hidden = l !== "tep"; vungNhom.hidden = l !== "nhom"; vungNgay.hidden = l !== "hop_thu"; vungTk.hidden = l === "tep";
      if (l === "nhom") napNhom();
    }
    loai.addEventListener("change", hien); tkChon.addEventListener("change", () => { if (loai.value === "nhom") napNhom(); });
    const ketQua = el("div", {});
    const nutXem = nutBam("Xem trước danh sách", (n) => lam(n, async () => {
      let d;
      if (loai.value === "tep") {
        const f = tep.files[0];
        if (!f) throw new Error("Chọn tệp trước.");
        if (f.size > 15 * 1024 * 1024) throw new Error("Tệp lớn quá 15 MB.");
        const b = new Uint8Array(await f.arrayBuffer());
        let s = ""; for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000));
        d = await goi("api/xem-truoc-tep", { ten: f.name, du_lieu: btoa(s) });
      } else {
        d = await goi("api/xem-truoc-nguon", { loai: loai.value, conn_id: tkChon.value, nhom_id: nhom.value,
          ten_nhom: nhom.selectedOptions[0] ? nhom.selectedOptions[0].textContent : "", ngay: Number(ngay.value) });
        d.conn_id = tkChon.value;
      }
      BAN = d; veXemTruoc(ketQua);
    }), "vang");
    $("trang").replaceChildren(
      muc("1. Chọn danh sách khách",
        "Máy tự làm sạch số, bỏ số trùng, bỏ khách đã nhắn ở chiến dịch khác hoặc đang nằm trong hàng đợi cũ của FRIDAY.",
        el("div", { class: "luoi" }, o("Nguồn khách", loai), vungTk, vungTep, vungNhom, vungNgay),
        el("div", { class: "hang", style: "margin-top:12px" }, nutXem)),
      ketQua);
    hien();
    if (BAN) veXemTruoc(ketQua);
  }

  function bangKhach(ds, cot) {
    return el("table", {}, el("thead", {}, el("tr", {}, cot.map((c) => el("th", { text: c[0] })))),
      el("tbody", {}, ds.map((k) => el("tr", {}, cot.map((c) => el("td", { text: typeof c[1] === "function" ? c[1](k) : (k[c[1]] ?? "") }))))));
  }

  function veXemTruoc(noi) {
    const b = BAN;
    const xh = Object.entries(b.dem_xung_ho || {}).map(([k, v]) => el("span", { class: "nhan", text: (k || "?") + ": " + v }));
    const tom = muc("2. Kết quả xem trước",
      (b.ten_nguon ? b.ten_nguon + " · " : "") + b.tong_dong + " dòng. " + b.so_moi + " khách sẽ vào chiến dịch, " + b.so_bo +
      " khách bỏ vì đã liên hệ, " + b.so_sai + " dòng số sai, " + (b.trung_trong_tep || 0) + " dòng trùng số trong tệp.",
      el("div", { class: "dem" }, xh),
      b.so_moi ? el("div", {}, el("h3", { text: "Khách sẽ vào chiến dịch (" + Math.min(30, b.so_moi) + " dòng đầu)" }),
        bangKhach(b.mau_moi, [["Dòng", "dong"], ["Họ tên", "ten"], ["Số", "sdt"], ["Tên Zalo", "zalo_ten"], ["Xưng hô", "xung_ho"], ["Tên gọi", "ten_goi"]])) : null,
      b.so_bo ? el("div", {}, el("h3", { text: "Khách bỏ ra (đã liên hệ)" }),
        bangKhach(b.mau_bo, [["Họ tên", "ten"], ["Số", "sdt"], ["Vì sao", "ly_do"]])) : null,
      b.so_sai ? el("div", {}, el("h3", { text: "Dòng số sai" }), bangKhach(b.mau_sai, [["Dòng", "dong"], ["Giá trị", "gia_tri"], ["Vì sao", "ly_do"]])) : null,
      el("p", { class: "phu", text: "Xưng hô \"anh chị\" là khách không rõ tên hoặc không đoán được giới tính: máy chào \"anh chị\" và không gọi tên. Muốn chính xác hơn, thêm cột \"Xưng hô\" (anh/chị/cô/chú) vào tệp rồi tải lại." }));
    if (!b.so_moi) { noi.replaceChildren(tom); return; }

    const ten = el("input", { type: "text", placeholder: "Ví dụ: VDM SAPA lô 2", style: "min-width:280px" });
    const tkHop = TQ.tai_khoan.map((t) => el("label", { class: "hop" },
      el("input", { type: "checkbox", value: t.conn_id, checked: b.nguon === "tep" ? TQ.tai_khoan.length === 1 : t.conn_id === b.conn_id, disabled: b.nguon !== "tep" }), t.ten));
    const ketBan = el("input", { type: "checkbox", checked: b.nguon === "tep" });
    const loiMoi = el("input", { type: "text", maxlength: 150, style: "min-width:360px", value: "" });
    const kiemCu = el("input", { type: "checkbox", checked: true });
    const vungBuoc = el("div", {});
    const xemTin = el("div", {});
    function veBuoc() {
      vungBuoc.replaceChildren(...BUOC.map((bc, i) => {
        const nd = el("textarea", { value: bc.noi_dung, placeholder: "Chào {xung_ho} {ten} ạ, em là ..." });
        nd.addEventListener("input", () => { bc.noi_dung = nd.value; });
        const sau = el("input", { type: "number", min: i ? 1 : 0, max: 60, value: bc.sau_ngay, style: "width:80px", disabled: i === 0 });
        sau.addEventListener("change", () => { bc.sau_ngay = Number(sau.value); });
        const gio = el("input", { type: "time", value: bc.gio, disabled: i === 0 });
        gio.addEventListener("change", () => { bc.gio = gio.value; });
        const anh = el("textarea", { value: (bc.anh || []).join("\n"), style: "min-height:52px", placeholder: "Thiên Phúc - PTM/tai-san-goc/phoi-canh-drive/IMG_0396.JPG" });
        anh.addEventListener("input", () => { bc.anh = anh.value.split("\n").map((x) => x.trim()).filter(Boolean); });
        return el("div", { class: "buoc" },
          el("div", { class: "hang" }, el("b", { text: "Bước " + (i + 1) }),
            i ? el("span", { class: "mo", text: "gửi sau ngày nhận tin đầu" }) : el("span", { class: "mo", text: "gửi ngay khi tới lượt" }),
            i ? o("Số ngày", sau) : null, i ? o("Từ giờ (bỏ trống: giờ nào cũng được)", gio) : null,
            i ? nutBam("Bỏ bước này", () => { BUOC.splice(i, 1); veBuoc(); }, "nho do") : null),
          o("Lời tin. Chỗ thay: {xung_ho} {Xung_ho} {ten} {ho_ten} {rieng}", nd),
          o("Ảnh gửi kèm sau lời tin (đường dẫn trong não FRIDAY, mỗi dòng một ảnh, .jpg/.png)", anh));
      }), BUOC.length < 10 ? nutBam("Thêm bước", () => { BUOC.push({ sau_ngay: (BUOC[BUOC.length - 1].sau_ngay || 0) + 1, gio: "19:00", noi_dung: "", anh: [] }); veBuoc(); }, "phu-nut") : null);
    }
    veBuoc();
    const nutXemTin = nutBam("Xem lời tin của 3 khách đầu", (n) => lam(n, async () => {
      const ra = [];
      for (const k of b.mau_moi.slice(0, 3)) {
        const d = await goi("api/xem-tin", { buoc: BUOC, khach: k });
        ra.push(el("div", {}, el("b", { text: (k.ten || k.zalo_ten || k.sdt) + " (" + k.xung_ho + ")" }),
          d.tin.map((t, i) => el("div", { class: "xem-tin" }, "Bước " + (i + 1) + ": " + t))));
      }
      xemTin.replaceChildren(...ra);
    }), "phu-nut");
    const nutTao = nutBam("Tạo chiến dịch (nháp)", (n) => lam(n, async () => {
      const tk = tkHop.map((l) => l.querySelector("input")).filter((x) => x.checked).map((x) => x.value);
      const d = await goi("api/tao", { ma: b.ma, ten: ten.value, tai_khoan: tk, ket_ban: ketBan.checked, loi_moi: loiMoi.value,
        kiem_cu: kiemCu.checked, buoc: BUOC });
      BAN = null; BUOC = [{ sau_ngay: 0, gio: "", noi_dung: "", anh: [] }];
      bao("Đã tạo chiến dịch nháp. Xem lại rồi bấm Duyệt và chạy."); theHienTai = "tong"; ve(d.id);
    }), "vang");
    noi.replaceChildren(tom, muc("3. Soạn chiến dịch",
      "Tạo xong là bản NHÁP: máy chưa gửi gì cho tới khi anh bấm \"Duyệt và chạy\" trong trang chiến dịch.",
      el("div", { class: "luoi" }, o("Tên chiến dịch", ten)),
      el("h3", { text: "Tài khoản gửi" + (b.nguon === "tep" ? " (chọn nhiều thì máy chia khách cho các tài khoản)" : " (nguồn này chỉ gửi được bằng đúng tài khoản đã thấy khách)") }),
      el("div", { class: "hang" }, tkHop),
      el("h3", { text: "Các bước tin" }), vungBuoc,
      el("h3", { text: "Tuỳ chọn" }),
      el("div", { class: "hang" }, el("label", { class: "hop" }, ketBan, "Gửi lời mời kết bạn sau tin đầu (chỉ khi tin đầu tới được)")),
      el("div", { class: "hang", style: "margin-top:6px" }, o("Lời nhắn kèm lời mời kết bạn (tối đa 150 ký tự)", loiMoi)),
      el("div", { class: "hang", style: "margin-top:6px" }, el("label", { class: "hop" }, kiemCu,
        "Khách đã từng nhắn với tài khoản gửi: không gửi, để anh xem trước")),
      el("div", { class: "hang", style: "margin-top:14px" }, nutXemTin, nutTao), xemTin));
  }

  // ======================= MỘT CHIẾN DỊCH =======================
  let LOC = "";
  async function veChienDich(id, luot) {
    const c = await lam(null, () => goi("api/chien-dich?id=" + id + "&loc=" + encodeURIComponent(LOC)));
    if (!c || (luot && luot !== luotVe)) return;
    const viec = (v, hoi) => (n) => { if (hoi && !confirm(hoi)) return; lam(n, async () => { await goi("api/trang-thai", { id: c.id, viec: v }); bao("Đã cập nhật."); ve(c.id); }); };
    const nut = [];
    if (c.trang_thai === "nhap" || c.trang_thai === "tam_dung")
      nut.push(nutBam(c.trang_thai === "nhap" ? "Duyệt và chạy" : "Chạy tiếp",
        viec("duyet_chay", "Máy sẽ bắt đầu nhắn Zalo cho " + c.tong + " khách theo đúng các bước dưới đây. Anh đã đọc kỹ lời tin chưa?"), "vang"));
    if (c.trang_thai === "chay") nut.push(nutBam("Tạm dừng", viec("tam_dung"), "phu-nut"));
    if (c.trang_thai === "nhap" || c.trang_thai === "tam_dung") nut.push(nutBam("Dừng hẳn", viec("huy", "Dừng hẳn chiến dịch này? Không chạy lại được."), "do"));
    const xuat = el("a", { class: "nut phu-nut", href: BASE + "api/xuat?id=" + c.id, style: "text-decoration:none;padding:7px 14px;border:1px solid var(--muc);border-radius:8px;color:var(--muc)" }, "Tải báo cáo (CSV)");
    const dem = Object.entries(c.dem || {}).map(([k, v]) => el("button", { class: "nut nho " + (LOC === k ? "" : "phu-nut"), type: "button",
      onclick: () => { LOC = LOC === k ? "" : k; ve(c.id); } }, (TQ.trang_thai_khach[k] || k) + ": " + v));
    const tenTk = (id) => (TQ.tai_khoan.find((t) => t.conn_id === id) || {}).ten || id;
    const dau = muc(c.ten, c.trang_thai_chu + " · tài khoản: " + c.tai_khoan.map(tenTk).join(", ") +
      (c.duyet_luc ? " · duyệt lúc " + luc(c.duyet_luc) : " · chưa duyệt") + (c.ghi_chu ? " · " + c.ghi_chu : ""),
      el("div", { class: "hang" }, nutBam("← Tổng quan", () => { LOC = ""; ve(); }, "phu-nut"), nut, xuat),
      el("h3", { text: "Tiến độ" }),
      oTienDo(c.tien_do),
      el("h3", { text: "Lọc khách theo trạng thái" }),
      el("div", { class: "dem" }, dem),
      el("h3", { text: "Các bước" }),
      c.buoc.map((b, i) => el("div", { class: "buoc" },
        el("b", { text: "Bước " + (i + 1) + (i ? " · sau " + b.sau_ngay + " ngày" + (b.gio ? ", từ " + b.gio : "") : " · gửi đầu tiên") }),
        el("div", { class: "xem-tin" }, b.noi_dung), b.anh.length ? el("div", { class: "mo", text: "Ảnh: " + b.anh.join(", ") }) : null)),
      el("p", { class: "mo", text: (c.ket_ban ? "Gửi lời mời kết bạn sau tin đầu: \"" + c.loi_moi + "\"" : "Không gửi lời mời kết bạn") +
        (c.kiem_cu ? " · khách cũ để anh xem trước" : "") }),
      c.mau_khop ? el("p", { class: "mo", text: "Lời tin đúng mẫu đã duyệt: " + c.mau_khop.ten + " (trợ lý được cho chạy theo lệnh của anh)." })
        : el("div", { class: "hang" }, el("span", { class: "mo", text: "Lời tin này chưa là mẫu đã duyệt: trợ lý không tự cho chạy." }),
          nutBam("Lưu lời tin làm mẫu đã duyệt", (n) => {
            const ten = prompt("Tên mẫu (trợ lý tìm mẫu theo tên này):", c.ten);
            if (ten) lam(n, async () => { await goi("api/luu-mau", { id: c.id, ten }); bao("Đã lưu mẫu. Trợ lý dùng được mẫu này."); ve(c.id); });
          }, "nho phu-nut")),
      (c.trang_thai === "nhap" || c.trang_thai === "tam_dung") ? veSua(c) : null);
    const bang = muc("Khách" + (LOC ? " · " + (TQ.trang_thai_khach[LOC] || LOC) : ""), "Tối đa 500 dòng; tải báo cáo để xem đủ.",
      el("table", {}, el("thead", {}, el("tr", {}, ["#", "Khách", "Số", "Tên Zalo", "Trạng thái", "Bước", "Gửi cuối", "Ghi chú", ""].map((x) => el("th", { text: x })))),
        el("tbody", {}, c.khach.map((k) => el("tr", {},
          el("td", { class: "so", text: k.thu_tu }), el("td", { text: (k.xung_ho || "") + " " + (k.ten || "") }), el("td", { text: k.sdt }),
          el("td", { text: k.zalo_ten }), el("td", {}, nhanTT(k.trang_thai)), el("td", { class: "so", text: k.da_gui + "/" + c.buoc.length }),
          el("td", { text: luc(k.gui_cuoi) }), el("td", { class: "mo", text: [k.ly_do, k.ket_ban].filter(Boolean).join(" · ") }),
          el("td", {},
            k.trang_thai === "cho_anh" && !k.da_gui ? ((k.ly_do || "").startsWith("Gửi quá giờ chờ")
              ? nutBam("Tin chưa tới, cho gửi", (n) => { if (confirm("Lần gửi trước quá giờ chờ nên có thể khách ĐÃ nhận tin.\n\nAnh đã mở Zalo của tài khoản gửi, xem cuộc chat với khách này và chắc chắn tin CHƯA tới chưa? Chỉ bấm OK khi chắc chắn, nếu không khách sẽ nhận tin hai lần.")) suaKhach(n, c.id, k.id, "cho_gui", { da_kiem_zalo: true }); }, "nho phu-nut")
              : nutBam("Cho gửi", (n) => suaKhach(n, c.id, k.id, "cho_gui"), "nho phu-nut")) : null,
            ["cho_tra", "cho_gui", "dang_cham", "cho_anh"].includes(k.trang_thai) ? nutBam("Bỏ", (n) => suaKhach(n, c.id, k.id, "bo"), "nho do") : null))))));
    const nk = muc("Nhật ký gần đây", "", el("table", {}, el("tbody", {}, c.su_kien.map((s) => el("tr", {},
      el("td", { text: luc(s.luc) }), el("td", { text: s.loai }), el("td", {}, s.ok ? el("span", { class: "nhan xanh", text: "được" }) : el("span", { class: "nhan do", text: "lỗi" })),
      el("td", { class: "mo", text: s.chi_tiet }))))));
    $("trang").replaceChildren(dau, bang, nk);
  }
  async function suaKhach(nut, cdId, id, viec, them) { await lam(nut, async () => { await goi("api/sua-khach", Object.assign({ id, viec }, them || {})); ve(cdId); }); }

  function veSua(c) {
    const buoc = c.buoc.map((b) => Object.assign({}, b));
    const vung = el("div", {});
    function veB() {
      vung.replaceChildren(...buoc.map((b, i) => {
        const nd = el("textarea", { value: b.noi_dung }); nd.addEventListener("input", () => { b.noi_dung = nd.value; });
        const sau = el("input", { type: "number", value: b.sau_ngay, style: "width:80px", disabled: i === 0 }); sau.addEventListener("change", () => { b.sau_ngay = Number(sau.value); });
        const gio = el("input", { type: "time", value: b.gio, disabled: i === 0 }); gio.addEventListener("change", () => { b.gio = gio.value; });
        const anh = el("textarea", { value: b.anh.join("\n"), style: "min-height:52px" }); anh.addEventListener("input", () => { b.anh = anh.value.split("\n").map((x) => x.trim()).filter(Boolean); });
        return el("div", { class: "buoc" }, el("div", { class: "hang" }, el("b", { text: "Bước " + (i + 1) }), i ? o("Số ngày", sau) : null, i ? o("Từ giờ", gio) : null,
          i ? nutBam("Bỏ", () => { buoc.splice(i, 1); veB(); }, "nho do") : null), o("Lời tin", nd), o("Ảnh (mỗi dòng một ảnh)", anh));
      }), nutBam("Thêm bước", () => { buoc.push({ sau_ngay: (buoc[buoc.length - 1].sau_ngay || 0) + 1, gio: "19:00", noi_dung: "", anh: [] }); veB(); }, "phu-nut"));
    }
    veB();
    const d = el("details", {}, el("summary", { text: "Sửa các bước (sửa xong phải duyệt lại)" }), vung,
      nutBam("Lưu các bước", (n) => lam(n, async () => { await goi("api/sua-chien-dich", { id: c.id, buoc }); bao("Đã lưu. Duyệt lại để chạy."); ve(c.id); }), "vang"));
    return d;
  }

  // ======================= CÀI ĐẶT =======================
  function veCaiDat() {
    const cd = TQ.cai_dat;
    const f = {
      gio_bat_dau: el("input", { type: "time", value: cd.gio_bat_dau }), gio_ket_thuc: el("input", { type: "time", value: cd.gio_ket_thuc }),
      cach_tin_min: el("input", { type: "number", min: 45, value: cd.cach_tin_min }), cach_tin_max: el("input", { type: "number", min: 45, value: cd.cach_tin_max }),
      lo_tra: el("input", { type: "number", min: 1, max: 20, value: cd.lo_tra }), cach_tra_phut: el("input", { type: "number", min: 15, value: cd.cach_tra_phut }),
    };
    const cn = el("input", { type: "checkbox", checked: !!cd.nghi_chu_nhat });
    $("trang").replaceChildren(muc("Cài đặt chung",
      "Áp dụng cho mọi tài khoản. Trần tin và trần tra số mỗi ngày chỉnh riêng từng tài khoản ở trang Tổng quan. Zalo chặn tra số khi tra dồn: nên giữ 5 số một lần, cách 90 phút trở lên.",
      el("div", { class: "luoi" }, o("Bắt đầu gửi lúc", f.gio_bat_dau), o("Ngừng gửi lúc", f.gio_ket_thuc),
        o("Cách nhau tối thiểu (giây)", f.cach_tin_min), o("Cách nhau tối đa (giây)", f.cach_tin_max),
        o("Số điện thoại tra một lần", f.lo_tra), o("Cách nhau giữa hai lần tra (phút)", f.cach_tra_phut)),
      el("div", { class: "hang", style: "margin-top:10px" }, el("label", { class: "hop" }, cn, "Nghỉ Chủ nhật")),
      el("div", { class: "hang", style: "margin-top:14px" }, nutBam("Lưu cài đặt", (n) => lam(n, async () => {
        const d = { nghi_chu_nhat: cn.checked };
        for (const [k, i] of Object.entries(f)) d[k] = i.type === "number" ? Number(i.value) : i.value;
        await goi("api/cai-dat", d); bao("Đã lưu cài đặt."); ve();
      }), "vang"))));
  }

  ve();
})();
