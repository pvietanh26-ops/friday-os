#!/usr/bin/env bash
# Đặt hoặc đổi mật khẩu thành viên của trang Buổi học. Máy chủ chỉ giữ bản băm, không giữ mật khẩu.
set -euo pipefail

CADDY=${CADDY:-/etc/caddy/Caddyfile}
KHOA=${KHOA:-/etc/caddy/thu-vien-thanh-vien.caddy}

read -rsp "Mật khẩu thành viên mới (từ 8 ký tự, chữ gõ không hiện ra): " mk </dev/tty; echo
read -rsp "Gõ lại lần nữa: " lai </dev/tty; echo
[ "$mk" = "$lai" ] || { echo "Hai lần gõ không giống nhau. Chưa đổi gì."; exit 1; }
[ "${#mk}" -ge 8 ] || { echo "Mật khẩu cần từ 8 ký tự. Chưa đổi gì."; exit 1; }

bam=$(printf '%s\n' "$mk" | caddy hash-password)
cu=$(cat "$KHOA")
printf 'basic_auth {\n\tthanh-vien %s\n}\n' "$bam" >"$KHOA"
if caddy validate --config "$CADDY" --adapter caddyfile >/dev/null 2>&1 && systemctl reload caddy; then
  echo "Đã đổi mật khẩu. Thành viên cũ phải nhập mật khẩu mới."
else
  printf '%s\n' "$cu" >"$KHOA"
  echo "Không đổi được, vẫn giữ mật khẩu cũ."
  exit 1
fi
