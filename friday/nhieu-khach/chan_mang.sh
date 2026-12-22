#!/bin/bash
# Tường lửa cho mạng của khách. Chạy bằng root trên máy chủ, chạy lại bao nhiêu lần cũng được, và chạy lại sau mỗi lần
# khởi động máy (README có mẫu systemd). FRIDAY chạy được lệnh, nên container của khách không được chạm tới:
#   - chính máy chủ (SSH, cổng nội bộ...)      - mạng nội bộ của nhà cung cấp, gồm địa chỉ metadata 169.254.169.254
#   - cổng gửi thư 25 (tránh bị lợi dụng gửi thư rác)
set -euo pipefail
DAI="${FRIDAY_DAI_MANG:-10.231.0.0/16}"
moi() { iptables -w -N "$1" 2>/dev/null || iptables -w -F "$1"; }
gan() { iptables -w -C "$1" -s "$DAI" -j "$2" 2>/dev/null || iptables -w -I "$1" 1 -s "$DAI" -j "$2"; }

moi FRIDAY-RA
iptables -w -A FRIDAY-RA -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
iptables -w -A FRIDAY-RA -d "$DAI" -j RETURN            # cùng mạng riêng với cổng; khác mạng thì Docker đã chặn
for x in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16 100.64.0.0/10; do iptables -w -A FRIDAY-RA -d "$x" -j DROP; done
iptables -w -A FRIDAY-RA -p tcp --dport 25 -j DROP
gan DOCKER-USER FRIDAY-RA

moi FRIDAY-MAY
iptables -w -A FRIDAY-MAY -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
iptables -w -A FRIDAY-MAY -j DROP
gan INPUT FRIDAY-MAY
echo "Đã chặn mạng của khách ($DAI) vào máy chủ và mạng nội bộ."
