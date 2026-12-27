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
    const khu = t.dataset.khu || "";
    const cu = $(".trang:not([hidden])");
    goc.dataset.khu = khu;
    $('meta[name="theme-color"]').content = khu === "claude" ? "#D97757" : "#032D23";
    $$(".doi-khu a").forEach((a) => a.toggleAttribute("data-chon", a.dataset.khu === khu));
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
    hieuUng(t);
  }

  // Hiệu ứng: sơ đồ sáng dần từng bước, câu lớn được tô, mục hiện lên khi cuộn tới.
  // Chỉ ẩn thứ nằm dưới màn hình, nên tắt hiệu ứng thì trang vẫn đủ chữ.
  const it = matchMedia("(prefers-reduced-motion: reduce)");
  const hen = new WeakMap();
  function chay(o) {
    clearTimeout(hen.get(o));
    const buoc = $$("li", o), nut = $(".lai", o);
    if (it.matches) return;
    nut.hidden = false;
    nut.style.visibility = "hidden"; // giữ chỗ để trang không nhảy khi nút hiện ra
    buoc.forEach((x) => { x.className = "cho"; });
    let i = 0;
    const tiep = () => {
      if (i) buoc[i - 1].className = "xong";
      if (i < buoc.length) { buoc[i].className = "dang"; i += 1; hen.set(o, setTimeout(tiep, 1100)); } else nut.style.visibility = "";
    };
    tiep();
  }
  $$(".chay .lai").forEach((b) => { b.onclick = () => chay(b.parentElement); });
  const mat = "IntersectionObserver" in window && new IntersectionObserver((ds) => ds.forEach((x) => {
    if (!x.isIntersecting) return;
    mat.unobserve(x.target);
    x.target.classList.remove("an");
    x.target.classList.add("thay");
    if (x.target.matches(".chay")) chay(x.target);
  }), { rootMargin: "0px 0px -12% 0px" });
  function hieuUng(t) {
    if (!mat) return;
    mat.disconnect();
    $$(".an", t).forEach((x) => x.classList.remove("an"));
    $$(".chay, .cau, .mo-dau h1, .muc, .muc-luc section, .cua", t).forEach((x) => {
      if (x.classList.contains("thay")) return;
      if (!it.matches && x.matches(".muc, .muc-luc section") && x.getBoundingClientRect().top > innerHeight) x.classList.add("an");
      mat.observe(x);
    });
  }

  // Bài đã học, chỉ lưu trên máy người đọc.
  let hoc = new Set();
  try { hoc = new Set(JSON.parse(localStorage.getItem("fr-tv-hoc") || "[]")); } catch (e) { /* bỏ qua dữ liệu hỏng */ }
  function veHoc() {
    $$(".menu li a, .hang a").forEach((a) => a.classList.toggle("hoc", hoc.has(a.hash.slice(1))));
    $$(".da-hoc").forEach((b) => {
      const co = hoc.has(b.closest(".trang").dataset.trang);
      b.setAttribute("aria-pressed", String(co));
      b.textContent = co ? "Đã học" : "Đánh dấu đã học";
    });
    $$(".trang.nha[data-khu]").forEach((t) => {
      const ds = $$(".hang a", t), xong = ds.filter((a) => hoc.has(a.hash.slice(1))).length;
      const sau = ds.find((a) => !hoc.has(a.hash.slice(1))) || ds[0], td = $(".tien-do", t);
      td.hidden = !xong;
      $("span", td).textContent = "Đã học " + xong + " trên " + ds.length + " bài";
      $("progress", td).value = xong;
      const n = $(".hoc-tiep", t);
      n.href = sau.hash;
      n.textContent = (xong === ds.length ? "Xem lại bài " : xong ? "Học tiếp bài " : "Bắt đầu bài ") + $(".so", sau).textContent;
    });
  }
  $$(".da-hoc").forEach((b) => {
    b.onclick = () => {
      const s = b.closest(".trang").dataset.trang;
      if (!hoc.delete(s)) hoc.add(s);
      luu("fr-tv-hoc", JSON.stringify([...hoc]));
      veHoc();
    };
  });
  veHoc();

  addEventListener("hashchange", di);
  di();
  // Bấm lại đúng link đang mở vẫn phải cuộn tới mục đó.
  document.addEventListener("click", (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) di();
  });

  // Nền sáng, tối.
  $(".nut-nen").onclick = () => {
    goc.dataset.theme = goc.dataset.theme === "dark" ? "light" : "dark";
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
  function chu(m) {
    const ra = [], di = document.createTreeWalker(m, NodeFilter.SHOW_TEXT);
    while (di.nextNode()) if (!di.currentNode.parentElement.closest("h2, button, figcaption, thead")) ra.push(di.currentNode.textContent);
    return ra.join(" ").replace(/\s+/g, " ").replace(/ ([,.;:?!)])/g, "$1").trim();
  }
  const kho = $$(".muc").map((m) => {
    const t = m.closest(".trang"), h = $("h2", m).firstChild.textContent;
    const than = chu(m);
    return { h, than, bai: t.dataset.ten, phan: t.dataset.phan, url: "#" + m.id,
      hk: bodau(h), bk: bodau(t.dataset.ten), tk: bodau(than) };
  });
  const goiY = ["quên mật khẩu", "Duet", "skill", "Zalo", "chi phí", "hết hạn mức"];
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
