#!/usr/bin/env bash
# Đưa thư viện lên library.fridayos.vn trên máy chủ chạy Caddy. Chạy lại để cập nhật. Cách dùng: README.md.
set -euo pipefail

NHANH=${1:-friday}
TEN=library.fridayos.vn
GOC=/usr/share/friday-library
CADDY=/etc/caddy/Caddyfile
KHOA=/etc/caddy/thu-vien-thanh-vien.caddy
BUOI=/etc/friday-library/buoi-hoc.md

tam=$(mktemp -d)
curl -fsSL "https://codeload.github.com/pvietanh26-ops/friday-os/tar.gz/refs/heads/$NHANH" | tar xz -C "$tam" --strip-components=1
python3 "$tam/friday/thu-vien/build.py"

ban=ban-$(date +%Y%m%d-%H%M%S)
mkdir -p "$GOC"
cp -r "$tam/friday/thu-vien/dist" "$GOC/$ban"
# Danh sách buổi học chỉ nằm trên máy chủ, không nằm trong kho mã công khai.
if [ -f "$BUOI" ]; then
  mkdir -p "$GOC/thanh-vien"
  python3 "$tam/friday/thu-vien/build.py" --buoi-hoc "$BUOI" "$GOC/thanh-vien/buoi-hoc.html"
fi
install -m 755 "$tam/friday/thu-vien/dat-mat-khau.sh" /usr/local/sbin/friday-mat-khau
chmod -R a+rX "$GOC"
test -s "$GOC/$ban/index.html"
ln -sfn "$ban" "$GOC/web"
echo "Đã dựng $GOC/$ban"

# Chưa đặt mật khẩu thì khóa bằng chuỗi ngẫu nhiên, không ai vào được cho tới khi chạy friday-mat-khau.
if [ ! -f "$KHOA" ]; then
  printf 'basic_auth {\n\tthanh-vien %s\n}\n' "$(openssl rand -hex 24 | caddy hash-password)" >"$KHOA"
  chown root:caddy "$KHOA"
  chmod 640 "$KHOA"
fi

if grep -q "import $KHOA" "$CADDY"; then
  echo "Caddy đã có $TEN, xong."
  exit 0
fi
# Hỏi thêm 8.8.8.8 vì máy chủ còn nhớ câu trả lời "chưa có" một lúc sau khi tạo bản ghi.
if ! getent ahostsv4 "$TEN" >/dev/null && [ -z "$(dig +short "$TEN" @8.8.8.8)" ]; then
  echo "$TEN chưa có bản ghi DNS. Tạo xong thì chạy lại để bật trang."
  exit 0
fi

luu=$CADDY.bak-library-$(date +%Y%m%d-%H%M%S)
cp -p "$CADDY" "$luu"
KHUNG="	handle_path /thanh-vien/* {
		import $KHOA
		root * $GOC/thanh-vien
		file_server
	}"
if grep -q "^$TEN {" "$CADDY"; then
  # Trang đã bật từ trước, chỉ thêm phần khóa vào đúng khối của trang.
  KHUNG="$KHUNG" awk -v ten="$TEN {" '{ print } $0 == ten { print ENVIRON["KHUNG"] }' "$luu" >"$CADDY"
else
  cat >>"$CADDY" <<EOF

# Thư viện Friday (friday/thu-vien trong kho friday-os)
$TEN {
$KHUNG
	root * $GOC/web
	encode gzip
	header X-Content-Type-Options nosniff
	@trang not path /phong/*
	header @trang Cache-Control no-cache
	header /phong/* Cache-Control "public, max-age=2592000"
	file_server
}
EOF
fi
if caddy validate --config "$CADDY" --adapter caddyfile >/dev/null 2>&1 && systemctl reload caddy; then
  echo "Đã bật https://$TEN (bản lưu cấu hình cũ: $luu)"
else
  cp -p "$luu" "$CADDY"
  echo "Cấu hình lỗi, đã trả lại như cũ."
  exit 1
fi
