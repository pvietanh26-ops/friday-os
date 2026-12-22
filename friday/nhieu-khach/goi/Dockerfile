# Bản FRIDAY giao cho khách = ảnh FRIDAY dựng từ mã trong repo này + bước nối vào cổng AI.
# Dựng bằng ../dung_anh.sh, đừng dựng thẳng từ thư mục (xem lý do trong file đó).
ARG GOC=friday-goc:moi
FROM ${GOC}
# Thà dựng hỏng còn hơn giao khóa của chủ hay bản sao lưu cho khách.
RUN test ! -e /app/friday/nhieu-khach/.env && test ! -e /app/friday/nhieu-khach/sao-luu
COPY khoi_dong.py /opt/friday/khoi_dong.py
CMD ["sh", "-c", "python /opt/friday/khoi_dong.py && exec python -m uvicorn main:app --app-dir server --host ${JAVIS_HOST} --port ${JAVIS_PORT}"]
