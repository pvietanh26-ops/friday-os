#!/usr/bin/env bash
# Đưa thư viện lên library.fridayos.vn trên máy chủ chạy Caddy. Chạy lại để cập nhật. Cách dùng: README.md.
set -euo pipefail

NHANH=${1:-friday}
TEN=library.fridayos.vn
GOC=/usr/share/friday-library
CADDY=/etc/caddy/Caddyfile

tam=$(mktemp -d)
curl -fsSL "https://codeload.github.com/pvietanh26-ops/friday-os/tar.gz/refs/heads/$NHANH" | tar xz -C "$tam" --strip-components=1
python3 "$tam/friday/thu-vien/build.py"

ban=ban-$(date +%Y%m%d-%H%M%S)
mkdir -p "$GOC"
cp -r "$tam/friday/thu-vien/dist" "$GOC/$ban"
chmod -R a+rX "$GOC"
test -s "$GOC/$ban/index.html"
ln -sfn "$ban" "$GOC/web"
echo "Đã dựng $GOC/$ban"

if grep -q "^$TEN " "$CADDY"; then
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
cat >>"$CADDY" <<EOF

# Thư viện Friday (friday/thu-vien trong kho friday-os)
$TEN {
	root * $GOC/web
	encode gzip
	header X-Content-Type-Options nosniff
	@trang not path /phong/*
	header @trang Cache-Control no-cache
	header /phong/* Cache-Control "public, max-age=2592000"
	file_server
}
EOF
if caddy validate --config "$CADDY" --adapter caddyfile >/dev/null 2>&1 && systemctl reload caddy; then
  echo "Đã bật https://$TEN (bản lưu cấu hình cũ: $luu)"
else
  cp -p "$luu" "$CADDY"
  echo "Cấu hình lỗi, đã trả lại như cũ."
  exit 1
fi
