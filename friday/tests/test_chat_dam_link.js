/* FRIDAY OS - khung chat: link bam duoc va trong ro nhu Claude / ChatGPT (anh Viet Anh 19/12/2026).

       node friday/tests/test_chat_dam_link.js

   Nam trong friday/ (khong phai tests/) vi friday/update.sh thay ca cay tests/ bang ban cua tac gia.
   Kiem: ten mien tran thanh link (chi trong chat, khong trong trinh sua file), khong bat nham ten
   file / email / duong dan, link co gach chan trong style.css. KHONG dung ky tu em dash. */
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const { mdToHtml } = require(path.join(ROOT, "dashboard", "chat-render.js"));

const fails = [];
function check(name, cond) {
  console.log((cond ? "ok   " : "FAIL ") + name);
  if (!cond) fails.push(name);
}
const soLink = (h) => (h.match(/<a /g) || []).length;

// 1. Ten mien tran -> link https mo tab moi
for (const [cau, href] of [
  ["Trang bando.vietanhmentor.com nhe", "https://bando.vietanhmentor.com"],
  ["Xem www.facebook.com/abc?x=1.", "https://www.facebook.com/abc?x=1"],
  ["Vao friday.vietanhmentor.com/ext/friday-cham-khach-zalo/ de xem", "https://friday.vietanhmentor.com/ext/friday-cham-khach-zalo/"],
  ["Shop abc.com.vn day", "https://abc.com.vn"],
  ["(vietanhmentor.com)", "https://vietanhmentor.com"],
]) {
  const h = mdToHtml(cau);
  check("ten mien tran thanh link: " + cau, h.includes('href="' + href + '"') && h.includes('target="_blank"') && soLink(h) === 1);
}
check("dau cham cuoi cau nam NGOAI link", mdToHtml("Xem vietanhmentor.com.").includes("</a>."));

// 2. Khong bat nham
for (const cau of ["Sua kho.py va README.md, logo.png", "Mo FRIDAY OS.app tren may", "Email info@vietanhmentor.com",
  "Duong dan friday/plugins/abc.com.png", "Ban 0.561.1 va Node.js", "Chay `curl vietanhmentor.com`"]) {
  check("khong thanh link: " + cau, soLink(mdToHtml(cau)) === 0);
}

// 3. Link markdown va URL day du van nhu cu, khong bi boc hai lan
let h = mdToHtml("[Trang](https://vietanhmentor.com) va https://x.com/a");
check("link markdown + URL day du: dung 2 link", soLink(h) === 2 && h.includes(">Trang</a>"));

// 4. Trinh sua file: KHONG tu sinh link (turndown se luu nguoc vao file thanh [x](https://x))
check("trinh sua ghi chu (trinhSua) khong tu link", soLink(mdToHtml("Trang bando.vietanhmentor.com", null, { trinhSua: true, thuMuc: "" })) === 0);
check("trinh sua tep (thuMuc) khong tu link", soLink(mdToHtml("Trang bando.vietanhmentor.com", "b", { thuMuc: "" })) === 0);
check("sau trinh sua, chat van tu link", soLink(mdToHtml("Trang bando.vietanhmentor.com")) === 1);

// 5. Link trong tin nhan luon gach chan (friday/theme.css chep vao dashboard/style.css)
const css = fs.readFileSync(path.join(ROOT, "dashboard", "style.css"), "utf8");
const khoi = css.split("Link trong tin nhan: luon gach chan")[1] || "";
check("style.css co luat gach chan link trong tin nhan", /\.msg-javis \.bubble a:not\(\.jv-img-link\)/.test(khoi) && /text-decoration: underline/.test(khoi));

console.log(fails.length ? "\nFAIL: " + fails.join(", ") : "\nTat ca OK");
process.exit(fails.length ? 1 : 0);
