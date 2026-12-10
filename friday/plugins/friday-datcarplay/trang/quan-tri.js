/* Trang quản trị CRM DatCarPlay bản 2 (chỉ anh Việt Anh, đăng nhập FRIDAY).
 * Token ZaloBot: chỉ GỬI lên, máy chủ không bao giờ trả lại (chỉ báo 4 ký tự cuối).
 * Không dùng innerHTML: tên Zalo của người nhắn bot do người ngoài đặt. */
"use strict";
(function () {
  const BASE = "/ext/friday-datcarplay/";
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
  let hen = null;
  function bao(chu, loi) {
    const b = $("thong-bao"); b.textContent = chu; b.className = "thong-bao" + (loi ? " loi" : ""); b.hidden = false;
    clearTimeout(hen); hen = setTimeout(() => { b.hidden = true; }, loi ? 6000 : 2600);
  }
  async function chep(chu) {
    try { await navigator.clipboard.writeText(chu); bao("Đã chép."); } catch (e) { bao("Không chép được, chép tay.", true); }
  }
  async function goi(duong, opts) {
    const o = Object.assign({ method: "GET", credentials: "same-origin", cache: "no-store" }, opts || {});
    if (o.body !== undefined) { o.headers = { "Content-Type": "application/json" }; o.body = JSON.stringify(o.body); }
    const r = await fetch(BASE + duong, o);
    let d = {}; try { d = await r.json(); } catch (e) { d = {}; }
    if (r.status === 401) throw new Error("Cần đăng nhập FRIDAY trước (mở trang chính FRIDAY, đăng nhập, rồi tải lại trang này).");
    if (!r.ok) throw new Error(d.loi || d.error || ("Lỗi " + r.status));
    return d;
  }
  const luc = (ts) => ts ? new Date(ts * 1000).toLocaleString("vi-VN") : "chưa có";
  const o = (nhan, nut) => el("label", { class: "o" }, el("span", { text: nhan }), nut);
  const muc = (tieuDe, phu, ...con) => el("section", { class: "muc" }, el("h3", { text: tieuDe }),
    phu ? el("p", { class: "phu", text: phu }) : null, ...con);

  async function ve() {
    const qt = $("qt");
    let d;
    try { d = await goi("qt/tong-quan"); } catch (e) { dat(qt, el("p", { class: "loi", text: e.message })); return; }
    const cd = d.cai_dat, bot = d.bot;

    // 1. ZaloBot
    const token = el("input", { type: "password", autocomplete: "off", spellcheck: "false",
      placeholder: d.token_duoi ? "Đã lưu token (đuôi …" + d.token_duoi + "). Dán token mới để thay." : "Dán token từ Zalo Bot Creator" });
    const linkBot = el("input", { type: "text", value: cd.link_bot || "", placeholder: "https://zalo.me/..." });
    const hetHan = el("input", { type: "number", min: "5", max: "240", value: String(cd.nhap_het_han_phut) });
    const ttBot = !bot.co_token ? "Chưa nối (chưa có token)." :
      (bot.dang_chay ? "Đang chạy" : "Không chạy") + (bot.ten_bot ? " · bot: " + bot.ten_bot : "") +
      " · tin cuối nhận lúc " + luc(bot.nhan_luc) + ".";
    const mucBot = muc("ZaloBot cấp mã",
      "Tạo bot ở Zalo Bot Creator, lấy token dán vào đây. Sales nhắn bot tên khách, số điện thoại, VIN, đời xe; bot trả mã riêng cho sales.",
      el("p", { class: bot.loi ? "loi" : "chu-phu", text: ttBot + (bot.loi ? " Lỗi: " + bot.loi : "") }),
      el("form", { onsubmit: async (ev) => {
        ev.preventDefault();
        const body = { link_bot: linkBot.value, nhap_het_han_phut: hetHan.value };
        if (token.value.trim()) body.zalo_bot_token = token.value.trim();
        try { await goi("qt/cai-dat", { method: "POST", body }); token.value = ""; bao("Đã lưu. Bot nhận token mới trong vài giây."); setTimeout(ve, 4000); }
        catch (e) { bao(e.message, true); }
      } },
        o("Token ZaloBot", token), o("Link bot (gửi cho sales)", linkBot),
        o("Thông tin sales nhắn dở giữ bao nhiêu phút", hetHan),
        el("div", { class: "hang-nut" },
          el("button", { class: "nut nut-chinh", type: "submit" }, "Lưu"),
          d.token_duoi ? el("button", { class: "nut nut-nguy", type: "button", onclick: async () => {
            if (!confirm("Ngắt ZaloBot khỏi CRM? Sales sẽ không lấy được mã cho tới khi dán lại token.")) return;
            try { await goi("qt/cai-dat", { method: "POST", body: { zalo_bot_token: "", xoa_token: true } }); bao("Đã ngắt bot."); ve(); }
            catch (e) { bao(e.message, true); }
          } }, "Ngắt bot") : null)));

    // 2. Link CRM
    const goc = location.origin + BASE + "#";
    const dongLink = (nhan, loai, giaiThich) => {
      const lk = goc + d.khoa[loai];
      return el("div", { class: "cach-tren" },
        el("div", { class: "nhan-link", text: nhan }), el("p", { class: "phu", text: giaiThich }),
        el("div", { class: "link-bot" }, el("span", { class: "chon-het", text: lk }),
          el("button", { class: "nut nut-nho", type: "button", onclick: () => chep(lk) }, "Chép"),
          el("button", { class: "nut nut-nguy nut-nho", type: "button", onclick: async () => {
            if (!confirm("Đổi " + nhan.toLowerCase() + "? Link cũ hết tác dụng ngay, ai đang dùng phải nhận link mới.")) return;
            try { await goi("qt/doi-link", { method: "POST", body: { loai } }); bao("Đã đổi link."); ve(); }
            catch (e) { bao(e.message, true); }
          } }, "Đổi link")));
    };
    const mucLink = muc("Link CRM (không cần đăng nhập)", "Ai có link là vào được. Giữ link sửa cho anh Đạt; gửi link chỉ xem cho đội.",
      dongLink("Link sửa", "khoa_sua", "Xem và sửa: khách, mã, đã cài, đã thu tiền, duyệt sales, cài đặt giá."),
      dongLink("Link chỉ xem", "khoa_xem", "Xem khách, doanh thu, sales. Không sửa được gì."));

    // 3. Chương trình tính mã
    const vin = el("input", { type: "text", placeholder: "VIN 17 ký tự", autocapitalize: "characters", spellcheck: "false" });
    const dongXe = el("input", { type: "text", placeholder: "Mazda 3 (không bắt buộc)" });
    const nam = el("input", { type: "number", placeholder: "2016", min: "2000", max: "2030" });
    const kq = el("p", { class: "chu-phu" });
    const mucMa = muc("Chương trình tính mã",
      bot.co_chuong_trinh ? "Đã cài." : "Chưa cài. Đặt file tinh_ma.py (có hàm tinh_ma(vin, dong_xe, nam_xe) trả về mã) vào: " + d.tep_chuong_trinh,
      el("form", { class: "hang", onsubmit: async (ev) => {
        ev.preventDefault(); kq.className = "chu-phu"; kq.textContent = "Đang tính…";
        try { const r = await goi("qt/thu-ma", { method: "POST", body: { vin: vin.value, dong_xe: dongXe.value, nam_xe: nam.value } }); kq.className = "gia-tri-ma"; kq.textContent = r.ma; }
        catch (e) { kq.className = "loi"; kq.textContent = e.message; }
      } }, o("VIN", vin), o("Dòng xe", dongXe), o("Đời", nam), el("button", { class: "nut", type: "submit" }, "Thử tính mã")),
      kq);

    // 4. Sales
    const bangSales = el("div", {});
    const veSales = (ds) => dat(bangSales, ds.length ? el("table", { class: "bang" },
      el("thead", {}, el("tr", {}, el("th", { text: "Sales" }), el("th", { text: "Tên Zalo" }), el("th", { text: "Trạng thái" }), el("th", { text: "" }))),
      el("tbody", {}, ds.map((s) => el("tr", {},
        el("td", { text: s.ten }), el("td", { text: s.ten_zalo || "?" }),
        el("td", { text: { cho: "Chờ duyệt", duyet: "Được lấy mã", chan: "Đã chặn" }[s.trang_thai] || s.trang_thai }),
        el("td", {}, el("div", { class: "hang-nut" },
          s.trang_thai !== "duyet" ? el("button", { class: "nut nut-chinh nut-nho", type: "button", onclick: () => lamSales(s, "duyet") }, "Duyệt") : null,
          s.trang_thai !== "chan" ? el("button", { class: "nut nut-nguy nut-nho", type: "button", onclick: () => lamSales(s, "chan") }, "Chặn") : null))))))
      : el("p", { class: "chu-phu", text: "Chưa có ai nhắn bot." }));
    const lamSales = async (s, viec) => {
      try { const r = await goi("qt/sales", { method: "POST", body: { user_id: s.user_id, viec } }); veSales(r.ds); bao("Đã cập nhật."); }
      catch (e) { bao(e.message, true); }
    };
    veSales(d.sales);
    const mucSales = muc("Sales", "Anh Đạt cũng duyệt được ở tab Sales trên CRM.", bangSales);

    dat(qt, mucBot, mucLink, mucMa, mucSales);
  }
  ve();
})();
