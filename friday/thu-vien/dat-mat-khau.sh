#!/usr/bin/env bash
# Đặt hoặc đổi mật khẩu thành viên của trang Buổi học. Máy chủ chỉ giữ bản băm, không giữ mật khẩu.
set -euo pipefail

CADDY=${CADDY:-/etc/caddy/Caddyfile}
KHOA=${KHOA:-/etc/caddy/thu-vien-thanh-vien.caddy}

# Chữ gõ hiện ra để nhìn được, vì đây là mật khẩu chung sẽ gửi cho cả lớp.
while :; do
  read -rp "Mật khẩu thành viên mới (từ 6 ký tự): " mk </dev/tty
  [ "${#mk}" -ge 6 ] && break
  echo "Mới có ${#mk} ký tự, cần từ 6 ký tự. Gõ lại nhé."
done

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
