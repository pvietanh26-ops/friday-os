/* FRIDAY OS - vien han muc token canh khung chat (plugin friday-han-muc, anh Viet Anh duyet 23/12/2026).

       node friday/tests/test_han_muc_dashboard.js

   Kiem ham thuan veVien: FRIDAY chu khong ve gi, FRIDAY nhan vien hien so tuan nay, het han muc thi bao het. */
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const fs = require("fs");
const { veVien, trieu } = require(path.join(ROOT, "friday", "brand", "dashboard", "friday-han-muc.js"));

// Chu hien ra lay tu tu dien giao dien (test_i18n.mjs cam chu Viet viet thang trong dashboard/*.js).
// Ham dich giong t() cua dashboard/i18n/index.js: thieu khoa thi tra lai chinh khoa, thay {ten} bang bien.
function tuDien(ma) {
  const tu = JSON.parse(fs.readFileSync(path.join(ROOT, "dashboard", "i18n", ma + ".json"), "utf8"));
  return (k, bien) => (k in tu ? String(tu[k]) : k).replace(/\{(\w+)\}/g, (m, ten) =>
    (bien && bien[ten] != null ? String(bien[ten]) : m));
}
const vi = tuDien("vi");
const en = tuDien("en");

const fails = [];
function check(name, cond) {
  console.log((cond ? "ok   " : "FAIL ") + name);
  if (!cond) fails.push(name);
}

check("FRIDAY chu: khong ve", veVien({ vai: "chu" }, vi) === "");
check("khong co du lieu: khong ve", veVien(null, vi) === "");
const binh = veVien({ vai: "nhan_vien", dung: 182e6, tran: 300e6, so_du_mua: 0, bi_chan: false }, vi);
check("hien 182/300 trieu", binh.includes("182/300 triệu"));
check("hien so gon trong vien", binh.includes("182/300 tr<"));
check("phan tram 61", binh.includes('data-pt="61"'));
check("chua canh bao duoi 80%", !binh.includes("canh"));
const canh = veVien({ vai: "nhan_vien", dung: 250e6, tran: 300e6, so_du_mua: 0, bi_chan: false }, vi);
check("tu 80% doi mau canh bao", canh.includes("fhm-vien canh"));
const het = veVien({ vai: "nhan_vien", dung: 300e6, tran: 300e6, so_du_mua: 0, bi_chan: true,
                     loi_chan: "Đã hết hạn mức token tuần này.\n<b>x</b>" }, vi);
check("het han muc: bao het", het.includes("Đã hết hạn mức tuần này") && het.includes("fhm-vien het"));
check("chu tu may duoc thoat ky tu", !het.includes("<b>x</b>") && het.includes("&lt;b&gt;"));
const mua = veVien({ vai: "nhan_vien", dung: 310e6, tran: 300e6, so_du_mua: 50e6, bi_chan: false }, vi);
check("con mua them thi ghi trong title", mua.includes("mua thêm còn 40 triệu"));
const hetKhongLoi = veVien({ vai: "nhan_vien", bi_chan: true }, vi);
check("het ma may khong gui loi: lay cau tu tu dien", hetKhongLoi.includes('title="Đã hết hạn mức token tuần này."'));
const binhEn = veVien({ vai: "nhan_vien", dung: 182e6, tran: 300e6, so_du_mua: 0, bi_chan: false }, en);
check("tieng Anh: khong con chu Viet", !/[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]/i.test(binhEn));
check("tieng Anh: don vi M", binhEn.includes("182/300 M<"));
check("tieng Anh: het han muc", veVien({ vai: "nhan_vien", bi_chan: true }, en).includes("Weekly token limit reached"));
check("khong co ham dich: van ve duoc (khoa tho)", veVien({ vai: "nhan_vien", dung: 1, tran: 2 }).includes("fhm-vien"));
const nguon = fs.readFileSync(path.join(ROOT, "friday", "brand", "dashboard", "friday-han-muc.js"), "utf8");
check("ma chay khong viet thang chu Viet", !/[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]/i.test(
  nguon.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/.*$/gm, "")));
check("ve lai khi tu dien nap xong (javis:i18n)", nguon.includes('"javis:i18n"'));
check("trieu kieu Viet", trieu(1.5e6) === "1,5" && trieu(182.4e6) === "182");

if (fails.length) { console.log(`\n${fails.length} FAIL`); process.exit(1); }
console.log("\nTat ca dat");
