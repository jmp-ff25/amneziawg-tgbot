.PHONY: help up down build logs ps migrate shell-app shell-db lint test test-integration env env-ci

# ── Help ──────────────────────────────────────────────────────────────────────
help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Dev ───────────────────────────────────────────────────────────────────────
up: ## Поднять все сервисы (dev)
	docker compose up -d

down: ## Остановить все сервисы
	docker compose down

build: ## Пересобрать образы
	docker compose build

rebuild: ## Пересобрать и перезапустить
	docker compose up -d --build

logs: ## Логи всех сервисов (follow)
	docker compose logs -f

logs-app: ## Логи app
	docker compose logs -f app

logs-wg: ## Логи wg-manager
	docker compose logs -f wg-manager

logs-worker: ## Логи worker
	docker compose logs -f worker

ps: ## Статус контейнеров
	docker compose ps

# ── Database ──────────────────────────────────────────────────────────────────
migrate: ## Применить миграции Alembic
	docker compose run --rm app alembic upgrade head

migrate-down: ## Откатить последнюю миграцию
	docker compose run --rm app alembic downgrade -1

migrate-create: ## Создать новую миграцию (MSG=<name>)
	docker compose run --rm app alembic revision --autogenerate -m "$(MSG)"

# ── Shells ────────────────────────────────────────────────────────────────────
shell-app: ## Shell внутри app контейнера
	docker compose exec app bash

shell-db: ## psql внутри postgres
	docker compose exec postgres psql -U $${POSTGRES_USER:-awg} -d $${POSTGRES_DB:-amneziawg}

# ── Tests ─────────────────────────────────────────────────────────────────────
test: ## Unit-тесты (без docker)
	pytest tests/unit/ -v

test-integration: ## Интеграционные тесты (нужен запущенный WG)
	WG_HOST=$${WG_HOST} pytest tests/integration/ -v -s

# ── Prod ──────────────────────────────────────────────────────────────────────
prod-up: ## Поднять в prod режиме
	docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

prod-down: ## Остановить prod
	docker compose -f docker-compose.yml -f docker-compose.prod.yml down

# ── Utils ─────────────────────────────────────────────────────────────────────
env: ## Сгенерировать .env через setup.sh
	bash setup.sh

env-ci: ## Сгенерировать .env без интерактива (CI/CD)
	bash setup.sh --ci
