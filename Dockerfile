FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates gnupg libmagic1 nodejs npm ocrmypdf poppler-utils \
    tesseract-ocr tesseract-ocr-por && \
    npm install -g @openai/codex && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install ".[dev]"
COPY . .

RUN mkdir -p /var/lib/codex /app/runtime /app/output && \
    chmod 700 /var/lib/codex

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
