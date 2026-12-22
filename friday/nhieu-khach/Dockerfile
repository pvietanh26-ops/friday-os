# Ảnh của cổng và thợ (hai container chạy từ cùng một ảnh).
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN pip install --no-cache-dir fastapi==0.141.1 starlette==1.6.0 "uvicorn[standard]==0.51.0" httpx==0.27.2 websockets==13.1 python-multipart==0.0.31
WORKDIR /cong
COPY kho.py ai.py cong.py tho.py ./
RUN useradd -u 10002 -m friday && mkdir /so && chown friday:friday /so && chmod 700 /so
USER friday
VOLUME /so
CMD ["python", "cong.py"]
