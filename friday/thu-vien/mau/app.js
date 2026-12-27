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

  // Hiệu ứng cuộn. Mỗi vật ẩn khi mở trang, tới lúc lọt vào màn hình thì bật lên, vật cùng đợt lần lượt nối nhau.
  // Hoạt cảnh và sơ đồ từng bước chỉ chạy khi thấy được một nửa, cuộn qua thì dừng, quay lại thì chạy tiếp.
  const it = matchMedia("(prefers-reduced-motion: reduce)");
  const co = "IntersectionObserver" in window;
  const VAT = ".cards > li, .flow > li, .vaora li, .vaora .giua, .vaora > i, .chon .hoi, .chon li, .buoc > li, .cham > li, .bang tr, .hang > li";
  const GOP = ".so-cau, .cards, .flow, .vaora, .chon, .buoc, .cham, .bang, .duoc, .muc-luc section, .hai-cua, .can";
  const vat = (t) => $$(".trang > header > *, .trong-bai, .muc > *, .da-hoc, .chuyen, .cua, .hd > *, .buoi, .the-nhom li, .nha > .loc, .nha > section > h2, .muc-luc section > div, " + VAT, t).filter((x) => !x.matches(GOP));
  const batLen = co && new IntersectionObserver((ds) => ds.filter((x) => x.isIntersecting).forEach((x, i) => {
    batLen.unobserve(x.target);
    x.target.style.setProperty("--tre", Math.min(i * 65, 780) + "ms");
    x.target.classList.replace("an", "thay");
  }), { rootMargin: "0px 0px -9% 0px" });

  // Bộ chạy từng bước, dùng chung cho .canh (hoạt cảnh) và .chay (sơ đồ).
  const may = new Map();
  $$(".canh, .chay").forEach((k) => {
    const buoc = $$("ol > li", k), nut = $(".lai", k), vats = $$(".vat", k), laCanh = k.matches(".canh");
    let i = buoc.length - 1, hen = 0, thay = false;
    const ve = () => {
      vats.forEach((v) => v.classList.toggle("hien", +v.dataset.tu <= i + 1 && i + 1 <= +v.dataset.den));
      buoc.forEach((b, n) => {
        if (laCanh) n === i ? b.firstChild.setAttribute("aria-current", "step") : b.firstChild.removeAttribute("aria-current");
        else b.className = n < i ? "xong" : n > i ? "cho" : i === buoc.length - 1 ? "" : "dang";
      });
      nut.style.visibility = i === buoc.length - 1 ? "" : "hidden"; // giữ chỗ để trang không nhảy
    };
    const tiep = () => { clearTimeout(hen); if (thay && i < buoc.length - 1) hen = setTimeout(() => { i += 1; ve(); tiep(); }, laCanh ? 2100 : 1100); };
    const m = {
      dau() { if (it.matches) return; i = 0; ve(); tiep(); },
      nhin(co) { thay = co; if (co) tiep(); else clearTimeout(hen); },
    };
    nut.onclick = m.dau;
    nut.hidden = it.matches;
    if (laCanh) buoc.forEach((b, n) => { b.firstChild.onclick = () => { clearTimeout(hen); i = n; ve(); }; });
    ve();
    may.set(k, m);
  });
  const nhin = co && new IntersectionObserver((ds) => ds.forEach((x) => may.get(x.target.closest(".canh, .chay")).nhin(x.intersectionRatio >= .5)), { threshold: [0, .5] });
  function hieuUng(t) {
    if (!co) return;
    batLen.disconnect();
    nhin.disconnect();
    may.forEach((m) => m.nhin(false));
    $$(".canh, .chay", t).forEach((k) => { may.get(k).dau(); nhin.observe($(".san-khau", k) || k); });
    if (it.matches) return;
    vat(t).forEach((x) => { x.classList.remove("thay"); x.classList.add("an"); batLen.observe(x); });
  }

  // Hỏi đáp, Buổi học: lọc theo chữ và theo nhóm.
  const ganLoc = (t) => {
    const vat = $$("[data-nhom]", t).map((d) => [d, bodau(d.textContent)]);
    const chu = $(".loc input", t), nhom = $(".loc select", t);
    const loc = () => {
      const tu = bodau(chu.value).split(/\s+/).filter(Boolean), n = nhom ? nhom.value : "";
      let dem = 0;
      vat.forEach(([d, c]) => {
        const co = (!n || d.dataset.nhom === n) && tu.every((x) => c.includes(x));
        d.hidden = !co;
        dem += co;
      });
      $$(".hd", t).forEach((s) => { s.hidden = !$("details:not([hidden])", s); });
      $(".so-cau", t).textContent = tu.length || n ? (dem ? "Có " + dem + " kết quả" : "Không có gì khớp. Thử chữ ngắn hơn.") : "";
    };
    chu.oninput = () => { loc(); const g = $(".the-nhom", t); if (g) g.hidden = !!chu.value.trim(); };
    $$("[data-toi]", t).forEach((b) => {
      b.onclick = () => {
        const h = $("#nhom-hoi-" + b.dataset.toi + " h2");
        h.scrollIntoView({ behavior: it.matches ? "auto" : "smooth" });
        h.focus({ preventScroll: true });
      };
    });
    if (nhom) nhom.onchange = loc;
  };
  $$(".co-loc").forEach(ganLoc);

  // Vạch tiến độ đọc ở mép dưới thanh đầu.
  const vach = $(".doc");
  let cho = false;
  const veVach = () => { cho = false; const h = goc.scrollHeight - innerHeight; vach.style.transform = "scaleX(" + (h > 0 ? Math.min(1, scrollY / h) : 0) + ")"; };
  addEventListener("scroll", () => { if (!cho) { cho = true; requestAnimationFrame(veVach); } }, { passive: true });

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

  // Video: bấm mới tải trình phát, sang bài khác thì tắt. Ở Buổi học, trình phát mở ngay dưới buổi đó.
  let tatVideo = () => {};
  addEventListener("hashchange", () => tatVideo());
  const ganVideo = (g) => $$("a[data-nhung]", g).forEach((a) => {
    a.onclick = (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      const dangMo = a.dataset.mo;
      tatVideo();
      if (dangMo) return;
      const k = document.createElement("iframe"), buoi = a.closest(".buoi");
      k.src = a.dataset.nhung;
      k.title = buoi ? $("h2", buoi).textContent : a.textContent;
      k.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      k.allowFullscreen = true;
      k.referrerPolicy = "strict-origin-when-cross-origin";
      if (buoi) { buoi.append(k); a.textContent = "Đóng video"; a.dataset.mo = "1"; } else { a.replaceWith(k); k.focus(); }
      tatVideo = () => {
        if (buoi) { k.remove(); a.textContent = "Xem ngay"; delete a.dataset.mo; } else k.replaceWith(a);
        tatVideo = () => {};
      };
    };
  });
  ganVideo(document);

  // Buổi học: máy chủ giữ khóa, đúng mật khẩu mới trả danh sách. Máy đã vào một lần thì nhớ, đổi mật khẩu là phải nhập lại.
  const cua = $(".cua-khoa"), dsKhoa = $(".ds-khoa"), loiMk = $("#loi-mk"), KHOA = "fr-tv-khoa";
  const bao = (chu) => { loiMk.textContent = chu; loiMk.classList.add("loi"); };
  async function moBuoiHoc(mk, tuNho) {
    const nut = $("button", cua);
    nut.disabled = true;
    try {
      const ma = btoa(String.fromCharCode(...new TextEncoder().encode("thanh-vien:" + mk)));
      const r = await fetch("/thanh-vien/buoi-hoc.html", { headers: { Authorization: "Basic " + ma }, credentials: "omit", cache: "no-store" });
      if (r.status === 401) {
        try { localStorage.removeItem(KHOA); } catch (e) { /* trình duyệt chặn lưu */ }
        bao(tuNho ? "Mật khẩu đã đổi. Nhập mật khẩu mới để xem tiếp." : "Mật khẩu chưa đúng. Xem lại chữ hoa, chữ thường rồi thử lại.");
        return;
      }
      if (!r.ok) throw new Error(r.status);
      dsKhoa.innerHTML = await r.text();
      ganLoc(dsKhoa);
      ganVideo(dsKhoa);
      cua.hidden = true;
      dsKhoa.hidden = false;
      luu(KHOA, mk);
      if (!tuNho) $("input", dsKhoa).focus({ preventScroll: true });
    } catch (e) {
      bao("Chưa mở được danh sách. Kiểm tra mạng rồi bấm lại.");
    } finally {
      nut.disabled = false;
    }
  }
  cua.onsubmit = (e) => { e.preventDefault(); moBuoiHoc(cua.elements.mk.value, false); };
  let nho = "";
  try { nho = localStorage.getItem(KHOA) || ""; } catch (e) { /* trình duyệt chặn lưu */ }
  const thuNho = () => { if (nho && location.hash === "#buoi-hoc") { const mk = nho; nho = ""; moBuoiHoc(mk, true); } };
  addEventListener("hashchange", thuNho);
  thuNho();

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
    while (di.nextNode()) if (!di.currentNode.parentElement.closest("h2, .chep, .lai, svg, figcaption, thead")) ra.push(di.currentNode.textContent);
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
