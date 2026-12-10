/* Trang quản trị CRM DatCarPlay (chỉ anh Việt Anh, đăng nhập FRIDAY). Không dùng innerHTML: tên chat Zalo do người ngoài đặt. */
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
  /** Thay con của một nút, bỏ qua giá trị rỗng và trải phẳng danh sách (replaceChildren tự nó in "null"). */
  function dat(nut, ...con) {
    nut.replaceChildren(...con.flat(Infinity).filter((x) => x !== null && x !== undefined && x !== false && x !== ""));
  }
  let hen = null;
  function bao(chu, loi) {
    const b = $("thong-bao"); b.textContent = chu; b.className = "thong-bao" + (loi ? " loi" : ""); b.hidden = false;
    clearTimeout(hen); hen = setTimeout(() => { b.hidden = true; }, loi ? 6000 : 2600);
  }
  async function goi(duong, opts) {
    const o = Object.assign({ method: "GET", credentials: "same-origin", cache: "no-store" }, opts || {});
    if (o.body !== undefined && !(o.body instanceof FormData)) { o.headers = { "Content-Type": "application/json" }; o.body = JSON.stringify(o.body); }
    const r = await fetch(BASE + duong, o);
    let d = {}; try { d = await r.json(); } catch (e) { d = {}; }
    if (r.status === 401) throw new Error("Cần đăng nhập FRIDAY trước (mở trang chính FRIDAY, đăng nhập, rồi tải lại trang này).");
    if (!r.ok) throw new Error(d.loi || d.error || ("Lỗi " + r.status));
    return d;
  }

  async function ve() {
    const qt = $("qt");
    let d;
    try { d = await goi("qt/tong-quan"); } catch (e) { qt.replaceChildren(el("p", { class: "loi", text: e.message })); return; }
    const cd = d.cai_dat;
    const muc = (tieuDe, phu, ...con) => el("section", { class: "muc" }, el("h3", { text: tieuDe }), phu ? el("p", { class: "phu", text: phu }) : null, ...con);

    // 1. nick + chat anh Luyện + chat bỏ qua
    // Nick đang lưu mà Zalo tạm mất kết nối vẫn giữ trong ô chọn, để bấm Lưu không xoá mất cấu hình.
    const nickDs = d.nick.slice();
    if (cd.conn_id && !nickDs.some((n) => n.id === cd.conn_id)) nickDs.push({ id: cd.conn_id, label: cd.conn_id + " (đang lưu, hiện không kết nối)", theo_doi: true });
    const nick = el("select", {}, el("option", { value: "" }, "Chọn nick Zalo…"),
      nickDs.map((n) => el("option", { value: n.id, selected: cd.conn_id === n.id ? "selected" : null },
        n.label + (n.theo_doi ? "" : " (chưa bật ghi hội thoại)"))));
    // Bot mã: chat để nick nhắn VIN và nhận mã; nhóm Zalo nhận mã.
    const tatCa = d.tat_ca_chat || [];
    const nhanChat = (c) => (c.ten || c.chat) + (c.nhom ? " (nhóm)" : "");
    const botMa = el("select", {}, el("option", { value: "" }, "Chưa chọn (chưa tự xin mã)"),
      tatCa.map((c) => el("option", { value: c.chat, selected: cd.bot_ma_chat === c.chat ? "selected" : null }, nhanChat(c))));
    const nhomMa = el("select", {}, el("option", { value: "" }, "Chưa chọn"),
      tatCa.filter((c) => c.nhom).map((c) => el("option", { value: c.chat, selected: cd.nhom_nhan_ma === c.chat ? "selected" : null }, nhanChat(c))));
    const mauXin = el("input", { type: "text", value: cd.mau_xin_ma || "{vin}" });
    const mauTra = el("textarea", { rows: "2", value: cd.mau_tra_ma || "" });
    const tuXin = el("input", { type: "checkbox", checked: cd.xin_ma_tu_dong !== false });
    const tranMa = el("input", { type: "number", min: "1", max: "500", value: String(cd.tran_ma_moi_ngay || 50) });
    const choMa = el("input", { type: "number", min: "30", max: "1800", value: String(cd.cho_ma_giay || 120) });
    const luuMa = el("button", { class: "nut nut-chinh", onclick: async () => {
      const c = tatCa.find((x) => x.chat === botMa.value);
      try {
        const r = await goi("qt/cai-dat", { method: "POST", body: { bot_ma_chat: botMa.value, bot_ma_nhom: !!(c && c.nhom),
          nhom_nhan_ma: nhomMa.value, mau_xin_ma: mauXin.value, mau_tra_ma: mauTra.value, xin_ma_tu_dong: tuXin.checked,
          tran_ma_moi_ngay: tranMa.value, cho_ma_giay: choMa.value } });
        bao(r.canh_bao || "Đã lưu. Bot tư vấn không trả lời trong chat bot mã và nhóm nhận mã."); ve();
      } catch (e) { bao(e.message, true); }
    } }, "Lưu");
    const boQua = new Set(cd.bo_qua_chat || []);
    const dsBoQua = el("div", { class: "khung-cuon" },
      d.chat_rieng.length ? d.chat_rieng.map((c) => el("label", { class: "hop-kiem" },
        el("input", { type: "checkbox", value: c.chat, checked: boQua.has(c.chat), onchange: (ev) => {
          ev.target.checked ? boQua.add(c.chat) : boQua.delete(c.chat); } }), c.ten || c.chat))
        : el("p", { class: "phu", text: "Chọn nick và lưu trước, danh sách chat sẽ hiện ở đây." }));
    const tuTraLoi = el("input", { type: "checkbox", checked: cd.ai_tu_tra_loi !== false });
    const luuNoi = el("button", { class: "nut nut-chinh", onclick: async () => {
      try { await goi("qt/cai-dat", { method: "POST", body: { conn_id: nick.value, bo_qua_chat: [...boQua], ai_tu_tra_loi: tuTraLoi.checked } }); bao("Đã lưu."); ve(); }
      catch (e) { bao(e.message, true); }
    } }, "Lưu");

    // 2. bot
    const canhBot = [];
    if (cd.conn_id && !d.bot.length) canhBot.push("Nick này chưa có bot nào gắn. Cần một bot gắn vào nick thì AI mới trả lời hay soạn nháp được.");
    for (const b of d.bot) {
      if (b.enabled && cd.ai_tu_tra_loi === false) canhBot.push("Bot \"" + b.name + "\" đang BẬT. Nên tắt: CRM chỉ cần bot để soạn nháp, bật lên bot có thể tự trả lời khách.");
      if (cd.ai_tu_tra_loi === false && b.muc_quyen && b.muc_quyen !== "suggest") canhBot.push("Bot \"" + b.name + "\" đang ở quyền \"" + b.muc_quyen + "\". Nên để Chỉ gợi ý (suggest).");
    }

    // 3. tài khoản anh Đạt
    const ten = el("input", { type: "text", value: "datcarplay", autocapitalize: "none", spellcheck: "false" });
    const mk = el("input", { type: "password", autocomplete: "new-password", minlength: "10" });
    const nguoiDung = (viec, t, mkv) => goi("qt/nguoi-dung", { method: "POST", body: { viec, ten: t, mk: mkv || "" } })
      .then(() => { bao("Xong."); ve(); }).catch((e) => bao(e.message, true));

    // 4. media
    const tep = el("input", { type: "file", accept: ".mp4,.mov,.jpg,.jpeg,.png,.webp" });

    const linkTrang = location.origin + BASE;
    dat(qt, 
      el("p", { class: "chu-phu" }, "Trang CRM: ", el("a", { href: BASE, target: "_blank", rel: "noopener", class: "lien-ket", text: linkTrang }),
        " ", el("a", { href: BASE, target: "_blank", rel: "noopener", class: "nut nut-nho nut-chinh" }, "Mở trang CRM"),
        ". Anh và anh Đạt đăng nhập bằng tài khoản ở mục 3."),
      muc("1. Nick Zalo", "Nick là nick Zalo cá nhân của anh Đạt đã nối ở trang Kết nối của FRIDAY.",
        el("label", { class: "o" }, el("span", { text: "Nick Zalo" }), nick),
        el("div", { class: "o" }, el("span", { text: "Chat không phải khách (người nhà, bạn bè): CRM bỏ qua" }), dsBoQua),
        el("label", { class: "hop-kiem" }, tuTraLoi, "Bot tự trả lời khách (bỏ tick: AI chỉ soạn nháp, anh Đạt bấm gửi)"),
        luuNoi),
      muc("Bot mã", "Đủ tên, số điện thoại, VIN, đời xe là nick tự nhắn cho bot mã (mỗi lần một VIN), nhận mã, ghi vào hồ sơ khách và nhắn lên nhóm nhận mã.",
        el("label", { class: "o" }, el("span", { text: "Chat với bot mã" }), botMa),
        el("label", { class: "o" }, el("span", { text: "Mẫu tin xin mã (bắt buộc có {vin}; dùng được {ten} {sdt} {dong_xe} {nam_xe} {xe})" }), mauXin),
        el("label", { class: "o" }, el("span", { text: "Nhóm Zalo nhận mã" }), nhomMa),
        el("label", { class: "o" }, el("span", { text: "Mẫu tin trả mã lên nhóm (bắt buộc có {ma})" }), mauTra),
        el("label", { class: "hop-kiem" }, tuXin, "Tự xin mã khi khách đủ thông tin"),
        el("div", { class: "hang" }, el("label", { class: "o" }, el("span", { text: "Tối đa mã mỗi ngày" }), tranMa),
          el("label", { class: "o" }, el("span", { text: "Chờ bot mã trả lời (giây)" }), choMa)),
        luuMa),
      muc("2. Bot của nick", cd.ai_tu_tra_loi === false ? "Chế độ AI chỉ soạn nháp: bot chỉ cần có, nên TẮT." : "Chế độ bot tự trả lời: bot phải BẬT. CRM gợi ý bước kế tiếp của từng khách cho bot.",
        d.bot.length ? el("table", { class: "bang" }, el("tbody", {}, d.bot.map((b) => el("tr", {},
          el("td", { text: b.name }), el("td", { text: b.enabled ? "Đang bật" : "Tắt" }), el("td", { text: b.muc_quyen || "" }), el("td", { text: b.brain || "" })))))
          : null,
        canhBot.map((c) => el("div", { class: "canh-bao", text: c })),
        !canhBot.length && d.bot.length ? el("p", { class: "phu", text: cd.ai_tu_tra_loi === false ? "Ổn: bot tắt, quyền Chỉ gợi ý." : (d.bot.some((b) => b.enabled) ? "Ổn: bot đang bật, tự trả lời khách." : "Bot đang TẮT: khách sẽ không được trả lời tự động.") }) : null),
      muc("3. Tài khoản anh Đạt", "Mật khẩu tối thiểu 10 ký tự. Đổi mật khẩu thì mọi phiên cũ bị đăng xuất. Đưa mật khẩu cho anh Đạt trực tiếp, không gửi qua tin nhắn.",
        d.nguoi_dung.length ? el("table", { class: "bang" }, el("tbody", {}, d.nguoi_dung.map((u) => el("tr", {},
          el("td", { text: u.ten }), el("td", { text: u.so_phien + " phiên đang mở" }),
          el("td", {}, el("button", { class: "nut nut-nho", onclick: () => nguoiDung("thu_hoi", u.ten) }, "Đăng xuất mọi máy")),
          el("td", {}, el("button", { class: "nut nut-nho nut-nguy", onclick: () => { if (confirm("Xoá tài khoản " + u.ten + "?")) nguoiDung("xoa", u.ten); } }, "Xoá"))))))
          : null,
        el("div", { class: "hang" },
          el("label", { class: "o" }, el("span", { text: "Tên đăng nhập" }), ten),
          el("label", { class: "o" }, el("span", { text: "Mật khẩu mới" }), mk),
          el("button", { class: "nut nut-chinh", onclick: () => nguoiDung("dat", ten.value, mk.value).then(() => { mk.value = ""; }) }, "Tạo hoặc đặt lại"))),
      muc("4. Video, ảnh feedback", "Video .mp4/.mov tối đa 100 MB, ảnh .jpg/.png/.webp tối đa 10 MB. Anh Đạt chọn gửi từ trang chat.",
        d.media.length ? el("table", { class: "bang" }, el("tbody", {}, d.media.map((m) => el("tr", {},
          el("td", { text: m.loai === "video" ? "Video" : "Ảnh" }), el("td", { text: m.ten }),
          el("td", {}, el("button", { class: "nut nut-nho nut-nguy", onclick: async () => {
            if (!confirm("Xoá " + m.ten + "?")) return;
            try { await goi("qt/media-xoa", { method: "POST", body: { id: m.id } }); ve(); } catch (e) { bao(e.message, true); }
          } }, "Xoá"))))))
          : null,
        el("div", { class: "hang" }, el("label", { class: "o" }, el("span", { text: "Chọn file" }), tep),
          el("button", { class: "nut", onclick: async (ev) => {
            if (!tep.files.length) { bao("Chưa chọn file.", true); return; }
            const fd = new FormData(); fd.append("tep", tep.files[0]);
            ev.target.disabled = true; bao("Đang tải lên…");
            try { await goi("qt/media", { method: "POST", body: fd }); bao("Đã tải lên."); ve(); }
            catch (e) { bao(e.message, true); ev.target.disabled = false; }
          } }, "Tải lên"))));
  }
  ve();
})();
