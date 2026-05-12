FROM python:3.12-slim AS base

WORKDIR /app

# Системные зависимости: wg CLI нужен для генерации ключей
RUN apt-get update && apt-get install -y --no-install-recommends \
    wireguard-tools \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt


# ── Development target ────────────────────────────────────────────────────────
FROM base AS development

RUN pip install --no-cache-dir watchfiles

COPY . .
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]


# ── Production target ─────────────────────────────────────────────────────────
FROM base AS production

COPY src/ ./src/
COPY alembic/ ./alembic/
COPY alembic.ini .

# Создаём непривилегированного пользователя
RUN useradd -m -u 1000 appuser && chown -R appuser /app
USER appuser

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "2", "--proxy-headers", "--forwarded-allow-ips=*"]
