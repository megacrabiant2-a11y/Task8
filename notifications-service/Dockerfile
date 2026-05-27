FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Сервису не нужен EXPOSE, так как он сам инициирует подключение наружу к RabbitMQ
CMD ["python", "app.py"]
