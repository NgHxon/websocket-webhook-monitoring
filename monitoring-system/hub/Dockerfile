FROM python:3.12-slim

# Ghi log ra stdout ngay lập tức (xem bằng `docker compose logs`)
ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Cài thư viện trước để tận dụng cache khi chỉ thay đổi code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# File .env bị loại trừ bởi .dockerignore; bí mật được nạp lúc chạy qua env_file
COPY . .

EXPOSE 8765
CMD ["python", "hub.py"]
