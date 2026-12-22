#!/bin/bash
# Dựng ảnh FRIDAY cho khách, chỉ từ các file đã lưu trong git. Dựng thẳng từ thư mục sẽ kéo theo .env và sao-luu/ vào ảnh
# giao cho mọi khách. Chạy lại sau mỗi lần cập nhật FRIDAY: thợ thấy ảnh mới thì tự chuyển từng khách sang, dữ liệu giữ nguyên.
set -euo pipefail
cd "$(dirname "$0")/../.."
git archive --format=tar HEAD | docker build -t friday-goc:moi -
docker build -t friday-khach:moi friday/nhieu-khach/goi
