#!/usr/bin/env bash
# Đưa trang chủ lên fridayos.vn trên máy chủ chạy Caddy. Chạy lại để cập nhật. Cách dùng: README.md.
set -euo pipefail

NHANH=${1:-friday}
GOC=${GOC:-/usr/share/friday-web}
CADDY=${CADDY:-/etc/caddy/Caddyfile}

tam=$(mktemp -d)
curl -fsSL "https://codeload.github.com/pvietanh26-ops/friday-os/tar.gz/refs/heads/$NHANH" | tar xz -C "$tam" --strip-components=1 --wildcards '*/friday/trang-chu'
nguon=$tam/friday/trang-chu
test -s "$nguon/index.html"
test -s "$nguon/app.js"

ban=ban-$(date +%Y%m%d-%H%M%S)
mkdir -p "$GOC"
mv "$nguon" "$GOC/$ban"
chmod -R a+rX "$GOC"
ln -sfn "$ban" "$GOC/web"
echo "Đã chép $GOC/$ban"

if grep -q "^fridayos.vn " "$CADDY"; then
  echo "Caddy đã có fridayos.vn, xong."
  exit 0
fi

luu=$CADDY.bak-trang-chu-$(date +%Y%m%d-%H%M%S)
cp -p "$CADDY" "$luu"
{ echo; cat "$GOC/$ban/Caddyfile"; } >>"$CADDY"
if caddy validate --config "$CADDY" --adapter caddyfile >/dev/null 2>&1 && systemctl reload caddy; then
  echo "Đã bật https://fridayos.vn (bản lưu cấu hình cũ: $luu)"
else
  cp -p "$luu" "$CADDY"
  echo "Cấu hình lỗi, đã trả lại như cũ."
  exit 1
fi
