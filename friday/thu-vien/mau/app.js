(() => {
  const $ = (s, g = document) => g.querySelector(s);
  const $$ = (s, g = document) => [...g.querySelectorAll(s)];
  const goc = document.documentElement;
  const rong = matchMedia("(min-width: 1180px)");
  const bodau = (s) => s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d");
  const luu = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* trình duyệt chặn lưu */ } };

  // Mục lục: màn rộng thì ghim, màn hẹp thì là ngăn kéo.
  const menu = $("#menu"), man = $(".man"), nutMenu = $(".nut-menu");
  function moMenu(mo) {
    const keo = !rong.matches;
    menu.classList.toggle("mo", mo && keo);
    man.hidden = !(mo && keo);
    nutMenu.setAttribute("aria-expanded", String(mo && keo));
    menu.inert = keo && !mo;
    if (mo && keo) (menu.querySelector("[aria-current]") || $("a", menu)).focus();
  }
  nutMenu.onclick = () => moMenu(!menu.classList.contains("mo"));
  man.onclick = () => moMenu(false);
  rong.addEventListener("change", () => moMenu(false));
  addEventListener("keydown", (e) => {
    if (e.key === "Escape" && menu.classList.contains("mo")) { moMenu(false); nutMenu.focus(); }
  });

  // Chuyển trang theo #bai hoặc #bai--muc.
  const trang = new Map($$(".trang").map((t) => [t.dataset.trang, t]));
  let dau = true;
  function di() {
    if (location.hash === "#noi-dung") return;
    const [bai, muc] = location.hash.slice(1).split("--");
    const t = trang.get(bai) || trang.get("trang-chu");
    const nha = t.dataset.trang === "trang-chu";
    const cu = $(".trang:not([hidden])");
    trang.forEach((x) => { x.hidden = x !== t; });
    document.title = nha ? "Thư viện Friday" : t.dataset.ten + " · Thư viện Friday";
    $$("a", menu).forEach((a) => {
      const dung = !nha && a.getAttribute("href") === "#" + t.dataset.trang;
      if (dung) { a.setAttribute("aria-current", "page"); a.scrollIntoView({ block: "nearest" }); } else a.removeAttribute("aria-current");
    });
    moMenu(false);
    const dich = muc && document.getElementById(bai + "--" + muc);
    if (dich) dich.scrollIntoView();
    else { scrollTo(0, 0); if (!dau && cu !== t) $("h1", t).focus({ preventScroll: true }); }
    dau = false;
  }
  addEventListener("hashchange", di);
  di();
  // Bấm lại đúng link đang mở vẫn phải cuộn tới mục đó.
  document.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) di();
  });

  // Nền sáng, tối.
  $(".nut-nen").onclick = () => {
    const toi = goc.dataset.theme ? goc.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    goc.dataset.theme = toi ? "light" : "dark";
    luu("fr-tv-nen", goc.dataset.theme);
  };

  // Chép.
  $$(".chep").forEach((b) => {
    b.onclick = async () => {
      const o = b.parentElement.querySelector("code, blockquote");
      try { await navigator.clipboard.writeText(o.textContent); b.textContent = "Đã chép"; }
      catch (e) { getSelection().selectAllChildren(o); b.textContent = "Đã chọn, bấm Ctrl+C"; }
      setTimeout(() => { b.textContent = "Chép"; }, 1800);
    };
  });

  // Tìm: không phân biệt dấu, ưu tiên khớp ở câu hỏi.
  const hop = $(".tim"), o = $("#o-tim"), kq = $(".kq"), so = $(".so-kq");
  const kho = $$(".muc").map((m) => {
    const t = m.closest(".trang"), h = $("h2", m).firstChild.textContent;
    const than = $$("p, li, td, pre, blockquote", m).filter((x) => !x.querySelector("p, li, td")).map((x) => x.textContent.trim()).join(" ");
    return { h, than, bai: t.dataset.ten, phan: t.dataset.phan, url: "#" + m.id,
      hk: bodau(h), bk: bodau(t.dataset.ten), tk: bodau(than) };
  });
  const goiY = ["quên mật khẩu", "cài đặt", "Zalo", "chi phí", "sao lưu", "hết hạn mức"];
  const tao = (tag, chu, lop) => { const e = document.createElement(tag); e.textContent = chu; if (lop) e.className = lop; return e; };
  function tim() {
    const cau = bodau(o.value.trim()), tu = cau.split(/\s+/).filter(Boolean);
    kq.replaceChildren();
    if (!tu.length) {
      so.textContent = "Mọi người hay tìm:";
      goiY.forEach((g) => {
        const b = tao("button", g, "goi-y"); b.type = "button";
        b.onclick = () => { o.value = g; tim(); o.focus(); };
        const li = document.createElement("li"); li.className = "nho-li"; li.append(b); kq.append(li);
      });
      return;
    }
    const co = (s, w) => (" " + s).includes(" " + w) ? 2 : s.includes(w) && w.length > 2 ? 1 : 0;
    const ra = kho.map((k) => {
      let d = 0;
      for (const w of tu) {
        const x = 6 * co(k.hk, w) + 3 * co(k.bk, w) + co(k.tk, w);
        if (!x) return null;
        d += x;
      }
      if (k.hk.includes(cau)) d += 20; else if (k.tk.includes(cau)) d += 6;
      return { k, d };
    }).filter(Boolean).sort((a, b) => b.d - a.d).slice(0, 20);
    so.textContent = ra.length ? ra.length + (ra.length === 20 ? " kết quả gần nhất" : " kết quả") : "Chưa có bài nào khớp. Thử từ ngắn hơn, ví dụ \"Zalo\" hoặc \"mật khẩu\".";
    ra.forEach(({ k }) => {
      const a = document.createElement("a"); a.href = k.url;
      const vt = k.tk.length === k.than.length ? k.tk.indexOf(tu[0]) - 40 : 0;
      const v = vt > 0 ? k.than.indexOf(" ", vt) + 1 : 0;
      a.append(tao("small", k.phan + " · " + k.bai), tao("b", k.h), tao("span", (v ? "..." : "") + k.than.slice(v, v + 130) + (k.than.length > v + 130 ? "..." : "")));
      a.onclick = () => hop.close();
      const li = document.createElement("li"); li.append(a); kq.append(li);
    });
  }
  const moTim = () => { if (hop.open) return; o.value = ""; tim(); hop.showModal(); o.focus(); };
  $$(".nut-tim").forEach((b) => { b.onclick = moTim; });
  o.oninput = tim;
  $("form", hop).onsubmit = (e) => { if (e.submitter && document.activeElement !== o) return; e.preventDefault(); const a = $("a", kq); if (a) a.click(); };
  $("form button", hop).onclick = (e) => { if (e.detail) { e.preventDefault(); hop.close(); } };
  hop.onclick = (e) => { if (e.target === hop) hop.close(); };
  addEventListener("keydown", (e) => {
    if ((e.key === "/" && !/INPUT|TEXTAREA/.test(e.target.tagName)) || (e.key === "k" && (e.metaKey || e.ctrlKey))) { e.preventDefault(); moTim(); }
  });
})();
