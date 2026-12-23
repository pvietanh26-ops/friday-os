"use strict";
// Trang plugin Hạn mức: một trang, hai chế độ. FRIDAY chủ: "Hạn mức nhân viên". FRIDAY nhân viên: "Hạn mức của bạn".
// Mọi chữ lấy từ máy (tên, địa chỉ FRIDAY nhân viên báo về) đi vào DOM bằng textContent, không qua innerHTML.

const API = "/ext/friday-han-muc/api/";
const TRANG = document.getElementById("trang");
const TRANG_THAI = {
  dang_chay: ["Đang chạy", "chay"], da_ngat: ["Đã ngắt", "ngat"], mat_lien_lac: ["Mất liên lạc", "mat"],
  chua_noi: ["Chưa nối", ""], may_la: ["Mã đang dùng ở máy khác", "mat"], thu_hoi: ["Đã thu hồi mã", ""],
};

function el(tag, thuoc, ...con) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(thuoc || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "on") for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
    else if (k === "class") e.className = v;
    // CSP style-src 'self' chặn thuộc tính style viết thẳng; đặt qua CSSOM thì được.
    else if (k === "style") e.style.cssText = v;
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of con.flat()) if (c !== null && c !== undefined && c !== false) e.append(c instanceof Node ? c : String(c));
  return e;
}

function trieu(n) {
  const x = Math.max(0, Number(n) || 0) / 1e6;
  if (x >= 10) return String(Math.round(x));
  return x.toFixed(1).replace(/\.0$/, "").replace(".", ",");
}

function ngayThang(isoNgay) {
  const [y, m, d] = isoNgay.split("-");
  return `${d}/${m}`;
}

function congNgay(isoNgay, so) {
  const d = new Date(isoNgay + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + so);
  return d.toISOString().slice(0, 10);
}

function lamMoi(tuan) { return `thứ Hai ${ngayThang(congNgay(tuan, 7))}, 0h`; }

function truoc(luc) {
  if (!luc) return "chưa báo";
  const giay = Math.max(0, Date.now() / 1000 - luc);
  if (giay < 60) return "vừa xong";
  if (giay < 3600) return `${Math.floor(giay / 60)} phút trước`;
  if (giay < 86400) return `${Math.floor(giay / 3600)} giờ trước`;
  return `${Math.floor(giay / 86400)} ngày trước`;
}

function gioPhut(luc) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Ho_Chi_Minh", hour: "2-digit",
    minute: "2-digit", day: "2-digit", month: "2-digit", hourCycle: "h23" }).formatToParts(new Date(luc * 1000))
    .map((x) => [x.type, x.value]));
  return `${p.hour}:${p.minute} ${p.day}/${p.month}`;
}

let hen;
function bao(chu) {
  const b = document.getElementById("thong-bao");
  b.textContent = chu;
  b.hidden = false;
  clearTimeout(hen);
  hen = setTimeout(() => { b.hidden = true; }, 4000);
}

async function goi(duong, than) {
  const r = await fetch(API + duong, than === undefined ? { credentials: "same-origin" } : {
    method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(than),
  });
  let d = {};
  try { d = await r.json(); } catch (e) { /* trả về không phải JSON */ }
  if (!r.ok) throw new Error(d.loi || d.error || `Lỗi ${r.status}`);
  return d;
}

function soTrieu(chu) {
  const x = Number(String(chu).trim().replace(",", "."));
  return Number.isFinite(x) ? Math.round(x * 1e6) : NaN;
}

// ---------------------------------------------------------------- FRIDAY nhân viên
async function veNhanVien(th) {
  document.getElementById("tieu-de").textContent = "Hạn mức của bạn";
  document.title = "Hạn mức của bạn";
  const tong = th.tran + th.so_du_mua;
  const pt = tong > 0 ? Math.min(100, Math.round(th.dung * 100 / tong)) : 100;
  const muaCon = Math.max(0, th.so_du_mua - Math.max(0, th.dung - th.tran));
  const nutKiem = el("button", { class: "nut", on: { click: kiemTraLai } }, "Kiểm tra lại");
  const db = th.dong_bo || {};
  const dongBo = db.loi
    ? el("p", { class: "loi" }, "Chưa đồng bộ được với FRIDAY quản lý: " + db.loi)
    : el("p", { class: "phu" }, db.luc_ok ? "Đồng bộ với FRIDAY quản lý lần cuối: " + gioPhut(db.luc_ok)
                                          : "Chưa đồng bộ với FRIDAY quản lý lần nào.");
  TRANG.replaceChildren(
    th.bi_chan ? el("div", { class: "ngat-hop" }, th.loi_chan, el("div", { class: "hang", style: "margin-top:10px" },
      el("button", { class: "nut", on: { click: kiemTraLai } }, "Kiểm tra lại"))) : "",
    el("section", { class: "muc" },
      el("h2", {}, th.ten ? `Hạn mức của ${th.ten}` : "Hạn mức của bạn"),
      el("p", { class: "phu" }, `Tuần ${ngayThang(th.tuan)} – ${ngayThang(congNgay(th.tuan, 6))}. Đếm mọi token như trang Mức dùng.`),
      el("div", { class: "lon" }, `Tuần này ${trieu(th.dung)} / ${trieu(th.tran)} `, el("small", {}, "triệu token")),
      el("div", { class: "thanh" + (th.bi_chan ? " het" : pt >= 80 ? " canh" : "") }, el("i", { style: `width:${pt}%` })),
      el("p", { class: "phu" }, [`${pt}%`, `Còn ${trieu(th.con_lai)} triệu`, `Mua thêm còn ${trieu(muaCon)} triệu`,
        `Làm mới: ${lamMoi(th.tuan)}`].join(" · "))),
    el("section", { class: "muc" },
      el("h2", {}, "Đồng bộ"), dongBo,
      el("p", { class: "phu" }, `Trần tuần và hạn mức mua thêm do người quản lý đặt. Muốn thêm: ${th.lien_he}.`),
      nutKiem),
  );
}

async function kiemTraLai(e) {
  const nut = e.currentTarget;
  nut.disabled = true;
  try {
    const th = await goi("kiem-tra-lai", {});
    bao(th.ket_qua && th.ket_qua.ok ? "Đã lấy hạn mức mới nhất." : (th.ket_qua && th.ket_qua.loi) || "Chưa đồng bộ được.");
    await veNhanVien(th);
  } catch (err) {
    bao(err.message);
    nut.disabled = false;
  }
}

// ---------------------------------------------------------------- FRIDAY chủ
let moDong = null;
let maVuaTao = null;

async function veChu() {
  document.getElementById("tieu-de").textContent = "Hạn mức nhân viên";
  document.title = "Hạn mức nhân viên";
  const d = await goi("ds");
  const bang = el("tbody");
  for (const nv of d.nhan_vien) {
    const [chu, lop] = TRANG_THAI[nv.trang_thai] || [nv.trang_thai, ""];
    const dong = el("tr", { class: "bam" + (moDong === nv.id ? " mo" : ""), on: { click: () => { moDong = moDong === nv.id ? null : nv.id; veChu(); } } },
      el("td", {}, el("b", {}, nv.ten)),
      el("td", {}, nv.dia_chi || "–"),
      el("td", { class: "so" }, `${trieu(nv.dung_tuan)}/${trieu(nv.tran_tuan)} tr`),
      el("td", { class: "so" }, `${trieu(nv.con_lai)} tr`),
      el("td", { class: "so" }, nv.so_du_con ? `${trieu(nv.so_du_con)} tr` : "0"),
      el("td", {}, truoc(nv.bao_luc)),
      el("td", {}, el("span", { class: "nhan " + lop }, chu)));
    bang.append(dong);
    if (moDong === nv.id) bang.append(await chiTiet(nv));
  }
  TRANG.replaceChildren(
    el("section", { class: "muc" },
      el("h2", {}, "Hạn mức nhân viên"),
      el("p", { class: "phu" }, `Tuần này ${ngayThang(d.tuan)} – ${ngayThang(congNgay(d.tuan, 6))}. Làm mới: ${lamMoi(d.tuan)}. ` +
        "Bấm một dòng để xem dùng theo ngày, đổi trần, cộng thêm, tạo hoặc thu hồi mã nối."),
      maVuaTao ? hopMa(maVuaTao) : "",
      d.nhan_vien.length ? el("table", {},
        el("thead", {}, el("tr", {}, el("th", {}, "Nhân viên"), el("th", {}, "FRIDAY ở đâu"), el("th", { class: "so" }, "Tuần này"),
          el("th", { class: "so" }, "Còn"), el("th", { class: "so" }, "Mua thêm còn"), el("th", {}, "Báo lần cuối"),
          el("th", {}, "Trạng thái"))), bang)
        : el("p", { class: "phu" }, "Chưa có nhân viên nào. Thêm ở ô bên dưới.")),
    themNhanVien(),
    lienHe(d.lien_he),
  );
}

function hopMa(m) {
  const chep = el("button", { class: "nut cham nho", on: { click: async () => {
    try { await navigator.clipboard.writeText(m.ma); bao("Đã chép mã nối."); } catch (e) { bao("Không chép được, hãy bôi đen mã để chép."); }
  } } }, "Chép mã");
  return el("div", { class: "ma-hop" },
    el("b", {}, `Mã nối của ${m.ten} (chỉ hiện một lần)`),
    el("code", {}, m.ma),
    el("div", { class: "hang" }, chep,
      el("button", { class: "nut phu-nut nho", on: { click: () => { maVuaTao = null; veChu(); } } }, "Đã lưu, ẩn mã")),
    el("p", { class: "phu", style: "margin:8px 0 0" },
      "Dán mã vào tệp /etc/friday-han-muc.json trên máy của nhân viên (xem hướng dẫn cài). Không gửi mã qua nhóm chat."));
}

async function chiTiet(nv) {
  const ct = await goi(`chi-tiet?id=${nv.id}`);
  const ngay = Object.keys(ct.ngay).sort();
  const luoi = el("div", { class: "ngay" }, ngay.map((n) => el("div", {}, ngayThang(n), el("b", {}, trieu(ct.ngay[n])))));
  const oTran = el("input", { class: "so", value: trieu(nv.tran_tuan).replace(",", "."), inputmode: "decimal" });
  const oCong = el("input", { class: "so", placeholder: "50", inputmode: "decimal" });
  const oGhi = el("input", { placeholder: "Ghi chú, ví dụ: chuyển khoản ngày 23/12" });
  const hanh = async (fn, xong) => { try { await fn(); bao(xong); await veChu(); } catch (e) { bao(e.message); } };
  const so = ct.cong_them.length ? el("table", {}, el("tbody", {}, ct.cong_them.map((c) => el("tr", {},
    el("td", {}, gioPhut(c.luc)), el("td", { class: "so" }, (c.so_token < 0 ? "−" : "+") + trieu(Math.abs(c.so_token)) + " tr"),
    el("td", {}, c.ghi_chu || "")))))
    : el("p", { class: "phu" }, "Chưa cộng thêm lần nào.");
  const nutMa = el("button", { class: "nut phu-nut nho", on: { click: () => hanh(async () => {
    const kq = await goi("ma-noi", { id: nv.id });
    maVuaTao = { ten: nv.ten, ma: kq.ma_noi };
  }, "Đã tạo mã nối mới. Mã cũ (nếu có) hết dùng được.") } }, nv.co_ma ? "Tạo mã mới" : "Tạo mã nối");
  return el("tr", { class: "chi-tiet" }, el("td", { colspan: "7" }, el("div", { class: "cot" },
    el("div", {},
      el("b", {}, "Dùng 28 ngày gần nhất (triệu token)"), luoi,
      el("div", { class: "hang", style: "margin-top:12px" }, "Trần tuần", oTran, "triệu token",
        el("button", { class: "nut nho", on: { click: () => hanh(() => goi("tran", { id: nv.id, tran_tuan: soTrieu(oTran.value) }),
          "Đã đổi trần, áp dụng từ tuần này.") } }, "Đổi trần")),
      el("div", { class: "hang", style: "margin-top:12px" }, nutMa,
        nv.trang_thai === "may_la" ? el("button", { class: "nut cham nho", on: { click: () => hanh(() => goi("xac-nhan-may", { id: nv.id }),
          "Đã nhận máy mới.") } }, "Xác nhận máy mới") : "",
        nv.co_ma && nv.trang_thai !== "thu_hoi" ? el("button", { class: "nut do nho", on: { click: () => hanh(() => goi("thu-hoi", { id: nv.id }),
          "Đã thu hồi mã. FRIDAY của bạn này sẽ báo mất liên lạc.") } }, "Thu hồi mã") : "")),
    el("div", {},
      el("b", {}, "Sổ cộng thêm"), so,
      el("div", { class: "hang", style: "margin-top:10px" }, "Cộng", oCong, "triệu token", oGhi,
        el("button", { class: "nut cham nho", on: { click: () => hanh(() => goi("cong-them", { id: nv.id, so_token: soTrieu(oCong.value), ghi_chu: oGhi.value }),
          "Đã ghi vào sổ cộng thêm.") } }, "Cộng thêm")),
      el("p", { class: "phu", style: "margin-top:6px" }, "Sổ chỉ thêm dòng. Nhập nhầm thì ghi một dòng âm kèm lý do.")))));
}

function themNhanVien() {
  const oTen = el("input", { placeholder: "Tên nhân viên" });
  const oTran = el("input", { class: "so", value: "300", inputmode: "decimal" });
  return el("section", { class: "muc" },
    el("h2", {}, "Thêm nhân viên"),
    el("p", { class: "phu" }, "Thêm tên trước, rồi bấm vào dòng của bạn đó để tạo mã nối."),
    el("div", { class: "hang" }, oTen, "Trần tuần", oTran, "triệu token",
      el("button", { class: "nut", on: { click: async () => {
        try {
          const kq = await goi("nhan-vien", { ten: oTen.value, tran_tuan: soTrieu(oTran.value) });
          moDong = kq.id;
          bao("Đã thêm nhân viên.");
          await veChu();
        } catch (e) { bao(e.message); }
      } } }, "Thêm nhân viên")));
}

function lienHe(hienTai) {
  const o = el("input", { class: "dai", value: hienTai });
  return el("section", { class: "muc" },
    el("h2", {}, "Dòng liên hệ khi bị ngắt"),
    el("p", { class: "phu" }, "Hiện cho nhân viên sau chữ “Muốn dùng tiếp:” khi hết hạn mức tuần."),
    el("div", { class: "hang" }, o, el("button", { class: "nut", on: { click: async () => {
      try { await goi("cai-dat", { lien_he: o.value }); bao("Đã lưu dòng liên hệ."); await veChu(); } catch (e) { bao(e.message); }
    } } }, "Lưu")));
}

// ---------------------------------------------------------------- khởi động
(async () => {
  try {
    const th = await goi("tinh-hinh");
    if (th.vai === "chu") await veChu();
    else await veNhanVien(th);
  } catch (e) {
    TRANG.replaceChildren(el("p", { class: "loi" }, "Không tải được trang: " + e.message));
  }
})();
