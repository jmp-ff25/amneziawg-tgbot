FROM python:3.12-slim AS base

WORKDIR /app

# curl для healthcheck. Нет wg CLI — wg-manager работает через Docker SDK.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt docker


# ── Development target ────────────────────────────────────────────────────────
FROM base AS development

RUN pip install --no-cache-dir watchfiles

COPY . .
CMD ["uvicorn", "src.wg_manager.main:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]


# ── Production target ─────────────────────────────────────────────────────────
FROM base AS production

COPY src/ ./src/

# wg-manager запускается от root — нужен доступ к docker.sock (gid=docker)
# В продакшне настрой GID через --group-add в compose или явно задай
CMD ["uvicorn", "src.wg_manager.main:app", "--host", "0.0.0.0", "--port", "8001"]
