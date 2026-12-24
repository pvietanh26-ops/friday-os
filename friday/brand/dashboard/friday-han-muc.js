/* FRIDAY OS - vien han muc token tuan nay, canh vong "Han muc goi" trong khung chat (plugin friday-han-muc, 23/12/2026).
   Chi hien tren FRIDAY nhan vien: hoi /ext/friday-han-muc/api/tinh-hinh luc mo trang va moi 60 giay; FRIDAY chu
   (vai "chu") hoac plugin dang tat (404) thi khong ve gi. Bam vao vien mo trang Han muc (co nut Kiem tra lai).
   Chu hien ra lay qua tu dien giao dien (khoa han_muc.* trong dashboard/i18n/vi.json, en.json; friday/rebrand.py dat
   lai), ve lai khi tu dien nap xong hay doi ngon ngu (su kien "javis:i18n"). Loi chan tu may chu gui ve giu nguyen. */
(function () {
  "use strict";

  function trieu(n) {
    var x = Math.max(0, Number(n) || 0) / 1e6;
    if (x >= 10) return String(Math.round(x));
    return x.toFixed(1).replace(/\.0$/, "").replace(".", ",");
  }

  function thoat(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function khoaTho(k) { return k; }

  // dich(khoa, bien) = t() cua dashboard/i18n/index.js (thay {ten} bang bien). Khong truyen thi hien khoa tho.
  function veVien(d, dich) {
    var tr = typeof dich === "function" ? dich : khoaTho;
    if (!d || d.vai !== "nhan_vien") return "";
    if (d.bi_chan) {
      var loi = thoat(d.loi_chan || tr("han_muc.het_chi_tiet"));
      return '<button type="button" class="fhm-vien het" title="' + loi + '" aria-label="' + loi + '">' +
        thoat(tr("han_muc.het")) + "</button>";
    }
    var tong = (d.tran || 0) + (d.so_du_mua || 0);
    var pt = tong > 0 ? Math.min(100, Math.round((d.dung || 0) * 100 / tong)) : 100;
    var mua = Math.max(0, (d.so_du_mua || 0) - Math.max(0, (d.dung || 0) - (d.tran || 0)));
    var so = trieu(d.dung) + "/" + trieu(d.tran);
    var tieu = thoat(tr("han_muc.tieu", { so: so, pt: pt }) + (mua ? tr("han_muc.mua_con", { con: trieu(mua) }) : ""));
    return '<button type="button" class="fhm-vien' + (pt >= 80 ? " canh" : "") + '" title="' + tieu +
      '" aria-label="' + tieu + '"><span>' + so + " " + thoat(tr("han_muc.don_vi")) + "</span><i data-pt=\"" + pt +
      '"></i></button>';
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = { veVien: veVien, trieu: trieu };
    return;
  }

  var hop = null;
  function gan(html) {
    var noi = document.getElementById("cpChips");
    if (!noi) return;
    if (!hop) {
      hop = document.createElement("span");
      hop.className = "fhm-hop";
      var vong = document.getElementById("limitBtn");
      if (vong && vong.parentNode === noi) noi.insertBefore(hop, vong.nextSibling);
      else noi.appendChild(hop);
      hop.addEventListener("click", function () { window.open("/ext/friday-han-muc/", "_blank", "noopener"); });
    }
    hop.innerHTML = html;
    hop.hidden = !html;
    var thanh = hop.querySelector("i[data-pt]");
    if (thanh) thanh.style.width = thanh.getAttribute("data-pt") + "%";
  }

  var dung = false;
  var cuoi = null;
  function ve() { gan(veVien(cuoi, window.t)); }
  window.addEventListener("javis:i18n", function () { if (cuoi) ve(); });
  function hoi() {
    if (dung) return;
    fetch("/ext/friday-han-muc/api/tinh-hinh", { credentials: "same-origin" })
      .then(function (r) {
        if (r.status === 404) {   // plugin chua cai hoac dang tat: an luon muc Han muc tren thanh ben (friday/theme.css)
          dung = true;
          document.documentElement.classList.add("fhm-tat");
          return null;
        }
        return r.ok ? r.json() : null;
      })
      .then(function (d) {
        if (d && d.vai === "chu") dung = true;
        cuoi = d;
        ve();
      })
      .catch(function () { /* mat mang: giu vien cu */ });
  }

  function bat() {
    hoi();
    setInterval(hoi, 60000);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bat);
  else bat();
})();
