/* DatCarPlay CRM - trang của anh Đạt.
 * An toàn: KHÔNG dùng innerHTML ở bất kỳ đâu (tin khách có thể chứa mã độc). Mọi chữ vẽ bằng textContent qua el().
 * Phiên: mã phiên giữ trong localStorage, gửi qua header Authorization (trình duyệt không tự gửi, nên trang lạ không mượn được). */
"use strict";
(function () {
  const BASE = "/ext/friday-datcarplay/";
  const KHOA_TOKEN = "dcp.token";
  const S = {
    token: "", ten: "", toi: null, tab: "khach", loc: "tat_ca", q: "", ds: [], dem: {}, boLoc: {}, giaiDoan: {},
    cid: 0, chat: null, tin: [], moHoSo: false, dt: null, ky: "hom_nay", tu: "", den: "", hen: null, henChat: null,
    dangGui: false,
  };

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
  /** Thay con của một nút, bỏ qua giá trị rỗng và trải phẳng danh sách (replaceChildren tự nó in "null"). */
  function dat(nut, ...con) {
    nut.replaceChildren(...con.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false && x !== ""));
  }
  function docToken() { try { return localStorage.getItem(KHOA_TOKEN) || ""; } catch (e) { return ""; } }
  function ghiToken(t) { try { t ? localStorage.setItem(KHOA_TOKEN, t) : localStorage.removeItem(KHOA_TOKEN); } catch (e) { /* bỏ qua */ } }
  function maYeuCau() {
    if (window.crypto && crypto.randomUUID) return "r-" + crypto.randomUUID();
    const a = new Uint8Array(16); crypto.getRandomValues(a);
    return "r-" + Array.from(a, (b) => b.toString(16).padStart(2, "0")).join("");
  }
  const tien = (n) => (n === null || n === undefined) ? "?" : new Intl.NumberFormat("vi-VN").format(n) + " đ";
  function gio(ts) {
    if (!ts) return "";
    const d = new Date(ts * 1000), nay = new Date();
    const cungNgay = d.toDateString() === nay.toDateString();
    return cungNgay ? d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })
      : d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });
  }
  let henBao = null;
  function bao(chu, loi) {
    const b = $("thong-bao");
    b.textContent = chu; b.className = "thong-bao" + (loi ? " loi" : ""); b.hidden = false;
    clearTimeout(henBao); henBao = setTimeout(() => { b.hidden = true; }, loi ? 5000 : 2600);
  }

  async function goi(duong, opts) {
    const o = Object.assign({ method: "GET" }, opts || {});
    const h = { "Authorization": "Bearer " + S.token };
    if (o.body !== undefined) { h["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
    o.headers = h; o.credentials = "omit"; o.cache = "no-store";
    let r;
    try { r = await fetch(BASE + duong, o); } catch (e) { throw new Error("Mất kết nối mạng, thử lại."); }
    let d = {};
    try { d = await r.json(); } catch (e) { d = {}; }
    if (r.status === 401 && duong !== "api/dang-nhap") { dangXuat(true); throw new Error(d.loi || "Phiên hết hạn."); }
    if (!r.ok) throw new Error(d.loi || ("Lỗi " + r.status));
    return d;
  }

  // ---------- đăng nhập ----------
  function veDangNhap(loi) {
    dungHen();
    const goc = $("goc"); goc.replaceChildren();
    const ten = el("input", { type: "text", id: "dn-ten", autocomplete: "username", autocapitalize: "none", spellcheck: "false", required: true });
    const mk = el("input", { type: "password", id: "dn-mk", autocomplete: "current-password", required: true });
    const thongBao = el("div", { class: "loi", role: "alert", text: loi || "" });
    const nut = el("button", { class: "nut nut-chinh rong-het", type: "submit" }, "Đăng nhập");
    const form = el("form", { class: "dang-nhap", onsubmit: async (ev) => {
      ev.preventDefault(); nut.disabled = true; thongBao.textContent = "";
      try {
        const d = await goi("api/dang-nhap", { method: "POST", body: { ten: ten.value, mk: mk.value } });
        S.token = d.token; S.ten = d.ten; ghiToken(d.token); await batDau();
      } catch (e) { thongBao.textContent = e.message; nut.disabled = false; }
    } },
      el("div", { class: "logo-chu" }, "Dat", el("b", {}, "CarPlay"), " CRM"),
      el("p", { class: "phu", text: "Quản lý khách cài CarPlay" }),
      el("label", { class: "o" }, el("span", { text: "Tên đăng nhập" }), ten),
      el("label", { class: "o" }, el("span", { text: "Mật khẩu" }), mk),
      thongBao, nut);
    goc.append(form); ten.focus();
  }

  function dangXuat(hetHan) {
    if (!hetHan && S.token) goi("api/dang-xuat", { method: "POST", body: {} }).catch(() => {});
    S.token = ""; ghiToken(""); veDangNhap(hetHan ? "Phiên đăng nhập hết hạn, mời đăng nhập lại." : "");
  }

  async function batDau() {
    S.toi = await goi("api/toi");
    S.ten = S.toi.ten;
    veKhung();
    await moTab(S.tab);
  }

  // ---------- khung ----------
  function veKhung() {
    const goc = $("goc"); goc.replaceChildren();
    const tab = (ma, nhan) => el("button", { role: "tab", "aria-selected": String(S.tab === ma), id: "tab-" + ma,
      onclick: () => moTab(ma) }, nhan);
    goc.append(
      el("header", { class: "thanh-tren" },
        el("div", { class: "dong1" },
          el("div", { class: "logo-chu" }, "Dat", el("b", {}, "CarPlay")),
          el("span", { class: "the", text: S.ten })),
        el("nav", { class: "tab", role: "tablist" }, tab("khach", "Khách"), tab("doanh-thu", "Doanh thu"), tab("cai-dat", "Cài đặt"))),
      el("main", { id: "than", class: "than" }));
  }

  async function moTab(ma) {
    S.tab = ma;
    for (const t of ["khach", "doanh-thu", "cai-dat"]) {
      const b = $("tab-" + t); if (b) b.setAttribute("aria-selected", String(t === ma));
    }
    dungHen();
    const than = $("than"); than.className = "than"; than.replaceChildren();
    if (!S.toi.da_cau_hinh) {
      than.append(el("div", { class: "trang" }, el("div", { class: "canh-bao",
        text: "CRM chưa được nối với nick Zalo. Nhờ anh Việt Anh chọn nick ở trang quản trị." })));
      return;
    }
    if (ma === "khach") return veKhach();
    if (ma === "doanh-thu") return veDoanhThu();
    return veCaiDat();
  }

  function dungHen() { clearInterval(S.hen); clearInterval(S.henChat); S.hen = S.henChat = null; }

  // ---------- danh sách khách ----------
  function veKhach() {
    const than = $("than");
    const o = el("input", { type: "search", placeholder: "Tìm tên khách hoặc VIN", value: S.q, "aria-label": "Tìm khách",
      oninput: (ev) => { S.q = ev.target.value; clearTimeout(o._h); o._h = setTimeout(taiDs, 300); } });
    than.append(
      el("section", { class: "cot-ds", "aria-label": "Danh sách khách" },
        el("div", { class: "tim hang-tim" }, o, el("button", { class: "nut nut-chinh", onclick: moThemKhach }, "+ Thêm khách")),
        el("div", { class: "chip-loc", id: "chip-loc", role: "toolbar", "aria-label": "Lọc theo tiến độ" }),
        el("ul", { class: "ds", id: "ds" })),
      el("section", { class: "cot-chat", id: "cot-chat", "aria-label": "Cuộc chat" }));
    if (S.cid) than.classList.add("co-chat");
    taiDs().then(() => { if (S.cid) moChat(S.cid, true); });
    S.hen = setInterval(() => { if (!document.hidden) taiDs(); }, 15000);
  }

  async function taiDs() {
    let d;
    try { d = await goi("api/khach?loc=" + encodeURIComponent(S.loc) + "&q=" + encodeURIComponent(S.q)); }
    catch (e) { bao(e.message, true); return; }
    S.ds = d.ds; S.dem = d.dem; S.boLoc = d.bo_loc; S.giaiDoan = d.giai_doan;
    veChip(); veDs();
  }

  function veChip() {
    const c = $("chip-loc"); if (!c) return;
    c.replaceChildren(...Object.entries(S.boLoc).filter(([ma]) => ma !== "an" || S.dem.an || S.loc === "an").map(([ma, nhan]) =>
      el("button", { "aria-pressed": String(S.loc === ma), class: ma === "can_nhac" ? "chip-nhac" : "",
        onclick: () => { S.loc = ma; taiDs(); } }, nhan, el("span", { class: "so", text: String(S.dem[ma] || 0) }))));
  }

  function theTienDo(k) {
    const the = [];
    the.push(el("span", { class: "giai-doan gd-" + k.giai_doan, text: S.giaiDoan[k.giai_doan] || k.giai_doan }));
    const xe = [k.dong_xe, k.nam_xe].filter(Boolean).join(" · ");
    the.push(el("span", { class: "the " + (xe ? "co" : "thieu"), text: xe || "Chưa rõ xe" }));
    the.push(el("span", { class: "the " + (k.co_vin ? "co" : "thieu"), text: k.co_vin ? "VIN ✓" : "VIN ✗" }));
    if (k.co_ma) the.push(el("span", { class: "the co", text: "Mã ✓" }));
    const usb = { chua: "USB ✗", dang_tim: "USB đang tìm", san_sang: "USB ✓" }[k.usb] || "USB ✗";
    the.push(el("span", { class: "the " + (k.usb === "san_sang" ? "co" : "thieu"), text: usb }));
    if (k.can_nhac) the.push(el("span", { class: "the nhac", text: "Cần nhắc USB" }));
    if (k.co_nhap) the.push(el("span", { class: "the nhap", text: "Có nháp AI" }));
    if (k.nguoi_lo && S.toi.ai_tu_tra_loi) the.push(el("span", { class: "the", text: "Anh đang tự trả lời" }));
    return the;
  }

  function veDs() {
    const ul = $("ds"); if (!ul) return;
    if (!S.ds.length) { ul.replaceChildren(el("li", { class: "trong", text: S.q ? "Không thấy khách nào khớp." : "Chưa có khách nào ở mục này." })); return; }
    ul.replaceChildren(...S.ds.map((k) => el("li", {},
      el("button", { class: "dong-khach", "aria-current": String(k.id === S.cid), onclick: () => moChat(k.id) },
        el("div", { class: "hang1" },
          el("span", { class: "ten", text: k.ten || "Khách" }),
          k.chua_doc ? el("span", { class: "chua-doc", text: String(k.chua_doc) }) : null,
          el("span", { class: "gio", text: k.tay ? (k.ngay ? k.ngay.split("-").reverse().slice(0, 2).join("-") : "") : gio(k.luc) })),
        el("div", { class: "cuoi" + (k.ai_nhan_cuoi === "customer" ? " khach-cho" : ""),
          text: (k.ai_nhan_cuoi === "customer" ? "" : "Bạn: ") + (k.tin_cuoi || "") }),
        el("div", { class: "dai" }, theTienDo(k))))));
  }

  // ---------- một cuộc chat ----------
  async function moChat(cid, giuViTri) {
    S.cid = cid;
    const than = $("than"); than.classList.add("co-chat");
    for (const b of document.querySelectorAll(".dong-khach")) b.setAttribute("aria-current", "false");
    let d;
    try { d = await goi("api/chat?id=" + encodeURIComponent(cid)); }
    catch (e) { bao(e.message, true); S.cid = 0; than.classList.remove("co-chat"); return; }
    S.chat = d; S.tin = d.tin;
    veChat();
    if (!giuViTri) window.scrollTo(0, 0);
    clearInterval(S.henChat);
    S.henChat = setInterval(() => { if (!document.hidden) lamMoiChat(); }, 5000);
  }

  function dongChat() {
    clearInterval(S.henChat); S.henChat = null; S.cid = 0; S.chat = null;
    $("than").classList.remove("co-chat"); $("cot-chat").replaceChildren(); taiDs();
  }

  async function lamMoiChat() {
    if (!S.cid || S.dangGui || (S.chat && S.chat.tay)) return;
    const cuoi = S.tin.length ? S.tin[S.tin.length - 1].id : 0;
    let d;
    try { d = await goi("api/chat?id=" + S.cid + "&after_id=" + cuoi); } catch (e) { return; }
    const coTinMoi = d.tin.length > 0;
    const doiNhap = JSON.stringify(d.nhap) !== JSON.stringify(S.chat.nhap);
    S.chat = Object.assign(S.chat, { khach: d.khach, giai_doan: d.giai_doan, co_ma: d.co_ma, can_nhac: d.can_nhac });
    if (coTinMoi) { S.tin = S.tin.concat(d.tin); veTin(true); }
    const dangSua = document.activeElement && document.activeElement.id === "nhap-chu";
    if (doiNhap && !dangSua) { S.chat.nhap = d.nhap; veNhap(); }
    veBuoc();
  }

  function veChat() {
    const c = $("cot-chat"); const d = S.chat;
    if (d.tay) {
      dat(c,
        el("div", { class: "dau-chat" },
          el("button", { class: "nut nut-trong nut-lui", "aria-label": "Quay lại danh sách", onclick: dongChat }, "‹"),
          el("span", { class: "ten", text: d.ten || "Khách" }),
          el("span", { class: "the", text: "Khách thêm tay" })),
        el("div", { class: "buoc", id: "buoc" }),
        el("p", { class: "chu-phu ghi-tay", text: "Khách này anh thêm tay, không có chat Zalo trong CRM. Sửa hồ sơ, đánh dấu đã cài, đã thu tiền ở dưới." }),
        veHoSo(),
        el("div", { class: "hang-nut ghi-tay" }, el("button", { class: "nut nut-nguy", onclick: anKhach }, S.loc === "an" ? "Hiện lại" : "Ẩn khách này")));
      veBuoc(); return;
    }
    dat(c, 
      el("div", { class: "dau-chat" },
        el("button", { class: "nut nut-trong nut-lui", "aria-label": "Quay lại danh sách", onclick: dongChat }, "‹"),
        el("span", { class: "ten", text: d.ten || "Khách" }),
        d.tu_tra_loi ? el("button", { class: "nut nut-nho " + (d.che_do === "human" ? "nut-chinh" : ""), title:
          d.che_do === "human" ? "Anh đang tự trả lời khách này, AI đang im" : "AI đang tự trả lời khách này",
          onclick: () => doiCheDo(d.che_do === "human" ? "ai" : "human") },
          d.che_do === "human" ? "Để AI trả lời" : "AI đang trả lời") : null,
        el("button", { class: "nut nut-nho", "aria-expanded": String(S.moHoSo), onclick: () => { S.moHoSo = !S.moHoSo; veChat(); } },
          S.moHoSo ? "Ẩn hồ sơ" : "Hồ sơ xe")),
      el("div", { class: "buoc", id: "buoc" }),
      S.moHoSo ? veHoSo() : null,
      el("div", { class: "tin-ds", id: "tin-ds" }),
      el("div", { id: "hop-nhap" }),
      el("div", { class: "nhanh", role: "toolbar", "aria-label": "Thao tác nhanh" },
        el("button", { class: "nut nut-nho", onclick: () => aiSoan("thuong") }, "AI soạn"),
        el("button", { class: "nut nut-nho", onclick: () => aiSoan("nhac_usb") }, "Nhắc USB"),
        el("button", { class: "nut nut-nho", onclick: chonMedia }, "Video, ảnh feedback"),
        S.toi.cai_dat.link_nhom ? el("button", { class: "nut nut-nho", onclick: chenLinkNhom }, "Chèn link nhóm") : null,
        el("button", { class: "nut nut-nho nut-nguy", onclick: anKhach }, d.khach && S.loc === "an" ? "Hiện lại" : "Không phải khách")),
      el("form", { class: "go", onsubmit: (ev) => { ev.preventDefault(); guiTay(); } },
        el("textarea", { id: "o-go", rows: "1", placeholder: "Nhắn cho khách…", "aria-label": "Tin nhắn" }),
        el("button", { class: "nut nut-chinh", type: "submit" }, "Gửi")));
    veBuoc(); veTin(false); veNhap();
  }

  function veBuoc() {
    const b = $("buoc"); if (!b || !S.chat) return;
    const k = S.chat.khach || {}; const gd = S.chat.giai_doan;
    const thuTu = ["moi", "cho_vin", "cho_usb", "cho_cai", "da_cai", "da_thu"];
    const viTri = thuTu.indexOf(gd);
    const buoc = [["Xe", !!(k.dong_xe && k.nam_xe)], ["VIN", !!k.vin], ["Mã", !!S.chat.co_ma],
      ["USB", k.usb === "san_sang"], ["Đã cài", viTri >= 4], ["Thu tiền", !!k.da_thu]];
    const dangO = buoc.findIndex(([, xong]) => !xong);
    b.replaceChildren(...buoc.map(([nhan, xong], i) => el("span", { class: xong ? "xong" : (i === dangO ? "dang" : "") },
      (xong ? "✓ " : "") + nhan)));
    if (gd === "that_bai") b.replaceChildren(el("span", { class: "dang", text: "Không cài được" }));
    if (S.chat.can_nhac) b.append(el("span", { class: "dang chu-vang", text: "Cần nhắc USB" }));
  }

  function veTin(cuonXuong) {
    const box = $("tin-ds"); if (!box) return;
    const ganDay = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
    const ds = S.tin.map((m) => {
      const minh = m.ai === "human" || m.ai === "ai";
      const nguoi = m.ai === "ai" ? "AI soạn, đã gửi" : (m.ai === "human" ? "Bạn" : (m.ai === "system" ? "Hệ thống" : ""));
      return el("div", { class: "tin " + (minh ? "minh" : "khach") },
        m.chu,
        m.anh ? el("img", { src: m.anh, alt: "Ảnh khách gửi", loading: "lazy", referrerpolicy: "no-referrer" }) : null,
        el("div", { class: "meta", text: [nguoi, gio(m.luc)].filter(Boolean).join(" · ") }));
    });
    const them = S.tin.length >= 60 ? el("button", { class: "nut nut-nho xem-them", onclick: xemTinCu }, "Xem tin cũ hơn") : null;
    box.replaceChildren(...[them, ...ds].filter(Boolean));
    if (!cuonXuong || ganDay) box.scrollTop = box.scrollHeight;
  }

  async function xemTinCu() {
    if (!S.tin.length) return;
    try {
      const d = await goi("api/chat?id=" + S.cid + "&before_id=" + S.tin[0].id);
      S.tin = d.tin.concat(S.tin); const box = $("tin-ds"); const h = box.scrollHeight; veTin(true);
      box.scrollTop = box.scrollHeight - h;
    } catch (e) { bao(e.message, true); }
  }

  function veNhap() {
    const hop = $("hop-nhap"); if (!hop) return;
    const n = S.chat.nhap;
    if (!n) { hop.replaceChildren(); return; }
    const o = el("textarea", { id: "nhap-chu", rows: "3", "aria-label": "Nháp AI soạn", value: n.text });
    let nhacUsb = !!n.nhac_usb;
    hop.replaceChildren(el("div", { class: "hop-nhap" },
      el("div", { class: "nhan" }, "Nháp AI soạn, sửa được trước khi gửi",
        n.cu ? el("span", { class: "cu", text: "· đã có tin mới hơn, xem lại trước khi gửi" }) : null),
      o,
      el("div", { class: "hang-nut" },
        el("button", { class: "nut nut-nho nut-trong", onclick: boNhap }, "Bỏ nháp"),
        el("span", { class: "gian" }),
        el("button", { class: "nut nut-chinh", onclick: () => gui(o.value, "nhap", nhacUsb || !!S.nhapNhacUsb) }, "Gửi cho khách"))));
  }

  async function doiCheDo(cheDo) {
    if (cheDo === "human" && !confirm("Anh tự trả lời khách này? AI sẽ thôi trả lời người này cho tới khi anh bấm \"Để AI trả lời\".")) return;
    try { await goi("api/che-do", { method: "POST", body: { id: S.cid, che_do: cheDo } }); }
    catch (e) { bao(e.message, true); return; }
    S.chat.che_do = cheDo; bao(cheDo === "ai" ? "AI trả lời tiếp khách này." : "Anh tự trả lời, AI im ở chat này."); veChat();
  }

  async function aiSoan(kieu) {
    bao("AI đang soạn…");
    try {
      const d = await goi("api/soan", { method: "POST", body: { id: S.cid, kieu } });
      if (d.im_lang || !d.text) { bao("AI thấy không cần trả lời tin này."); return; }
      S.nhapNhacUsb = kieu === "nhac_usb";
      S.chat.nhap = { text: d.text, ts: Date.now() / 1000, cu: false };
      veNhap(); $("nhap-chu").focus();
    } catch (e) { bao(e.message, true); }
  }

  async function boNhap() {
    try { await goi("api/bo-nhap", { method: "POST", body: { id: S.cid } }); } catch (e) { bao(e.message, true); return; }
    S.chat.nhap = null; S.nhapNhacUsb = false; veNhap();
  }

  async function gui(text, loai, nhacUsb) {
    text = String(text || "").trim();
    if (!text || S.dangGui) return;
    S.dangGui = true;
    const req = maYeuCau();
    try {
      await goi("api/gui", { method: "POST", body: { id: S.cid, req_id: req, text, loai, nhac_usb: !!nhacUsb } });
      bao("Đã gửi.");
      if (loai === "nhap") { S.chat.nhap = null; S.nhapNhacUsb = false; veNhap(); }
      else { const o = $("o-go"); if (o) o.value = ""; }
    } catch (e) { bao(e.message, true); }
    finally { S.dangGui = false; lamMoiChat(); }
  }

  function guiTay() {
    const o = $("o-go"); const t = o.value;
    // Nếu ô gõ đang chứa chữ chèn từ nút "Nhắc USB" thì vẫn tính là nhắc.
    gui(t, "tay", false);
  }

  function chenLinkNhom() {
    const o = $("o-go");
    const link = S.toi.cai_dat.link_nhom;
    const cau = "Anh/chị vào nhóm Zalo hỗ trợ DatCarPlay để xem thêm phản hồi của các bác đã cài nhé ạ: " + link;
    o.value = o.value ? o.value + "\n" + cau : cau; o.focus();
  }

  function chonMedia() {
    const media = S.toi.media || [];
    const dong = () => man.remove();
    const man = el("div", { class: "man-che", onclick: (ev) => { if (ev.target === man) dong(); } },
      el("div", { class: "bang-chon", role: "dialog", "aria-label": "Chọn video hoặc ảnh feedback" },
        el("h3", { text: "Gửi video, ảnh feedback" }),
        media.length ? media.map((m) => el("button", { class: "muc-chon", onclick: async () => {
          dong(); bao("Đang gửi " + (m.loai === "video" ? "video" : "ảnh") + "… (video có thể mất tới 1 phút)");
          try {
            await goi("api/gui-media", { method: "POST", body: { id: S.cid, req_id: maYeuCau(), media_id: m.id } });
            bao("Đã gửi " + m.ten + ".");
          } catch (e) { bao(e.message, true); }
          lamMoiChat();
        } }, el("span", { class: "the", text: m.loai === "video" ? "Video" : "Ảnh" }), el("span", { text: m.ten })))
          : el("p", { class: "trong", text: "Chưa có video hay ảnh nào. Nhờ anh Việt Anh tải lên ở trang quản trị." }),
        el("button", { class: "nut rong-het", onclick: dong }, "Đóng")));
    document.body.append(man);
  }

  async function anKhach() {
    const dangAn = S.loc === "an";
    if (!dangAn && !confirm("Ẩn cuộc chat này khỏi CRM? AI sẽ thôi soạn nháp cho người này.")) return;
    try { await goi("api/an", { method: "POST", body: { id: S.cid, an: !dangAn } }); }
    catch (e) { bao(e.message, true); return; }
    bao(dangAn ? "Đã hiện lại." : "Đã ẩn."); dongChat();
  }

  // ---------- thêm khách (khách đã chốt ghi tay) ----------
  function moThemKhach() {
    const lc = S.toi.lua_chon;
    const homNay = new Date(Date.now() - new Date().getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
    const ten = el("input", { type: "text", maxlength: "80", required: true, placeholder: "VD: Anh Hùng CX-5" });
    const sdt = el("input", { type: "tel", inputmode: "tel", maxlength: "20" });
    const dongXe = el("select", {}, el("option", { value: "" }, "Chưa rõ"), lc.dong_xe.map((x) => el("option", { value: x }, x)));
    const nam = el("input", { type: "number", inputmode: "numeric", min: "2000", max: "2030" });
    const vin = el("input", { type: "text", autocapitalize: "characters", spellcheck: "false", maxlength: "24" });
    const ketQua = el("select", {}, Object.entries(lc.ket_qua).map(([ma, nhan]) => el("option", { value: ma, selected: ma === "da_cai" ? "selected" : null }, nhan)));
    const ngayCai = el("input", { type: "date", value: homNay });
    const giaBan = S.toi.cai_dat.gia_ban;
    const soTien = el("input", { type: "text", inputmode: "numeric", value: giaBan === null || giaBan === undefined ? "" : String(giaBan), placeholder: "VD 800000" });
    const daThu = el("input", { type: "checkbox", checked: true });
    const ngayThu = el("input", { type: "date", value: homNay });
    const ghiChu = el("textarea", { rows: "2", maxlength: "1000" });
    const loi = el("p", { class: "loi", role: "alert" });
    const luu = el("button", { class: "nut nut-chinh rong-het", type: "submit" }, "Lưu khách");
    const dong = () => man.remove();
    const man = el("div", { class: "man-che", onclick: (ev) => { if (ev.target === man) dong(); } },
      el("form", { class: "bang-chon", role: "dialog", "aria-label": "Thêm khách", onsubmit: async (ev) => {
        ev.preventDefault(); luu.disabled = true; loi.textContent = "";
        const body = { ten: ten.value.trim(), sdt: sdt.value.replace(/[\s.()-]/g, ""), dong_xe: dongXe.value, nam_xe: nam.value,
          vin: vin.value.replace(/[\s.-]/g, "").toUpperCase(), ket_qua: ketQua.value, ngay_cai: ketQua.value === "da_cai" ? ngayCai.value : "",
          so_tien: soTien.value.replace(/[.,\s]/g, ""), da_thu: daThu.checked, ngay_thu: daThu.checked ? ngayThu.value : "", ghi_chu: ghiChu.value };
        try {
          const d = await goi("api/them-khach", { method: "POST", body });
          dong(); bao("Đã thêm " + body.ten + "."); S.loc = "tat_ca"; await taiDs(); moChat(d.id);
        } catch (e) { loi.textContent = e.message; luu.disabled = false; }
      } },
        el("h3", { text: "Thêm khách đã chốt" }),
        el("p", { class: "chu-phu", text: "Cho khách cài trước khi có CRM, hoặc không nhắn qua Zalo." }),
        el("div", { class: "luoi" },
          el("label", { class: "o rong" }, el("span", { text: "Tên khách (bắt buộc)" }), ten),
          el("label", { class: "o rong" }, el("span", { text: "Số điện thoại" }), sdt),
          el("label", { class: "o" }, el("span", { text: "Dòng xe" }), dongXe),
          el("label", { class: "o" }, el("span", { text: "Năm xe" }), nam),
          el("label", { class: "o rong" }, el("span", { text: "Mã VIN" }), vin),
          el("label", { class: "o" }, el("span", { text: "Kết quả" }), ketQua),
          el("label", { class: "o" }, el("span", { text: "Ngày cài" }), ngayCai),
          el("label", { class: "o" }, el("span", { text: "Số tiền thu" }), soTien),
          el("label", { class: "o" }, el("span", { text: "Ngày thu" }), ngayThu),
          el("label", { class: "hop-kiem rong" }, daThu, "Đã thu tiền"),
          el("label", { class: "o rong" }, el("span", { text: "Ghi chú" }), ghiChu)),
        loi, luu,
        el("button", { class: "nut rong-het cach-tren", type: "button", onclick: dong }, "Huỷ")));
    document.body.append(man); ten.focus();
  }

  // ---------- hồ sơ xe ----------
  function veHoSo() {
    const k = S.chat.khach || {}; const lc = S.toi.lua_chon;
    const tuDien = (o) => (k.tu_dong || []).includes(o) ? el("span", { class: "tu-dien", text: "tự điền" }) : null;
    const dongXe = el("select", { id: "hs-dong" }, el("option", { value: "" }, "Chưa rõ"),
      lc.dong_xe.map((x) => el("option", { value: x, selected: k.dong_xe === x ? "selected" : null }, x)));
    const nam = el("input", { type: "number", id: "hs-nam", inputmode: "numeric", min: "2000", max: "2030", value: k.nam_xe || "" });
    const vin = el("input", { type: "text", id: "hs-vin", autocapitalize: "characters", spellcheck: "false", maxlength: "24", value: k.vin || "" });
    let usb = k.usb || "chua";
    const doanUsb = el("div", { class: "doan", role: "group", "aria-label": "USB" },
      Object.entries(lc.usb).map(([ma, nhan]) => el("button", { type: "button", "aria-pressed": String(usb === ma),
        onclick: (ev) => { usb = ma; for (const b of ev.target.parentNode.children) b.setAttribute("aria-pressed", String(b === ev.target)); } }, nhan)));
    const ketQua = el("select", { id: "hs-kq" }, Object.entries(lc.ket_qua).map(([ma, nhan]) =>
      el("option", { value: ma, selected: k.ket_qua === ma ? "selected" : null }, nhan)));
    const soTien = el("input", { type: "text", id: "hs-tien", inputmode: "numeric", placeholder: "VD 800000",
      value: k.so_tien === null || k.so_tien === undefined ? "" : String(k.so_tien) });
    const daThu = el("input", { type: "checkbox", id: "hs-thu", checked: !!k.da_thu });
    const ngayCai = el("input", { type: "date", id: "hs-ngay-cai", value: k.ngay_cai || "" });
    const ngayThu = el("input", { type: "date", id: "hs-ngay-thu", value: k.ngay_thu || "" });
    const ghiChu = el("textarea", { id: "hs-ghi", rows: "2", maxlength: "1000", value: k.ghi_chu || "" });
    const sdt = el("input", { type: "tel", id: "hs-sdt", inputmode: "tel", maxlength: "20", value: k.sdt || "" });
    const tenKh = S.chat.tay ? el("input", { type: "text", id: "hs-ten", maxlength: "80", value: k.ten || "" }) : null;
    const luu = el("button", { class: "nut nut-chinh", type: "submit" }, "Lưu hồ sơ");
    return el("form", { class: "ho-so", onsubmit: async (ev) => {
      ev.preventDefault(); luu.disabled = true;
      // Chỉ gửi ô anh Đạt thật sự đổi: ô gửi lên bị coi là "sửa tay" và máy thôi tự cập nhật ô đó.
      const moi = { dong_xe: dongXe.value, nam_xe: nam.value, vin: vin.value.replace(/[\s.-]/g, "").toUpperCase(), usb,
        ket_qua: ketQua.value, so_tien: soTien.value.replace(/[.,\s]/g, ""), da_thu: daThu.checked,
        ngay_cai: ngayCai.value, ngay_thu: ngayThu.value, ghi_chu: ghiChu.value, sdt: sdt.value.replace(/[\s.()-]/g, "") };
      if (tenKh) moi.ten = tenKh.value.trim();
      const cu = (o) => (k[o] === null || k[o] === undefined) ? "" : (o === "da_thu" ? !!k[o] : String(k[o]));
      const body = { id: S.cid };
      for (const [o, v] of Object.entries(moi)) if ((o === "da_thu" ? v : String(v)) !== cu(o)) body[o] = v;
      if (Object.keys(body).length === 1) { bao("Không có gì thay đổi."); luu.disabled = false; return; }
      try {
        const d = await goi("api/luu-khach", { method: "POST", body });
        S.chat.khach = d.khach; S.chat.giai_doan = d.giai_doan; bao("Đã lưu."); veChat();
      } catch (e) { bao(e.message, true); luu.disabled = false; }
    } },
      el("div", { class: "luoi" },
        tenKh ? el("label", { class: "o rong" }, el("span", { text: "Tên khách" }), tenKh) : null,
        el("label", { class: "o rong" }, el("span", { text: "Số điện thoại" }), sdt),
        el("label", { class: "o" }, el("span", {}, "Dòng xe", tuDien("dong_xe")), dongXe),
        el("label", { class: "o" }, el("span", {}, "Năm xe", tuDien("nam_xe")), nam),
        el("label", { class: "o rong" }, el("span", {}, "Mã VIN", tuDien("vin")), vin),
        el("div", { class: "o rong" }, el("span", {}, "USB", tuDien("usb")), doanUsb),
        el("label", { class: "o" }, el("span", { text: "Kết quả" }), ketQua),
        el("label", { class: "o" }, el("span", { text: "Số tiền thu" }), soTien),
        el("label", { class: "o" }, el("span", { text: "Ngày cài" }), ngayCai),
        el("label", { class: "o" }, el("span", { text: "Ngày thu" }), ngayThu),
        el("label", { class: "hop-kiem rong" }, daThu, "Đã thu tiền"),
        el("label", { class: "o rong" }, el("span", { text: "Ghi chú" }), ghiChu)),
      el("div", { class: "hang-nut" }, el("span", { class: "gian" }), luu));
  }

  // ---------- doanh thu ----------
  async function veDoanhThu() {
    const than = $("than");
    const trang = el("div", { class: "trang", id: "trang-dt" }); than.append(trang);
    const ky = (ma, nhan) => el("button", { type: "button", "aria-pressed": String(S.ky === ma), onclick: () => { S.ky = ma; veDoanhThu2(); } }, nhan);
    trang.append(el("div", { class: "doan", role: "group", "aria-label": "Kỳ báo cáo" },
      ky("hom_nay", "Hôm nay"), ky("tuan", "Tuần này"), ky("thang", "Tháng này"), ky("tu_chon", "Tự chọn")),
    el("div", { id: "dt-noi-dung" }));
    veDoanhThu2();
  }

  async function veDoanhThu2() {
    const trang = $("trang-dt"); if (!trang) return;
    for (const b of trang.querySelectorAll(".doan button")) b.setAttribute("aria-pressed", "false");
    const nd = $("dt-noi-dung");
    const chon = [...trang.querySelectorAll(".doan button")][["hom_nay", "tuan", "thang", "tu_chon"].indexOf(S.ky)];
    if (chon) chon.setAttribute("aria-pressed", "true");
    const khoang = S.ky === "tu_chon" ? el("div", { class: "hang cach-tren" },
      el("label", { class: "o" }, el("span", { text: "Từ ngày" }), el("input", { type: "date", value: S.tu, onchange: (e) => { S.tu = e.target.value; veDoanhThu2(); } })),
      el("label", { class: "o" }, el("span", { text: "Đến ngày" }), el("input", { type: "date", value: S.den, onchange: (e) => { S.den = e.target.value; veDoanhThu2(); } })))
      : null;
    let d;
    try { d = await goi("api/doanh-thu?ky=" + S.ky + "&tu=" + encodeURIComponent(S.tu) + "&den=" + encodeURIComponent(S.den)); }
    catch (e) { dat(nd, khoang || "", el("p", { class: "loi", text: e.message })); return; }
    S.dt = d;
    if (d.doi_chieu.chua_khop.length) {
      try { S.dsTatCa = (await goi("api/khach?loc=tat_ca")).ds; } catch (e) { S.dsTatCa = []; }
    }
    const theSo =(nhan, giaTri, ghi, lop) => el("div", { class: "the-so " + (lop || "") },
      el("div", { class: "nhan", text: nhan }), el("div", { class: "gia-tri", text: giaTri }), ghi ? el("div", { class: "ghi", text: ghi }) : null);
    const canhBao = [];
    if (d.gia_moi_ma === null) canhBao.push("Chưa nhập giá mỗi mã nên chưa tính được chi phí và lợi nhuận. Vào Cài đặt để nhập.");
    if (d.ca_thieu_so_tien.length) canhBao.push(d.ca_thieu_so_tien.length + " ca đã thu tiền nhưng chưa ghi số tiền.");
    if (d.ngay_co_the_thieu.length) canhBao.push("Ngày " + d.ngay_co_the_thieu.join(", ") + ": Zalo báo có lúc mất kết nối, có thể thiếu tin gửi anh Luyện. Bấm Đối chiếu lại sau.");
    if (d.ngay_loi.length) canhBao.push("Đối chiếu lỗi ngày " + d.ngay_loi.join(", ") + ".");
    const ngayDs = el("input", { type: "date", value: d.den });
    dat(nd, 
      khoang || "",
      el("div", { class: "chu-phu cach-tren", text: "Từ " + d.tu + " đến " + d.den }),
      el("div", { class: "so-lieu" },
        theSo("Lợi nhuận", tien(d.loi_nhuan), "Doanh thu trừ chi phí mã", "lon"),
        theSo("Doanh thu", tien(d.doanh_thu), d.so_ca_thu_tien + " ca"),
        theSo("Chi phí mã", tien(d.chi_phi), d.so_ma + " mã × " + (d.gia_moi_ma === null ? "?" : tien(d.gia_moi_ma))),
        theSo("Ca cài thành công", String(d.so_ca_thanh_cong), ""),
        theSo("Mã gửi anh Luyện", String(d.so_ma), "")),
      canhBao.map((c) => el("div", { class: "canh-bao", text: c })),
      el("section", { class: "muc" },
        el("h3", { text: "Đối chiếu mã gửi anh Luyện" }),
        el("p", { class: "phu", text: S.toi.co_chat_luyen ? "Máy tự đối chiếu mỗi tối. Bấm để chạy ngay cho một ngày." : "Chưa chọn chat anh Luyện ở trang quản trị." }),
        el("div", { class: "hang" }, el("label", { class: "o" }, el("span", { text: "Ngày" }), ngayDs),
          el("button", { class: "nut", disabled: !S.toi.co_chat_luyen, onclick: async (ev) => {
            ev.target.disabled = true; bao("Đang đối chiếu…");
            try {
              const r = await goi("api/doi-soat", { method: "POST", body: { ngay: ngayDs.value } });
              bao(r.dang_chay ? "Đang có lượt đối chiếu khác chạy." : ("Xong: " + r.so_tin + " tin, " + r.so_ma_moi + " mã mới" +
                (r.so_anh ? ", " + r.so_anh + " ảnh cần đếm tay" : "") + (r.co_the_thieu ? ", có thể thiếu tin" : "") + "."));
              veDoanhThu2();
            } catch (e) { bao(e.message, true); ev.target.disabled = false; }
          } }, "Đối chiếu ngay"))),
      bangMa("Mã chưa khớp ca nào", "Ghép tay với khách nếu đúng.", d.doi_chieu.chua_khop, true),
      bangCa("Ca thành công chưa có mã", d.doi_chieu.ca_khong_ma),
      bangMa("Mã đã khớp", "", d.doi_chieu.khop, false));
  }

  function bangMa(tieuDe, phu, ds, choGhep) {
    if (!ds.length) return null;
    const khachDs = S.dsTatCa || [];
    return el("section", { class: "muc" }, el("h3", { text: tieuDe + " (" + ds.length + ")" }), phu ? el("p", { class: "phu", text: phu }) : null,
      el("table", { class: "bang" },
        el("thead", {}, el("tr", {}, el("th", { text: "Mã" }), el("th", { text: "Ngày" }), el("th", { text: "Lần gửi" }), el("th", { text: "Khách" }))),
        el("tbody", {}, ds.map((m) => el("tr", {},
          el("td", { class: "ma", text: m.ma }), el("td", { text: m.ngay }), el("td", { text: String(m.so_lan) }),
          el("td", {}, choGhep && khachDs.length ? el("select", { "aria-label": "Ghép mã với khách", onchange: async (ev) => {
            try { await goi("api/ghep-ma", { method: "POST", body: { ma_id: m.ma_id, id: ev.target.value || 0 } }); bao("Đã ghép."); veDoanhThu2(); }
            catch (e) { bao(e.message, true); }
          } }, el("option", { value: "" }, "Chọn khách…"), khachDs.map((k) => el("option", { value: String(k.id) }, k.ten)))
            : (m.khach ? m.khach.ten : "—")))))));
  }

  function bangCa(tieuDe, ds) {
    if (!ds.length) return null;
    return el("section", { class: "muc" }, el("h3", { text: tieuDe + " (" + ds.length + ")" }),
      el("table", { class: "bang" }, el("tbody", {}, ds.map((k) => el("tr", {}, el("td", { text: k.ten || "Khách" }), el("td", { text: k.ngay_cai })))))) ;
  }

  // ---------- cài đặt ----------
  async function veCaiDat() {
    const than = $("than"); const trang = el("div", { class: "trang" }); than.append(trang);
    let d;
    try { d = (await goi("api/cai-dat")).cai_dat; } catch (e) { trang.append(el("p", { class: "loi", text: e.message })); return; }
    const so = (v) => v === null || v === undefined ? "" : String(v);
    const f = {
      gia_moi_ma: el("input", { type: "text", inputmode: "numeric", value: so(d.gia_moi_ma), placeholder: "Chưa có" }),
      gia_ban: el("input", { type: "text", inputmode: "numeric", value: so(d.gia_ban), placeholder: "Chưa có" }),
      tinh_phi_theo: el("select", {}, el("option", { value: "ma_khac_nhau", selected: d.tinh_phi_theo === "ma_khac_nhau" ? "selected" : null }, "Mỗi mã khác nhau tính một lần"),
        el("option", { value: "moi_lan_gui", selected: d.tinh_phi_theo === "moi_lan_gui" ? "selected" : null }, "Mỗi lần gửi tính một lần")),
      doanh_thu_theo: el("select", {}, el("option", { value: "ngay_thu", selected: d.doanh_thu_theo === "ngay_thu" ? "selected" : null }, "Theo ngày thu tiền"),
        el("option", { value: "ngay_cai", selected: d.doanh_thu_theo === "ngay_cai" ? "selected" : null }, "Theo ngày cài")),
      kieu_ma: el("select", {}, Object.entries(S.toi.lua_chon.kieu_ma).map(([ma, nhan]) => el("option", { value: ma, selected: d.kieu_ma === ma ? "selected" : null }, nhan))),
      gio_doi_soat: el("input", { type: "time", value: d.gio_doi_soat }),
      nhac_sau_gio: el("input", { type: "number", min: "1", max: "720", value: so(d.nhac_sau_gio) }),
      nhac_cach_ngay: el("input", { type: "number", min: "1", max: "60", value: so(d.nhac_cach_ngay) }),
      link_nhom: el("input", { type: "text", value: d.link_nhom || "", placeholder: "https://zalo.me/g/..." }),
      loi_nhac_usb: el("textarea", { rows: "3", value: d.loi_nhac_usb || "" }),
      tu_soan: el("input", { type: "checkbox", checked: !!d.tu_soan }),
    };
    const o = (nhan, k, ghi) => el("label", { class: "o" }, el("span", { text: nhan }), f[k], ghi ? el("small", { class: "chu-phu", text: ghi }) : null);
    const mkCu = el("input", { type: "password", autocomplete: "current-password" });
    const mkMoi = el("input", { type: "password", autocomplete: "new-password", minlength: "10" });
    trang.append(
      el("form", { onsubmit: async (ev) => {
        ev.preventDefault();
        const body = {};
        for (const [k, e] of Object.entries(f)) body[k] = e.type === "checkbox" ? e.checked : e.value;
        try { await goi("api/cai-dat", { method: "POST", body }); S.toi = await goi("api/toi"); bao("Đã lưu cài đặt."); }
        catch (e) { bao(e.message, true); }
      } },
        el("h3", { text: "Tiền" }),
        o("Giá mỗi mã anh Luyện tính (đồng)", "gia_moi_ma", "Để trống nếu chưa chốt; khi đó chi phí, lợi nhuận hiện dấu ?"),
        o("Giá bán mặc định mỗi ca (đồng)", "gia_ban", "Tự điền vào ca khi đánh dấu Đã cài"),
        o("Tính phí mã", "tinh_phi_theo"), o("Tính doanh thu", "doanh_thu_theo"),
        el("h3", { text: "Đối chiếu mã" }),
        o("Kiểu mã gửi anh Luyện", "kieu_ma"), o("Giờ tự đối chiếu mỗi tối", "gio_doi_soat"),
        el("h3", { text: "Chăm khách" }),
        S.toi.ai_tu_tra_loi ? el("p", { class: "chu-phu", text: "AI đang tự trả lời khách trên Zalo. Muốn đổi sang chế độ AI chỉ soạn nháp, nhờ anh Việt Anh đổi ở trang quản trị." })
          : el("label", { class: "hop-kiem" }, f.tu_soan, "AI tự soạn nháp khi khách nhắn (anh vẫn bấm gửi)"),
        o("Link nhóm Zalo hỗ trợ", "link_nhom"),
        o("Khách im bao nhiêu giờ thì vào mục Cần nhắc USB", "nhac_sau_gio"),
        o("Nhắc lại cách nhau tối thiểu (ngày)", "nhac_cach_ngay"),
        o("Lời dặn AI khi soạn tin nhắc USB", "loi_nhac_usb"),
        el("button", { class: "nut nut-chinh rong-het", type: "submit" }, "Lưu cài đặt")),
      el("form", { class: "muc", onsubmit: async (ev) => {
        ev.preventDefault();
        try { await goi("api/doi-mat-khau", { method: "POST", body: { cu: mkCu.value, moi: mkMoi.value } }); bao("Đã đổi mật khẩu, mời đăng nhập lại."); dangXuat(true); }
        catch (e) { bao(e.message, true); }
      } },
        el("h3", { text: "Đổi mật khẩu" }),
        el("label", { class: "o" }, el("span", { text: "Mật khẩu hiện tại" }), mkCu),
        el("label", { class: "o" }, el("span", { text: "Mật khẩu mới (tối thiểu 10 ký tự)" }), mkMoi),
        el("button", { class: "nut", type: "submit" }, "Đổi mật khẩu")),
      el("div", { class: "muc" }, el("button", { class: "nut nut-nguy", onclick: () => dangXuat(false) }, "Đăng xuất")));
  }

  // ---------- khởi động ----------
  S.token = docToken();
  if (!S.token) veDangNhap("");
  else batDau().catch((e) => veDangNhap(e.message));
})();
