/* FRIDAY OS - vien han muc token canh khung chat (plugin friday-han-muc, anh Viet Anh duyet 23/12/2026).

       node friday/tests/test_han_muc_dashboard.js

   Kiem ham thuan veVien: FRIDAY chu khong ve gi, FRIDAY nhan vien hien so tuan nay, het han muc thi bao het. */
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const { veVien, trieu } = require(path.join(ROOT, "friday", "brand", "dashboard", "friday-han-muc.js"));

const fails = [];
function check(name, cond) {
  console.log((cond ? "ok   " : "FAIL ") + name);
  if (!cond) fails.push(name);
}

check("FRIDAY chu: khong ve", veVien({ vai: "chu" }) === "");
check("khong co du lieu: khong ve", veVien(null) === "");
const binh = veVien({ vai: "nhan_vien", dung: 182e6, tran: 300e6, so_du_mua: 0, bi_chan: false });
check("hien 182/300 trieu", binh.includes("182/300 triệu"));
check("hien so gon trong vien", binh.includes("182/300 tr<"));
check("phan tram 61", binh.includes('data-pt="61"'));
check("chua canh bao duoi 80%", !binh.includes("canh"));
const canh = veVien({ vai: "nhan_vien", dung: 250e6, tran: 300e6, so_du_mua: 0, bi_chan: false });
check("tu 80% doi mau canh bao", canh.includes("fhm-vien canh"));
const het = veVien({ vai: "nhan_vien", dung: 300e6, tran: 300e6, so_du_mua: 0, bi_chan: true,
                     loi_chan: "Đã hết hạn mức token tuần này.\n<b>x</b>" });
check("het han muc: bao het", het.includes("Đã hết hạn mức tuần này") && het.includes("fhm-vien het"));
check("chu tu may duoc thoat ky tu", !het.includes("<b>x</b>") && het.includes("&lt;b&gt;"));
check("trieu kieu Viet", trieu(1.5e6) === "1,5" && trieu(182.4e6) === "182");

if (fails.length) { console.log(`\n${fails.length} FAIL`); process.exit(1); }
console.log("\nTat ca dat");
