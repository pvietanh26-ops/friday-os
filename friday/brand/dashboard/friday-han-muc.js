/* FRIDAY OS - vien han muc token tuan nay, canh vong "Han muc goi" trong khung chat (plugin friday-han-muc, 23/12/2026).
   Chi hien tren FRIDAY nhan vien: hoi /ext/friday-han-muc/api/tinh-hinh luc mo trang va moi 60 giay; FRIDAY chu
   (vai "chu") hoac plugin dang tat (404) thi khong ve gi. Bam vao vien mo trang Han muc (co nut Kiem tra lai). */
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

  function veVien(d) {
    if (!d || d.vai !== "nhan_vien") return "";
    if (d.bi_chan) {
      var loi = thoat(d.loi_chan || "Đã hết hạn mức token tuần này.");
      return '<button type="button" class="fhm-vien het" title="' + loi + '" aria-label="' + loi + '">' +
        "Đã hết hạn mức tuần này</button>";
    }
    var tong = (d.tran || 0) + (d.so_du_mua || 0);
    var pt = tong > 0 ? Math.min(100, Math.round((d.dung || 0) * 100 / tong)) : 100;
    var mua = Math.max(0, (d.so_du_mua || 0) - Math.max(0, (d.dung || 0) - (d.tran || 0)));
    var so = trieu(d.dung) + "/" + trieu(d.tran);
    var tieu = "Tuần này " + so + " triệu token (" + pt + "%)" + (mua ? ", mua thêm còn " + trieu(mua) + " triệu" : "");
    return '<button type="button" class="fhm-vien' + (pt >= 80 ? " canh" : "") + '" title="' + tieu +
      '" aria-label="' + tieu + '"><span>' + so + " tr</span><i data-pt=\"" + pt + '"></i></button>';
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
  function hoi() {
    if (dung) return;
    fetch("/ext/friday-han-muc/api/tinh-hinh", { credentials: "same-origin" })
      .then(function (r) {
        if (r.status === 404) { dung = true; return null; }
        return r.ok ? r.json() : null;
      })
      .then(function (d) {
        if (d && d.vai === "chu") dung = true;
        gan(veVien(d));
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
