/* Hộp duyệt Fanpage - FRIDAY OS. Không thư viện ngoài. */
(function () {
  "use strict";
  if (!location.pathname.endsWith("/")) { location.replace(location.pathname + "/" + location.search); return; }
  const BASE = location.pathname;
  const $ = (s, g) => (g || document).querySelector(s);
  const $$ = (s, g) => Array.from((g || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const NHOM = { cho: ["cho_duyet", "can_sua", "het_han", "loi_dang"], hen: ["da_duyet", "da_hen_gio"], dang: ["da_dang"], loai: ["da_loai"] };
  const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
  let TQ = null, TAB = "cho", LOC = "";
  const chon = new Set();

  async function api(duong, opts) {
    const r = await fetch(BASE + duong, Object.assign({ credentials: "same-origin", headers: { "Content-Type": "application/json" } }, opts || {}));
    let d = {};
    try { d = await r.json(); } catch (e) { /* không phải JSON */ }
    if (r.status === 401) throw new Error("Phiên đăng nhập Friday đã hết, mở lại Friday rồi đăng nhập.");
    if (!r.ok) throw new Error(d.loi || d.error || ("Lỗi " + r.status));
    return d;
  }
  const gui = (duong, than) => api(duong, { method: "POST", body: JSON.stringify(than || {}) });

  function bao(chu, loi) {
    const el = document.createElement("div");
    el.className = loi ? "loi" : "";
    el.textContent = chu;
    $("#thong-bao").appendChild(el);
    setTimeout(() => el.remove(), loi ? 9000 : 5000);
  }

  function gioDep(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (isNaN(d)) return iso;
    const p = (n) => String(n).padStart(2, "0");
    return `${p(d.getHours())}:${p(d.getMinutes())} ${THU[d.getDay()]} ${p(d.getDate())}/${p(d.getMonth() + 1)}`;
  }
  function choInput(iso) {               // "2026-11-27T20:15:00+07:00" -> "2026-11-27T20:15" (giờ Việt Nam)
    if (!iso) return "";
    const m = String(iso).match(/^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2})/);
    return m ? m[1] : "";
  }
  const tuInput = (v) => (v ? v + ":00+07:00" : "");
  const tenTrang = (ma) => ((TQ && TQ.dna.trang && TQ.dna.trang[ma]) || {}).ten || ma;

  async function hoi(tieuDe, chu) {
    $("#xac-nhan-tieu-de").textContent = tieuDe;
    $("#xac-nhan-chu").textContent = chu;
    const dlg = $("#hop-xac-nhan");
    dlg.returnValue = "";
    dlg.showModal();
    return new Promise((res) => dlg.addEventListener("close", () => res(dlg.returnValue === "ok"), { once: true }));
  }

  async function hoiLyDo(tieuDe) {
    $("#ly-do-tieu-de").textContent = tieuDe;
    const sel = $("#ly-do-nhom");
    sel.innerHTML = '<option value="">Chọn nhóm lý do</option>' + (TQ.nhom_ly_do || []).map((n) => `<option>${esc(n)}</option>`).join("");
    $("#ly-do-chu").value = "";
    const dlg = $("#hop-ly-do");
    dlg.returnValue = "";
    dlg.showModal();
    return new Promise((res) => dlg.addEventListener("close", () => {
      if (dlg.returnValue !== "ok") return res(null);
      res({ nhom: sel.value, ly_do: $("#ly-do-chu").value.trim() });
    }, { once: true }));
  }

  // ---------- đầu trang ----------
  async function taiTongQuan() {
    TQ = await api("api/tong-quan");
    $("#nao").textContent = "Não: " + TQ.nao + (TQ.dna.loi ? " · DNA: " + TQ.dna.loi : " · DNA phiên bản " + TQ.dna.phien_ban);
    const fb = $("#fb-trang-thai");
    fb.className = "huy-hieu " + (TQ.facebook ? "xau" : "tot");
    fb.title = TQ.facebook || "Đã nối Fanpage";
    fb.lastElementChild.textContent = TQ.facebook ? "Facebook chưa sẵn sàng" : "Facebook đã nối";
    const td = $("#tu-duyet-trang-thai");
    td.className = "huy-hieu " + (TQ.cai_dat.tu_duyet ? "tot" : "");
    td.lastElementChild.textContent = TQ.cai_dat.tu_duyet ? `Tự duyệt bật (từ ${TQ.cai_dat.nguong} điểm)` : "Tự duyệt tắt";
    const dem = TQ.dem || {};
    const tong = (ds) => ds.reduce((a, k) => a + (dem[k] || 0), 0);
    $("#so-cho").textContent = tong(NHOM.cho);
    $("#so-hen").textContent = tong(NHOM.hen);
    $("#so-dang").textContent = tong(NHOM.dang);
    $("#so-loai").textContent = tong(NHOM.loai);
    const loc = $("#loc-trang");
    const ma = Object.keys(TQ.dna.trang || {});
    loc.innerHTML = [["", "Tất cả trang"]].concat(ma.map((m) => [m, TQ.dna.trang[m].ten])).map(([m, t]) =>
      `<button class="chip" data-loc="${esc(m)}" aria-pressed="${LOC === m}">${esc(t)}</button>`).join("");
    loc.style.display = TAB === "cai" ? "none" : "";
  }

  // ---------- một thẻ bài ----------
  function theBai(it) {
    const cham = it.cham || {};
    const loi = it.loi_ma || [];
    const nang = loi.filter((x) => x.muc_do === "nang").length;
    const diem = cham.diem == null ? null : Number(cham.diem);
    const lopDiem = diem == null ? "khong" : (cham.pass ? "dat" : "chua");
    const tt = it.trang_thai || "cho_duyet";
    const nhan = (TQ.nhan_trang_thai || {})[tt] || tt;
    const coChon = NHOM.cho.includes(tt);
    const sp = (TQ.dna.san_pham || []).filter((p) => (p.trang || []).includes(it.trang));
    const spOpt = '<option value="">Không gắn sản phẩm</option>' + sp.map((p) =>
      `<option value="${esc(p.ma)}" ${p.ma === it.san_pham ? "selected" : ""}>${esc(p.ten)}${p.binh_luan_link && p.link ? " (bình luận link)" : ""}</option>`).join("");
    const chiTiet = (cham.chi_tiet || []).map((c) =>
      `<div><span>${esc(c.muc)}<small>${esc(c.ly_do)}</small></span><b>${esc(c.diem)}${c.toi_da != null ? "/" + esc(c.toi_da) : ""}</b></div>`).join("");
    const co = loi.map((x) => `<li class="${esc(x.muc_do)}"><span class="muc">${x.muc_do === "nang" ? "Cờ đỏ" : "Xem lại"}</span>
      <span>${esc(x.mo_ta)}${x.tim_thay ? ` <code>${esc(x.tim_thay)}</code>` : ""}${x.dong ? ` (dòng ${x.dong})` : ""}</span></li>`).join("");
    const soLieu = it.so_lieu ? `<table class="so-lieu"><thead><tr><th>Mốc</th><th>Cảm xúc</th><th>Bình luận</th><th>Chia sẻ</th><th>Tiếp cận</th><th>Lượt bấm</th></tr></thead><tbody>${
      ["1h", "6h", "24h", "72h"].filter((m) => it.so_lieu[m]).map((m) => { const s = it.so_lieu[m];
        return `<tr><td>${m}</td><td>${esc(s.cam_xuc ?? "")}</td><td>${esc(s.binh_luan ?? "")}</td><td>${esc(s.chia_se ?? "")}</td><td>${esc(s.tiep_can ?? "-")}</td><td>${esc(s.luot_bam ?? "-")}</td></tr>`; }).join("")
    }</tbody></table>` : "";
    let nut = "";
    if (NHOM.cho.includes(tt) || tt === "da_duyet") {
      nut = `<label>Giờ đăng<input type="datetime-local" class="gio" value="${esc(choInput(it.gio_dang))}"></label>
        <label>Sản phẩm<select class="sp">${spOpt}</select></label>
        <button class="nut chinh" data-viec="duyet">Duyệt và hẹn giờ</button>
        <button class="nut" data-viec="sua">Sửa</button>
        <button class="nut" data-viec="tra">Trả về sửa</button>
        <button class="nut nguy" data-viec="loai">Loại</button>`;
    } else if (tt === "da_hen_gio") {
      nut = `<span class="phu">Facebook sẽ đăng lúc <b>${esc(gioDep(it.gio_dang))}</b> trên ${esc(it.fb_trang_ten || tenTrang(it.trang))}</span>
        <button class="nut nguy" data-viec="bo-hen">Bỏ hẹn</button>`;
    } else if (tt === "da_dang") {
      nut = it.fb_link ? `<a class="nut" href="${esc(it.fb_link)}" target="_blank" rel="noopener">Xem bài trên Facebook</a>` : "";
      if (it.binh_luan_id) nut += ` <span class="phu">Đã bình luận link</span>`;
      if (it.binh_luan_loi) nut += ` <span class="phu" style="color:var(--do)">Bình luận link lỗi: ${esc(it.binh_luan_loi)}</span>`;
    }
    return `<article class="bai ${it.anh ? "" : "khong-anh"}" data-ma="${esc(it.ma)}">
      ${it.anh ? `<img class="anh" loading="lazy" alt="Ảnh bài ${esc(it.ma)}" src="${BASE}api/anh?ma=${encodeURIComponent(it.ma)}&v=${encodeURIComponent(it.cap_nhat || "")}">` : ""}
      <div>
        <div class="bai-dau">
          ${coChon ? `<input type="checkbox" class="chon" aria-label="Chọn bài ${esc(it.ma)}" ${chon.has(it.ma) ? "checked" : ""}>` : ""}
          <div>
            <div class="bai-ma"><span>${esc(it.ma)}</span><span>${esc(tenTrang(it.trang))}</span><span class="trang-thai ${esc(tt)}">${esc(nhan)}</span>
              ${it.duyet_boi === "tu-dong" ? '<span class="trang-thai">Tự duyệt</span>' : ""}
              ${it.ngay_dang_du_kien ? `<span>dự kiến ${esc(it.ngay_dang_du_kien)}</span>` : ""}<span>${esc(it.so_tu || 0)} chữ</span></div>
            <h2>${esc(it.tieu_de || it.ma)}</h2>
          </div>
          <div class="diem ${lopDiem}" title="${esc(cham.ly_do || "")}"><b>${diem == null ? "?" : Math.round(diem)}</b><span>${diem == null ? "chưa chấm" : (cham.pass ? "AI chấm đạt" : "AI chấm chưa đạt")}</span></div>
        </div>
        ${co ? `<ul class="co">${co}</ul>` : ""}
        ${it.ly_do ? `<div class="ly-do-cu">Lý do lần trước (${esc(it.nhom_ly_do)}): ${esc(it.ly_do)}</div>` : ""}
        ${it.loi_dang && tt === "loi_dang" ? `<div class="loi-dang">Chưa hẹn được trên Facebook: ${esc(it.loi_dang)}</div>` : ""}
        ${chiTiet ? `<details><summary>Điểm từng mục ${cham.rubric ? "(" + esc(cham.rubric) + ")" : ""}</summary><div class="chi-tiet-diem">${chiTiet}</div>${cham.ly_do ? `<p class="phu">${esc(cham.ly_do)}</p>` : ""}</details>` : ""}
        <div class="van">${esc(it.noi_dung)}</div>
        ${soLieu}
        <div class="dieu-khien">${nut}</div>
      </div></article>`;
  }

  async function taiDs() {
    const ds = $("#ds");
    if (TAB === "cai") { await veCaiDat(); return; }
    ds.innerHTML = '<p class="phu">Đang tải...</p>';
    const d = await api("api/ds?trang_thai=" + NHOM[TAB].join(",") + (LOC ? "&trang=" + encodeURIComponent(LOC) : ""));
    const list = d.ds || [];
    if (TAB === "hen") list.sort((a, b) => String(a.gio_dang).localeCompare(String(b.gio_dang)));
    ds.innerHTML = list.length ? list.map(theBai).join("") :
      `<div class="trong">${TAB === "cho" ? "Chưa có bài nào chờ anh duyệt." : "Chưa có bài nào ở mục này."}</div>`;
    for (const it of list) {
      if (NHOM.cho.includes(it.trang_thai) && !it.gio_dang) {
        api("api/goi-y-gio?ma=" + encodeURIComponent(it.ma)).then((g) => {
          const o = $(`article[data-ma="${CSS.escape(it.ma)}"] .gio`);
          if (o && !o.value && g.gio) o.value = choInput(g.gio);
        }).catch(() => {});
      }
    }
    capNhatChon();
  }

  // ---------- cài đặt ----------
  async function veCaiDat() {
    const cd = TQ.cai_dat;
    const trang = TQ.dna.trang || {};
    let fbHtml = '<p class="phu">Đang đọc danh sách Trang...</p>';
    $("#ds").innerHTML = `<div class="cai-dat">
      <section class="o"><h3>Tự duyệt theo điểm</h3>
        <p>Chỉ áp cho bài Fanpage mới vào hộp, khi AI chấm đạt, lớp kiểm bằng mã không có lỗi nào và điểm từ ngưỡng trở lên. Tin gửi khách, quảng cáo, đơn hàng không bao giờ tự duyệt. Bài tự duyệt vẫn hẹn giờ thật trên Facebook.</p>
        <label class="cong-tac"><input type="checkbox" id="cd-tu-duyet" ${cd.tu_duyet ? "checked" : ""}> Bật tự duyệt</label>
        <div class="hang"><label>Ngưỡng điểm <input type="number" id="cd-nguong" min="70" max="100" value="${esc(cd.nguong)}"></label></div>
      </section>
      <section class="o"><h3>Nhịp đăng</h3>
        <div class="hang"><label>Số bài tối đa mỗi trang mỗi ngày <input type="number" id="cd-toi-da" min="1" max="5" value="${esc(cd.toi_da_moi_ngay)}"></label></div>
        <div class="hang"><label>Giờ yên lặng từ <input type="number" id="cd-yen-a" min="0" max="23" value="${esc(cd.gio_yen_lang[0])}"></label>
          <label>đến <input type="number" id="cd-yen-b" min="0" max="23" value="${esc(cd.gio_yen_lang[1])}"></label></div>
        <div class="hang"><label>Bài chờ quá bao nhiêu giờ thì hết hạn <input type="number" id="cd-het-han" min="12" max="336" value="${esc(cd.het_han_gio)}"></label></div>
      </section>
      <div><button class="nut chinh" id="cd-luu">Lưu cài đặt</button></div>
      <section class="o"><h3>Trang Facebook</h3><p>Ba trang trong trang DNA và Trang Facebook Friday đang nối. Muốn khớp chắc chắn thì điền <code>page_id</code> trong trang DNA.</p><div id="cd-fb">${fbHtml}</div></section>
      <section class="o"><h3>Sản phẩm và bình luận link</h3>${(TQ.dna.san_pham || []).map((p) =>
        `<p><b>${esc(p.ten)}</b>: ${p.link ? esc(p.link) : "chưa có link"} · bình luận link ${p.binh_luan_link ? "<b>đang bật</b>" : "đang tắt"} · trang ${esc((p.trang || []).join(", "))}</p>`).join("") || "<p>Chưa có sản phẩm.</p>"}
        <p>Bật hay tắt bình luận link bằng dòng <code>binh_luan_link</code> trong trang "DNA và sản phẩm" của não.</p></section>
    </div>`;
    try {
      const f = await api("api/trang-fb");
      const ds = f.trang || [];
      $("#cd-fb").innerHTML = (f.loi ? `<p class="canh-bao">${esc(f.loi)}</p>` : "") +
        Object.keys(trang).map((m) => {
          const t = trang[m];
          const khop = ds.find((p) => (t.page_id && p.id === t.page_id) || (!t.page_id && t.ten_facebook && String(p.ten).toLowerCase().includes(t.ten_facebook.toLowerCase())));
          return `<p><b>${esc(t.ten)}</b> (${esc(m)}): ${khop ? `khớp Trang <b>${esc(khop.ten)}</b> (${esc(khop.id)})` : '<span style="color:var(--do)">chưa khớp Trang nào</span>'}</p>`;
        }).join("") + (ds.length ? `<p class="phu">Trang đang nối: ${ds.map((p) => esc(p.ten)).join(", ")}</p>` : "");
    } catch (e) { $("#cd-fb").innerHTML = `<p class="canh-bao">${esc(e.message)}</p>`; }
    $("#cd-luu").addEventListener("click", async (ev) => {
      const bat = $("#cd-tu-duyet").checked;
      if (bat && !TQ.cai_dat.tu_duyet) {
        const ok = await hoi("Bật tự duyệt?", "Bài Fanpage đạt điều kiện sẽ được hẹn giờ đăng thật trên Facebook mà không chờ anh bấm duyệt. Anh vẫn bỏ hẹn được trước giờ đăng.");
        if (!ok) return;
      }
      ev.target.disabled = true;
      try {
        await gui("api/cai-dat", { tu_duyet: bat, nguong: +$("#cd-nguong").value, toi_da_moi_ngay: +$("#cd-toi-da").value,
          gio_yen_lang: [+$("#cd-yen-a").value, +$("#cd-yen-b").value], het_han_gio: +$("#cd-het-han").value });
        bao("Đã lưu cài đặt.");
        await taiTongQuan();
      } catch (e) { bao(e.message, true); } finally { ev.target.disabled = false; }
    });
  }

  // ---------- thao tác ----------
  async function lam(the, viec, nutBam) {
    const ma = the.dataset.ma;
    nutBam.disabled = true;
    try {
      if (viec === "duyet") {
        const gio = tuInput($(".gio", the).value);
        const sp = $(".sp", the) ? $(".sp", the).value : null;
        const nang = $$(".co li.nang", the).length;
        let xac = false;
        if (nang) {
          xac = await hoi("Bài còn cờ đỏ", `Bài còn ${nang} cờ đỏ của lớp kiểm bằng mã. Anh vẫn duyệt và hẹn giờ đăng?`);
          if (!xac) return;
        }
        const r = await gui("api/duyet", { ma, gio_dang: gio, san_pham: sp, xac_nhan_loi_nang: xac });
        if (r.bai.trang_thai === "da_hen_gio") bao(`Đã hẹn ${ma} lúc ${gioDep(r.bai.gio_dang)}.`);
        else bao(`${ma}: ${r.bai.loi_dang || "chưa hẹn được trên Facebook"}`, true);
      } else if (viec === "sua") {
        const van = $(".van", the);
        if (van.tagName === "TEXTAREA") {
          await gui("api/sua", { ma, noi_dung: van.value });
          bao(`Đã lưu bản sửa ${ma}, lớp mã đã kiểm lại.`);
        } else {
          const ta = document.createElement("textarea");
          ta.className = "van";
          ta.value = van.textContent;
          ta.setAttribute("aria-label", "Sửa nội dung bài " + ma);
          van.replaceWith(ta);
          ta.focus();
          nutBam.textContent = "Lưu bản sửa";
          return;
        }
      } else if (viec === "tra" || viec === "loai") {
        const kq = await hoiLyDo(viec === "loai" ? `Loại bài ${ma}` : `Trả bài ${ma} về sửa`);
        if (!kq) return;
        await gui(viec === "loai" ? "api/loai" : "api/tra-ve-sua", { ma, nhom: kq.nhom, ly_do: kq.ly_do });
        bao(viec === "loai" ? `Đã loại ${ma}.` : `Đã trả ${ma} về sửa.`);
      } else if (viec === "bo-hen") {
        if (!(await hoi("Bỏ hẹn giờ?", `Friday sẽ xoá bài hẹn ${ma} trên Facebook và đưa bài về Chờ duyệt.`))) return;
        await gui("api/bo-hen", { ma });
        bao(`Đã bỏ hẹn ${ma}.`);
      }
      chon.delete(ma);
      await taiTongQuan();
      await taiDs();
    } catch (e) { bao(e.message, true); } finally { nutBam.disabled = false; }
  }

  function capNhatChon() {
    $("#so-chon").textContent = `${chon.size} bài đã chọn`;
    $("#thanh-chon").classList.toggle("hien", chon.size > 0 && TAB === "cho");
  }

  document.addEventListener("click", (ev) => {
    const tab = ev.target.closest("[data-tab]");
    if (tab) {
      TAB = tab.dataset.tab;
      $$("[data-tab]").forEach((b) => b.setAttribute("aria-selected", String(b === tab)));
      $("#loc-trang").style.display = TAB === "cai" ? "none" : "";
      taiDs().catch((e) => bao(e.message, true));
      return;
    }
    const loc = ev.target.closest("[data-loc]");
    if (loc) {
      LOC = loc.dataset.loc;
      $$("[data-loc]").forEach((b) => b.setAttribute("aria-pressed", String(b === loc)));
      taiDs().catch((e) => bao(e.message, true));
      return;
    }
    const nut = ev.target.closest("[data-viec]");
    if (nut) { lam(nut.closest("article"), nut.dataset.viec, nut); return; }
    const anh = ev.target.closest("img.anh");
    if (anh) { $("#anh-lon").src = anh.src; $("#hop-anh").showModal(); }
  });
  document.addEventListener("change", (ev) => {
    if (ev.target.classList.contains("chon")) {
      const ma = ev.target.closest("article").dataset.ma;
      ev.target.checked ? chon.add(ma) : chon.delete(ma);
      capNhatChon();
    }
  });
  $("#bo-chon").addEventListener("click", () => { chon.clear(); $$(".chon").forEach((c) => (c.checked = false)); capNhatChon(); });
  $("#duyet-nhieu").addEventListener("click", async (ev) => {
    const ds = Array.from(chon);
    if (!ds.length) return;
    if (!(await hoi("Duyệt nhiều bài?", `Duyệt ${ds.length} bài và hẹn giờ theo giờ đăng mặc định của từng trang. Bài còn cờ đỏ sẽ bị bỏ qua để anh xem riêng.`))) return;
    ev.target.disabled = true;
    try {
      const r = await gui("api/duyet-nhieu", { ds });
      const ok = r.ket_qua.filter((x) => x.ok).length;
      bao(`Đã hẹn ${ok}/${ds.length} bài.`);
      r.ket_qua.filter((x) => !x.ok).forEach((x) => bao(`${x.ma}: ${x.loi}`, true));
      chon.clear();
      await taiTongQuan();
      await taiDs();
    } catch (e) { bao(e.message, true); } finally { ev.target.disabled = false; }
  });

  taiTongQuan().then(taiDs).catch((e) => { $("#ds").innerHTML = `<div class="trong">${esc(e.message)}</div>`; });
})();
