/* FRIDAY OS: man chao khi khung chat con trong (15/11/2026).
   Ban goc chi hien 1 dong chu nghieng nho o goc tren; o day thay bang loi chao + 4 goi y.
   Bam goi y chi DIEN CHU vao o nhap (#chatInput) va dat con tro o cuoi, KHONG tu gui.
   Khung chao nam TRONG #chatArea (de theo khung chat khi phong to/thu nho), tu go ra ngay
   khi co tin nhan dau tien, tu hien lai khi khung chat trong. File nay duoc friday/rebrand.py
   chep vao dashboard/, nguon goc o friday/brand/dashboard/. */
(function () {
  "use strict";
  var VI = {
    title: "Bắt đầu từ đâu hôm nay?",
    sub: "Gõ hoặc nói điều cần làm, hoặc chọn một gợi ý bên dưới.",
    tips: [
      ["Việc hôm nay", "Tóm tắt những việc cần làm hôm nay"],
      ["Đọc bộ não", "Bộ não đang lưu những gì? Tóm tắt ngắn"],
      ["Soạn nội dung", "Soạn kịch bản video ngắn 60 giây về chủ đề: "],
      ["Đặt nhắc hẹn", "Nhắc tôi lúc 8 giờ sáng mai: "]
    ]
  };
  var EN = {
    title: "Where shall we start today?",
    sub: "Type or say what you need, or pick a suggestion below.",
    tips: [
      ["Today", "Summarise what I need to do today"],
      ["Read the brain", "What is stored in the brain? Give me a short summary"],
      ["Write content", "Write a 60-second short video script about: "],
      ["Set a reminder", "Remind me at 8am tomorrow: "]
    ]
  };

  function dict() {
    var l = (document.documentElement.lang || "vi").toLowerCase();
    return l.indexOf("en") === 0 ? EN : VI;
  }

  function fill(text) {
    var input = document.getElementById("chatInput");
    if (!input) return;
    input.value = text;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.focus();
    try { input.setSelectionRange(text.length, text.length); } catch (e) { /* bo qua */ }
  }

  function build() {
    var d = dict();
    var box = document.createElement("div");
    box.className = "fr-welcome";
    box.setAttribute("data-fr-welcome", "1");
    var h = document.createElement("p");
    h.className = "fr-welcome-title";
    h.textContent = d.title;
    var s = document.createElement("p");
    s.className = "fr-welcome-sub";
    s.textContent = d.sub;
    var list = document.createElement("div");
    list.className = "fr-welcome-tips";
    d.tips.forEach(function (t) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "fr-welcome-tip";
      var k = document.createElement("span");
      k.className = "fr-welcome-tip-k";
      k.textContent = t[0];
      var v = document.createElement("span");
      v.className = "fr-welcome-tip-v";
      v.textContent = t[1].replace(/: $/, "...");
      b.appendChild(k);
      b.appendChild(v);
      b.addEventListener("click", function () { fill(t[1]); });
      list.appendChild(b);
    });
    box.appendChild(h);
    box.appendChild(s);
    box.appendChild(list);
    return box;
  }

  function sync(area) {
    var mine = area.querySelector(":scope > [data-fr-welcome]");
    var others = 0;
    for (var i = 0; i < area.children.length; i++) {
      if (!area.children[i].hasAttribute("data-fr-welcome")) others++;
    }
    if (others === 0 && !mine) area.appendChild(build());
    else if (others > 0 && mine) mine.remove();
  }

  function start() {
    var area = document.getElementById("chatArea");
    if (!area) return;
    sync(area);
    new MutationObserver(function () { sync(area); }).observe(area, { childList: true });
    // Doi ngon ngu (vi/en) thi ve lai loi chao.
    new MutationObserver(function () {
      var mine = area.querySelector(":scope > [data-fr-welcome]");
      if (mine) { mine.remove(); sync(area); }
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
