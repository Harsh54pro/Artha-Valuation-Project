# The hosted, password-protected site. See deploy/README.md.
FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 ARTHA_DATA=/data MALLOC_ARENA_MAX=2
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --no-create-home artha
COPY artha artha
COPY web web
COPY data data
COPY docs/01_DATA_SOURCES.md docs/
COPY deploy/start.py .
CMD ["python", "start.py"]
