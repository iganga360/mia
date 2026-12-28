# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MIA_DATA_DIR=/data \
    MIA_HOST=0.0.0.0 \
    MIA_PORT=8765

RUN useradd --create-home --shell /bin/bash mia \
    && mkdir -p /data \
    && chown mia:mia /data

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir .

USER mia
VOLUME ["/data"]
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=3)" || exit 1

CMD ["mia", "serve", "--host", "0.0.0.0", "--port", "8765"]
