/* DatCarPlay CRM bản 2 - trang của anh Đạt và đội.
 * KHÔNG đăng nhập (anh Việt Anh chốt 10/12/2026: ai có link đều xem được). Link có dạng .../friday-datcarplay/#<khoá>:
 * phần sau "#" không bao giờ gửi lên máy chủ khi mở trang; trang đọc khoá rồi gửi trong header Authorization.
 * Khoá sửa: xem và sửa. Khoá xem: chỉ xem.
 * An toàn: KHÔNG dùng innerHTML ở đâu cả (tên khách, tên Zalo do người ngoài gõ). Mọi chữ vẽ bằng textContent qua el(). */
"use strict";
(function () {
  const BASE = "/ext/friday-datcarplay/";
  const KHOA_LUU = "dcp.khoa";
  const S = {
    khoa: "", toi: null, tab: "khach", loc: "tat_ca", q: "", ds: [], dem: {}, cid: 0, them: false, cuon: 0,
    ky: "hom_nay", tu: "", den: "", hen: null,
  };
  const LOC = [["tat_ca", "Tất cả"], ["cho_ma", "Chờ mã"], ["chua_cai", "Chưa cài"], ["chua_thu", "Chưa thu tiền"],
    ["da_thu", "Đã thu"], ["an", "Đã ẩn"]];

  // ---------- tiện ích ----------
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
    for (const c of con.flat()) {
      if (c === null || c === undefined || c === false) continue;
      e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    }
    return e;
  }
  const $ = (id) => document.getElementById(id);
  function dat(nut, ...con) {
    nut.replaceChildren(...con.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false && x !== ""));
  }
  const sua = () => !!(S.toi && S.toi.quyen === "sua");
  const tien = (n) => (n === null || n === undefined) ? "?" : new Intl.NumberFormat("vi-VN").format(n) + " đ";
  function ngayVn(iso) {
    if (!iso) return "";
    const [y, m, d] = String(iso).split("-");
    return d + "/" + m + "/" + y;
  }
  function luc(ts) {
    if (!ts) return "";
    const d = new Date(ts * 1000), h = (n) => String(n).padStart(2, "0");
    return h(d.getHours()) + ":" + h(d.getMinutes()) + " " + h(d.getDate()) + "/" + h(d.getMonth() + 1) + "/" + d.getFullYear();
  }
  let henBao = null;
  function bao(chu, loi) {
    const b = $("thong-bao");
    b.textContent = chu; b.className = "thong-bao" + (loi ? " loi" : ""); b.hidden = false;
    clearTimeout(henBao); henBao = setTimeout(() => { b.hidden = true; }, loi ? 5000 : 2600);
  }
  async function chep(chu) {
    try { await navigator.clipboard.writeText(chu); bao("Đã chép."); }
    catch (e) { bao("Không chép được, giữ ngón tay trên chữ để chép tay.", true); }
  }

  function docKhoa() {
    let h = "";
    try { h = decodeURIComponent((location.hash || "").replace(/^#/, "")).trim(); } catch (e) { h = ""; }
    if (/^[A-Za-z0-9_\-]{20,100}$/.test(h)) {
      try { localStorage.setItem(KHOA_LUU, h); } catch (e) { /* bỏ qua */ }
      return h;
    }
    try { return localStorage.getItem(KHOA_LUU) || ""; } catch (e) { return ""; }
  }

  async function goi(duong, opts) {
    const o = Object.assign({ method: "GET" }, opts || {});
    const h = { "Authorization": "Bearer " + S.khoa };
    if (o.body !== undefined) { h["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
    o.headers = h; o.credentials = "omit"; o.cache = "no-store";
    let r;
    try { r = await fetch(BASE + duong, o); } catch (e) { throw new Error("Mất kết nối mạng, thử lại."); }
    let d = {};
    try { d = await r.json(); } catch (e) { d = {}; }
    if (r.status === 401) {
      try { localStorage.removeItem(KHOA_LUU); } catch (e) { /* bỏ qua */ }
      veCanLink(d.loi);
      throw new Error(d.loi || "Link không đúng.");
    }
    if (!r.ok) throw new Error(d.loi || ("Lỗi " + r.status));
    return d;
  }

  // ---------- chưa có link ----------
  function veCanLink(loi) {
    clearInterval(S.hen); S.toi = null;
    dat($("goc"), el("div", { class: "dang-nhap" },
      el("div", { class: "logo-chu" }, "Dat", el("b", {}, "CarPlay"), " CRM"),
      el("p", { class: "phu", text: "Quản lý khách cài CarPlay" }),
      el("p", { class: "loi", role: "alert", text: loi || "Mở trang bằng đúng link anh Đạt gửi (link có phần sau dấu #)." })));
  }

  // ---------- khung ----------
  async function batDau() {
    clearInterval(S.hen);
    S.khoa = docKhoa();
    if (!S.khoa) { veCanLink(); return; }
    try { S.toi = await goi("api/toi"); } catch (e) { if (!S.toi) veCanLink(e.message); return; }
    veKhung();
    await moTab(S.tab === "cai-dat" && !sua() ? "khach" : S.tab);
    S.hen = setInterval(() => {
      if (document.visibilityState === "visible" && S.tab === "khach" && !S.cid && !S.them) taiDs(true);
    }, 30000);
  }

  function veKhung() {
    const tab = (ma, nhan) => el("button", { role: "tab", "aria-selected": String(S.tab === ma), id: "tab-" + ma,
      onclick: () => moTab(ma) }, nhan);
    dat($("goc"),
      el("header", { class: "thanh-tren" },
        el("div", { class: "dong1" },
          el("div", { class: "logo-chu" }, "Dat", el("b", {}, "CarPlay")),
          sua() ? null : el("span", { class: "the", text: "Chỉ xem" })),
        el("nav", { class: "tab", role: "tablist" }, tab("khach", "Khách"), tab("doanh-thu", "Doanh thu"),
          tab("sales", "Sales"), sua() ? tab("cai-dat", "Cài đặt") : null)),
      el("main", { id: "than", class: "than" }));
  }

  async function moTab(ma) {
    S.tab = ma; S.cid = 0; S.them = false;
    document.querySelectorAll(".tab button").forEach((b) => b.setAttribute("aria-selected", String(b.id === "tab-" + ma)));
    const than = $("than"); than.className = "than";
    try {
      if (ma === "khach") { veKhach(); await taiDs(); }
      else if (ma === "doanh-thu") await veDoanhThu();
      else if (ma === "sales") await veSales();
      else if (ma === "cai-dat") await veCaiDat();
    } catch (e) { bao(e.message, true); }
  }

  // ---------- khách ----------
  function linkBot(nhan) {
    const lk = (S.toi.cai_dat || {}).link_bot;
    if (!lk) return null;
    return el("div", { class: "link-bot" },
      el("span", { class: "chu-phu", text: nhan }),
      el("span", { class: "chon-het", text: lk }),
      el("button", { class: "nut nut-nho", type: "button", onclick: () => chep(lk) }, "Chép"));
  }

  const cheDoNhom = () => !!((S.toi || {}).bot || {}).nhom_conv;
  const nguonChu = (k) => k.nguon === "nhom" ? "Sales " + (k.sales_ten || "") + " gửi trong nhóm Zalo" :
    k.nguon === "bot" ? "Sales " + (k.sales_ten || "") + " gửi qua bot" : "Nhập tay trên CRM";

  function bangBot() {
    const b = S.toi.bot || {};
    const canh = [];
    if (b.nhom_conv) {
      if (!b.doc_nhom) canh.push("CRM đang không đọc được nhóm Zalo nhận mã. Nhờ anh Việt Anh kiểm tra.");
    } else if (!b.co_token) {
      canh.push("Chưa nối nhóm Zalo nhận mã: khách sales gửi chưa tự vào CRM.");
    } else {
      if (!b.dang_chay) canh.push("ZaloBot đang không chạy. Nhờ anh Việt Anh kiểm tra.");
      if (!b.co_chuong_trinh) canh.push("Chưa cài chương trình tính mã: khách sales gửi sẽ nằm ở mục Chờ mã.");
    }
    return el("div", { class: "dau-ds" }, canh.map((c) => el("div", { class: "canh-bao", text: c })),
      cheDoNhom() ? null : linkBot("Link bot cho sales: "));
  }

  function veKhach() {
    const than = $("than");
    const tim = el("input", { type: "search", placeholder: "Tìm tên, số điện thoại, VIN, mã", value: S.q,
      "aria-label": "Tìm khách" });
    let henTim = null;
    tim.addEventListener("input", () => { clearTimeout(henTim); henTim = setTimeout(() => { S.q = tim.value; taiDs(); }, 300); });
    dat(than,
      el("section", { class: "cot-ds" },
        bangBot(),
        el("div", { class: "tim" }, el("div", { class: "hang-tim" }, tim,
          sua() ? el("button", { class: "nut nut-chinh", type: "button", onclick: moThem }, "+ Thêm") : null)),
        el("div", { class: "chip-loc", id: "chip-loc" }),
        el("ul", { class: "ds", id: "ds" })),
      el("section", { class: "cot-chat", id: "ct" }));
  }

  async function taiDs(lang) {
    try {
      const d = await goi("api/ca?loc=" + encodeURIComponent(S.loc) + "&q=" + encodeURIComponent(S.q));
      S.ds = d.ds; S.dem = d.dem;
      veChip(); veDs();
    } catch (e) { if (!lang) bao(e.message, true); }
  }

  function veChip() {
    const c = $("chip-loc"); if (!c) return;
    dat(c, LOC.map(([ma, nhan]) => el("button", { type: "button", "aria-pressed": String(S.loc === ma),
      onclick: () => { S.loc = ma; taiDs(); } }, nhan, el("span", { class: "so", text: String(S.dem[ma] || 0) }))));
  }

  function theMa(k) {
    if (k.ma_tt === "co") return el("span", { class: "the co", text: "Có mã" });
    if (k.ma_tt === "loi") return el("span", { class: "the loi-the", text: "Lỗi mã" });
    return el("span", { class: "the nhac", text: "Chờ mã" });
  }
  function theKetQua(k) {
    if (k.ket_qua === "da_cai") return el("span", { class: "the co", text: "Đã cài" });
    if (k.ket_qua === "that_bai") return el("span", { class: "the loi-the", text: "Không cài được" });
    return el("span", { class: "the", text: "Chưa cài" });
  }
  function theThu(k) {
    if (k.da_thu) return el("span", { class: "the co", text: "Đã thu" + (k.so_tien ? " " + tien(k.so_tien) : "") });
    if (k.ket_qua === "da_cai") return el("span", { class: "the nhac", text: "Chưa thu tiền" });
    return null;
  }

  function veDs() {
    const ul = $("ds"); if (!ul) return;
    if (!S.ds.length) {
      dat(ul, el("li", { class: "trong", text: S.q ? "Không thấy khách nào khớp." :
        (cheDoNhom() ? "Chưa có khách. Sales gửi tên khách, số điện thoại, VIN, đời xe vào nhóm Zalo nhận mã là khách hiện ở đây."
          : "Chưa có khách. Sales nhắn bot tên khách, số điện thoại, VIN, đời xe là khách hiện ở đây.") }));
      return;
    }
    dat(ul, S.ds.map((k) => el("li", {},
      el("button", { class: "dong-khach", type: "button", "aria-current": String(S.cid === k.id), onclick: () => moCt(k.id) },
        el("div", { class: "hang1" },
          el("span", { class: "ten", text: k.ten || "(chưa có tên)" }),
          el("span", { class: "gio", text: ngayVn(k.ngay) })),
        el("div", { class: "cuoi", text: [k.sdt, k.xe, k.vin].filter(Boolean).join(" · ") || "Chưa có thông tin" }),
        el("div", { class: "dai" }, theMa(k), theKetQua(k), theThu(k),
          k.sales_ten ? el("span", { class: "the", text: (k.nguon === "bot" || k.nguon === "nhom" ? "Sales: " : "") + k.sales_ten }) : null)))));
  }

  // ---------- chi tiết / thêm khách ----------
  // Điện thoại: chi tiết thay chỗ danh sách. Nhớ chỗ đang cuộn để quay lại đúng chỗ.
  const motCot = () => window.matchMedia("(max-width: 899px)").matches;
  function nhoCuon() { if (!S.cid && !S.them) S.cuon = window.scrollY; }
  function moThem() { nhoCuon(); S.them = true; S.cid = 0; veForm(null); veDs(); if (motCot()) window.scrollTo(0, 0); }
  function moCt(id) {
    nhoCuon();
    S.them = false; S.cid = id;
    const k = S.ds.find((x) => x.id === id);
    if (k) veForm(k);
    veDs();
    if (motCot()) window.scrollTo(0, 0);
  }
  function dongCt() {
    S.cid = 0; S.them = false;
    $("than").className = "than";
    const ct = $("ct"); if (ct) dat(ct);
    veDs();
    if (motCot()) window.scrollTo(0, S.cuon || 0);
  }

  function o(nhan, nut, phu) {
    return el("label", { class: "o" + (phu ? " " + phu : "") }, el("span", { text: nhan }), nut);
  }

  function veForm(k) {
    const ct = $("ct"); if (!ct) return;
    $("than").className = "than co-chat";
    const moi = !k;
    k = k || {};
    const khoa = !sua();
    const lc = S.toi.lua_chon;
    const giaBan = S.toi.cai_dat.gia_ban;
    const f = {
      ten: el("input", { type: "text", value: k.ten || "", maxlength: "80", disabled: khoa }),
      sdt: el("input", { type: "tel", value: k.sdt || "", inputmode: "tel", disabled: khoa }),
      dong_xe: el("select", { disabled: khoa }, el("option", { value: "" }, "Chưa rõ"),
        lc.dong_xe.map((x) => el("option", { value: x, selected: k.dong_xe === x ? "selected" : null }, x))),
      nam_xe: el("input", { type: "number", value: k.nam_xe || "", min: "2000", max: "2030", inputmode: "numeric", disabled: khoa }),
      vin: el("input", { type: "text", value: k.vin || "", maxlength: "25", autocapitalize: "characters", spellcheck: "false", disabled: khoa }),
      so_tien: el("input", { type: "text", value: k.so_tien === null || k.so_tien === undefined ? "" : String(k.so_tien),
        inputmode: "numeric", placeholder: giaBan ? String(giaBan) : "đồng", disabled: khoa }),
      da_thu: el("input", { type: "checkbox", checked: !!k.da_thu, disabled: khoa }),
      ngay_thu: el("input", { type: "date", value: k.ngay_thu || "", disabled: khoa }),
      ngay_cai: el("input", { type: "date", value: k.ngay_cai || "", disabled: khoa }),
      ghi_chu: el("textarea", { rows: "2", maxlength: "1000", disabled: khoa }, k.ghi_chu || ""),
    };
    let ketQua = k.ket_qua || "chua_cai";
    const doan = el("div", { class: "doan", role: "group", "aria-label": "Kết quả cài" });
    const veDoan = () => dat(doan, Object.entries(lc.ket_qua).map(([ma, nhan]) => el("button", { type: "button",
      "aria-pressed": String(ketQua === ma), disabled: khoa, onclick: () => { ketQua = ma; veDoan(); } }, nhan)));
    veDoan();
    const maTay = moi ? el("input", { type: "text", maxlength: "500", placeholder: "Để trống nếu chưa có" }) : null;
    const tinhLuon = moi && S.toi.bot.co_chuong_trinh ? el("input", { type: "checkbox", checked: true }) : null;

    let hopMa = null;
    if (!moi) {
      const nutTinh = sua() && k.ma_tt !== "co" && k.vin ? el("button", { class: "nut nut-chinh nut-nho", type: "button",
        onclick: async () => {
          try {
            const r = await goi("api/cap-ma", { method: "POST", body: { id: k.id } });
            capNhat(r); bao(r.ma_tt === "co" ? "Đã tính mã." : "Chưa tính được mã.", r.ma_tt !== "co");
          } catch (e) { bao(e.message, true); }
        } }, "Tính mã") : null;
      hopMa = el("div", { class: "hop-ma" + (k.ma_tt === "co" ? "" : " cho") },
        el("div", { class: "nhan-ma", text: k.ma_tt === "co" ? "Mã kích hoạt" : (k.ma_tt === "loi" ? "Lỗi tính mã" : "Chờ mã") }),
        k.ma ? el("div", { class: "gia-tri-ma", text: k.ma }) : null,
        k.ma_loi && k.ma_tt !== "co" ? el("div", { class: "chu-phu", text: k.ma_loi }) : null,
        el("div", { class: "hang-nut" },
          k.ma ? el("button", { class: "nut nut-nho", type: "button", onclick: () => chep(k.ma) }, "Chép mã") : null,
          nutTinh),
        k.ma_cu ? el("div", { class: "chu-phu cach-tren", text: "Mã cũ (trước khi đổi VIN): " + k.ma_cu }) : null);
    }

    const nutLuu = el("button", { class: "nut nut-chinh", type: "submit" }, moi ? "Thêm khách" : "Lưu");
    const form = el("form", { class: "ho-so", onsubmit: async (ev) => {
      ev.preventDefault(); if (khoa) return;
      const d = { ten: f.ten.value, sdt: f.sdt.value, dong_xe: f.dong_xe.value, nam_xe: f.nam_xe.value, vin: f.vin.value,
        ket_qua: ketQua, so_tien: f.so_tien.value, da_thu: f.da_thu.checked, ngay_thu: f.ngay_thu.value,
        ngay_cai: f.ngay_cai.value, ghi_chu: f.ghi_chu.value };
      nutLuu.disabled = true;
      try {
        if (moi) {
          if (maTay && maTay.value.trim()) d.ma = maTay.value.trim();
          if (tinhLuon && tinhLuon.checked) d.cap_ma = true;
          const r = await goi("api/them-ca", { method: "POST", body: d });
          bao("Đã thêm khách."); S.them = false; S.loc = "tat_ca"; S.q = ""; await taiDs(); moCt(r.id);
        } else {
          d.id = k.id;
          const r = await goi("api/luu-ca", { method: "POST", body: d });
          bao("Đã lưu."); capNhat(r);
        }
      } catch (e) { bao(e.message, true); nutLuu.disabled = false; }
    } },
      hopMa,
      el("div", { class: "luoi" },
        o("Tên khách", f.ten, "rong"), o("VIN", f.vin, "rong o-vin"),
        o("Số điện thoại", f.sdt), o("Đời xe (năm)", f.nam_xe), o("Dòng xe", f.dong_xe, "rong"),
        el("div", { class: "o rong" }, el("span", { text: "Kết quả cài" }), doan),
        o("Số tiền thu (đồng)", f.so_tien), el("label", { class: "hop-kiem" }, f.da_thu, el("span", { text: "Đã thu tiền" })),
        o("Ngày thu", f.ngay_thu), o("Ngày cài", f.ngay_cai),
        maTay ? o("Mã (nếu đã có sẵn)", maTay, "rong") : null,
        tinhLuon ? el("label", { class: "hop-kiem rong" }, tinhLuon, el("span", { text: "Tính mã luôn nếu có VIN" })) : null,
        o("Ghi chú", f.ghi_chu, "rong")),
      khoa ? null : el("div", { class: "hang-nut cach-tren" }, nutLuu, el("span", { class: "gian" }),
        moi ? null : el("button", { class: "nut nut-trong", type: "button", onclick: async () => {
          try {
            const r = await goi("api/an", { method: "POST", body: { id: k.id, an: !k.an } });
            bao(r.an ? "Đã ẩn khách." : "Đã hiện lại."); dongCt(); await taiDs();
          } catch (e) { bao(e.message, true); }
        } }, k.an ? "Hiện lại" : "Ẩn khách")),
      moi ? null : el("p", { class: "chu-phu cach-tren", text:
        nguonChu(k) + " lúc " + luc(k.tao_luc) +
        (k.ma_luc ? ". Cấp mã lúc " + luc(k.ma_luc) : "") + "." }));

    dat(ct,
      el("div", { class: "dau-chat" },
        el("button", { class: "nut nut-trong nut-lui", type: "button", "aria-label": "Quay lại", onclick: dongCt }, "←"),
        el("span", { class: "ten", text: moi ? "Thêm khách" : (k.ten || "(chưa có tên)") }),
        el("button", { class: "nut nut-trong nut-nho", type: "button", onclick: dongCt }, "Đóng")),
      form);
    ct.scrollTop = 0;
    if (moi) f.ten.focus();
  }

  function capNhat(k) {
    const i = S.ds.findIndex((x) => x.id === k.id);
    if (i >= 0) S.ds[i] = k;
    veDs(); veForm(k);
  }

  // ---------- doanh thu ----------
  async function veDoanhThu() {
    const than = $("than");
    const khung = el("div", { class: "trang" });
    dat(than, khung);
    const nutKy = (ma, nhan) => el("button", { type: "button", "aria-pressed": String(S.ky === ma),
      onclick: () => { S.ky = ma; veDoanhThu(); } }, nhan);
    const tu = el("input", { type: "date", value: S.tu }), den = el("input", { type: "date", value: S.den });
    const tuChon = S.ky === "tu_chon" ? el("div", { class: "hang" }, o("Từ ngày", tu), o("Đến ngày", den),
      el("button", { class: "nut", type: "button", onclick: () => { S.tu = tu.value; S.den = den.value; veDoanhThu(); } }, "Xem")) : null;
    let d;
    try {
      d = await goi("api/doanh-thu?ky=" + S.ky + "&tu=" + encodeURIComponent(S.tu) + "&den=" + encodeURIComponent(S.den));
    } catch (e) { bao(e.message, true); return; }
    const so = (nhan, gia, ghi, lon) => el("div", { class: "the-so" + (lon ? " lon" : "") },
      el("div", { class: "nhan", text: nhan }), el("div", { class: "gia-tri", text: gia }), ghi ? el("div", { class: "ghi", text: ghi }) : null);
    dat(khung,
      el("div", { class: "chip-loc chip-trong" }, nutKy("hom_nay", "Hôm nay"), nutKy("tuan", "Tuần này"),
        nutKy("thang", "Tháng này"), nutKy("tu_chon", "Tự chọn")),
      tuChon,
      el("p", { class: "chu-phu", text: (d.tu === d.den ? "Ngày " + ngayVn(d.tu) : "Từ " + ngayVn(d.tu) + " đến " + ngayVn(d.den)) +
        ". Doanh thu tính theo " + (d.doanh_thu_theo === "ngay_cai" ? "ngày cài" : "ngày thu tiền") + "." }),
      el("div", { class: "so-lieu" },
        so("Doanh thu", tien(d.doanh_thu), d.so_ca_thu + " ca đã thu tiền", true),
        so("Mã đã cấp", String(d.so_ma_cap)),
        so("Ca đã cài", String(d.so_ca_cai)),
        so("Chưa thu tiền (mọi ngày)", d.so_ca_chua_thu + " ca",
          d.so_ca_chua_thu ? (d.tien_chua_thu === null ? "Chưa đặt giá bán để ước số tiền" : "Khoảng " + tien(d.tien_chua_thu)) : "")),
      d.theo_sales.length ? el("section", { class: "muc" }, el("h3", { text: "Mã cấp theo sales" }),
        el("table", { class: "bang" }, el("thead", {}, el("tr", {}, el("th", { text: "Sales" }), el("th", { text: "Số mã" }))),
          el("tbody", {}, d.theo_sales.map((s) => el("tr", {}, el("td", { text: s.ten }), el("td", { text: String(s.so) })))))) : null);
  }

  // ---------- sales ----------
  async function veSales() {
    const than = $("than");
    const khung = el("div", { class: "trang" });
    dat(than, khung);
    let d;
    try { d = await goi("api/sales"); } catch (e) { bao(e.message, true); return; }
    veBangSales(khung, d.ds);
  }

  function veBangSales(khung, ds) {
    const tt = S.toi.lua_chon.sales_tt;
    const lam = async (s, viec, ten) => {
      try {
        const r = await goi("api/sales-sua", { method: "POST", body: { user_id: s.user_id, viec, ten: ten || "" } });
        bao(viec === "duyet" && !cheDoNhom() ? "Đã duyệt, bot sẽ nhắn báo cho sales." : "Đã cập nhật."); veBangSales(khung, r.ds);
      } catch (e) { bao(e.message, true); }
    };
    const dong = (s) => {
      const ten = el("input", { type: "text", value: s.ten === "(chưa có tên)" ? "" : s.ten, maxlength: "60",
        placeholder: "Tên sales", "aria-label": "Tên sales" });
      const lop = s.trang_thai === "duyet" ? " co" : (s.trang_thai === "cho" ? " nhac" : " loi-the");
      return el("li", { class: "dong-sales" },
        el("div", { class: "hang1" },
          el("span", { class: "ten", text: s.ten }),
          el("span", { class: "the" + lop, text: tt[s.trang_thai] || s.trang_thai })),
        el("div", { class: "chu-phu", text: "Tên Zalo: " + (s.ten_zalo || "?") + " · hôm nay " + s.hom_nay + " khách · tổng " + s.tong }),
        sua() ? el("div", { class: "hang-nut" }, ten,
          s.trang_thai !== "duyet"
            ? el("button", { class: "nut nut-chinh nut-nho", type: "button", onclick: () => lam(s, "duyet", ten.value) }, s.trang_thai === "chan" ? "Bỏ chặn" : "Duyệt")
            : el("button", { class: "nut nut-nho", type: "button", onclick: () => lam(s, "doi_ten", ten.value) }, "Đổi tên"),
          s.trang_thai !== "chan" ? el("button", { class: "nut nut-nguy nut-nho", type: "button", onclick: () => lam(s, "chan") }, "Chặn") : null,
          el("button", { class: "nut nut-trong nut-nho", type: "button", onclick: () => {
            if (confirm("Xoá " + s.ten + " khỏi danh sách?" + (cheDoNhom() ? "" : " Người này nhắn bot lần sau sẽ vào lại mục Chờ duyệt."))) lam(s, "xoa");
          } }, "Xoá")) : null);
    };
    dat(khung,
      el("p", { class: "chu-phu", text: cheDoNhom()
        ? "Ai gửi khách vào nhóm Zalo nhận mã sẽ hiện ở đây. Chặn một người thì CRM bỏ qua tin người đó gửi trong nhóm."
        : "Ai nhắn bot lần đầu sẽ hiện ở đây với trạng thái Chờ duyệt. Chỉ sales đã duyệt mới lấy được mã." }),
      cheDoNhom() ? null : linkBot("Link bot: "),
      ds.length ? el("ul", { class: "ds ds-sales" }, ds.map(dong)) : el("p", { class: "trong", text: cheDoNhom() ? "Chưa có ai gửi khách." : "Chưa có ai nhắn bot." }));
  }

  // ---------- cài đặt ----------
  async function veCaiDat() {
    const than = $("than");
    const khung = el("div", { class: "trang" });
    dat(than, khung);
    let d;
    try { d = await goi("api/cai-dat"); } catch (e) { bao(e.message, true); return; }
    const cd = d.cai_dat;
    const gia = el("input", { type: "text", inputmode: "numeric", value: cd.gia_ban === null ? "" : String(cd.gia_ban), placeholder: "Chưa đặt" });
    const theo = el("select", {},
      el("option", { value: "ngay_thu", selected: cd.doanh_thu_theo !== "ngay_cai" ? "selected" : null }, "Ngày thu tiền"),
      el("option", { value: "ngay_cai", selected: cd.doanh_thu_theo === "ngay_cai" ? "selected" : null }, "Ngày cài"));
    const tran = el("input", { type: "number", min: "1", max: "500", value: String(cd.tran_ma_moi_ngay) });
    const mau = el("textarea", { rows: "4", maxlength: "1000" }, cd.mau_tra_ma || "");
    const nut = el("button", { class: "nut nut-chinh", type: "submit" }, "Lưu cài đặt");
    const linkXem = S.toi.khoa_xem ? location.origin + BASE + "#" + S.toi.khoa_xem : "";
    dat(khung,
      el("form", { onsubmit: async (ev) => {
        ev.preventDefault(); nut.disabled = true;
        try {
          const r = await goi("api/cai-dat", { method: "POST", body: { gia_ban: gia.value, doanh_thu_theo: theo.value,
            tran_ma_moi_ngay: tran.value, mau_tra_ma: mau.value } });
          Object.assign(S.toi.cai_dat, r.cai_dat); bao("Đã lưu cài đặt.");
        } catch (e) { bao(e.message, true); }
        nut.disabled = false;
      } },
        el("h3", { text: "Tiền" }),
        o("Giá bán mỗi ca (đồng)", gia),
        el("p", { class: "chu-phu", text: "Đánh dấu đã thu tiền mà chưa ghi số tiền thì CRM lấy giá này." }),
        o("Doanh thu tính theo", theo),
        el("h3", { text: "Bot cấp mã" }),
        o("Mỗi sales tối đa bao nhiêu khách mới một ngày", tran),
        o("Mẫu tin bot trả mã cho sales", mau),
        el("p", { class: "chu-phu", text: "Dùng được: {ma} {ten} {sdt} {xe} {vin} {dong_xe} {nam_xe}. Bắt buộc có {ma}." }),
        el("div", { class: "hang-nut" }, nut)),
      linkXem ? el("section", { class: "muc" }, el("h3", { text: "Link chỉ xem cho đội" }),
        el("p", { class: "phu", text: "Người mở link này xem được khách, doanh thu, sales nhưng không sửa được. Link anh đang dùng là link sửa: đừng gửi cho ai." }),
        el("div", { class: "link-bot" }, el("span", { class: "chon-het", text: linkXem }),
          el("button", { class: "nut nut-nho", type: "button", onclick: () => chep(linkXem) }, "Chép"))) : null);
  }

  window.addEventListener("hashchange", () => { S.toi = null; batDau(); });
  batDau();
})();
