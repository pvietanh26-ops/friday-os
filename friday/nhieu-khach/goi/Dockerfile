# Bản FRIDAY giao cho khách = ảnh FRIDAY dựng từ mã trong repo này.
# Dựng bằng ../dung_anh.sh, đừng dựng thẳng từ thư mục (xem lý do trong file đó).
ARG GOC=friday-goc:moi
FROM ${GOC}
# Thà dựng hỏng còn hơn giao khóa của chủ hay bản sao lưu cho khách.
RUN test ! -e /app/friday/nhieu-khach/.env && test ! -e /app/friday/nhieu-khach/sao-luu
COPY khoi_dong.py /opt/friday/khoi_dong.py
# Tách chỗ giữ đăng nhập: FRIDAY đọc thư mục riêng (không bao giờ có đăng nhập gói thuê bao), còn tab Terminal bỏ các biến này
# nên `claude` hay `codex` khách tự gõ dùng chỗ mặc định. Khách đăng nhập gói ở Terminal thì chat FRIDAY cũng không dùng tới gói đó.
RUN for f in .bashrc .profile; do echo 'unset CLAUDE_CONFIG_DIR CODEX_HOME GROK_HOME' >> "$HOME/$f"; done
CMD ["sh", "-c", "export CLAUDE_CONFIG_DIR=/data/may/claude CODEX_HOME=/data/may/codex GROK_HOME=/data/may/grok && mkdir -p $CLAUDE_CONFIG_DIR $CODEX_HOME $GROK_HOME && python /opt/friday/khoi_dong.py && exec python -m uvicorn main:app --app-dir server --host ${JAVIS_HOST} --port ${JAVIS_PORT}"]
