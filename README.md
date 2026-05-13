# amneziawg-tgbot

Backend-сервис и Telegram-бот для управления WireGuard (Amnezia AWG) контейнером: создание peer'ов, выделение IP-адресов, генерация `vpn://` ссылок.

## Как это работает

```mermaid
sequenceDiagram
    actor User as Пользователь
    participant Bot as Telegram Bot
    participant API as FastAPI (app)
    participant Redis as Redis Queue
    participant Worker as Celery Worker
    participant WGM as wg-manager
    participant AWG as amnezia-awg
    participant DB as PostgreSQL

    User->>Bot: /create
    Bot->>API: POST /api/v1/peers
    API->>Redis: enqueue create_peer task
    API-->>Bot: 202 + task_id

    loop каждые 2 сек
        Bot->>API: GET /api/v1/tasks/{task_id}
        API-->>Bot: status: pending
    end

    Worker->>Redis: забрать задачу
    Worker->>WGM: POST /internal/peers
    WGM->>AWG: docker exec wg set wg0 peer ...
    AWG-->>WGM: ok
    WGM-->>Worker: ok
    Worker->>DB: сохранить peer
    Worker-->>Redis: result: done

    Bot->>API: GET /api/v1/tasks/{task_id}
    API-->>Bot: status: done + vpn_link
    Bot-->>User: vpn:// ссылка
```

## Инфраструктура

```mermaid
graph TD
    Internet -->|443/Telegram API| app
    Internet -->|51820/UDP/VPN| awg

    subgraph backend-net
        app["app\nFastAPI + aiogram"]
        worker["worker\nCelery"]
        beat["beat\nCelery scheduler"]
        wgm["wg-manager\n⚠ docker.sock"]
        redis["Redis"]
        pg["PostgreSQL"]
    end

    subgraph wg-net [wg-net internal]
        wgm
        awg["amnezia-awg"]
    end

    app --> redis
    app --> pg
    app --> wgm
    worker --> redis
    worker --> pg
    worker --> wgm
    beat --> redis
    wgm -->|Docker SDK| awg
```

> `app` не имеет доступа к `docker.sock`. Только `wg-manager` взаимодействует с контейнером.

## Быстрый старт

Для установки на VPS достаточно одной команды — репозиторий клонировать не нужно.

### Интерактивный режим (рекомендуется)

Скрипт запросит `BOT_TOKEN`, автоматически определит публичный IP сервера и сгенерирует все секреты:

```bash
curl -fsSL https://raw.githubusercontent.com/jmp-ff25/amneziawg-tgbot/main/setup.sh | bash
```

Затем:

```bash
git clone https://github.com/jmp-ff25/amneziawg-tgbot.git && cd amneziawg-tgbot
make up       # поднять все сервисы
make migrate  # применить миграции БД
```

### Неинтерактивный режим (CI/CD, скрипты)

Передай `BOT_TOKEN` через переменную окружения — всё остальное генерируется автоматически:

```bash
BOT_TOKEN=<твой_токен> curl -fsSL https://raw.githubusercontent.com/jmp-ff25/amneziawg-tgbot/main/setup.sh | bash -s -- --ci
```

Полезно для автоматизированного деплоя: IP определяется сам, пароли и секреты генерируются случайно, файл создаётся без единого prompt.

---

## Конфигурация

`setup.sh` создаёт `.env` автоматически. Если нужно собрать вручную — используй `.env.example` как шаблон:

```bash
cp .env.example .env
```

| Переменная | Обязательна | Как задаётся | Описание |
|---|---|---|---|
| `BOT_TOKEN` | да | вручную / `--ci` env | Токен Telegram-бота от @BotFather |
| `WG_HOST` | да | авто-определяется | Публичный IP сервера WireGuard |
| `WG_MANAGER_SECRET` | да | генерируется | Shared secret между `app` и `wg-manager` |
| `POSTGRES_PASSWORD` | да | генерируется | Пароль PostgreSQL |
| `REDIS_PASSWORD` | да | генерируется | Пароль Redis |
| `WG_MANAGER_URL` | в compose | по умолчанию | `http://wg-manager:8001` |
| `DATABASE_URL` | нет | собирается из выше | PostgreSQL. Без него — in-memory хранилище |
| `REDIS_URL` | нет | собирается из выше | Celery broker |
| `API_URL` | нет | собирается из выше | Адрес API для бота |

### Что делает `setup.sh`

| Шаг | Действие |
|---|---|
| Зависимости | Проверяет `curl`, `openssl`; устанавливает при отсутствии (apt/yum/apk/brew) |
| `BOT_TOKEN` | Запрашивает интерактивно или читает из env в `--ci` |
| `WG_HOST` | Определяет публичный IP через несколько fallback-сервисов |
| Секреты | `openssl rand` → уникальные значения при каждом запуске |
| `DATABASE_URL` / `REDIS_URL` | Собирает автоматически из сгенерированных паролей |
| Права | `chmod 600 .env` — файл доступен только владельцу |

## Запуск

### Docker Compose (рекомендуется)

```bash
make env        # запустить setup.sh интерактивно
make up         # поднять все сервисы (dev)
make migrate    # применить миграции БД
make logs       # следить за логами
```

Swagger UI: `http://localhost:8000/docs`

### Локально (без compose)

```bash
pip install -r requirements.txt

uvicorn src.api.main:app --reload         # API
python -m src.bot.main                    # Telegram-бот
celery -A src.worker.celery_app worker    # Worker (опционально)
```

### Production

```bash
make prod-up    # docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### База данных

```bash
make migrate           # применить все миграции
make migrate-down      # откатить последнюю
make migrate-create MSG=add_users_table   # создать новую
```

## Структура проекта

```
src/
├── core/                          # Бизнес-логика — без инфраструктурных зависимостей
│   ├── value_objects.py           # ObfuscationParams, WgState, WireGuardKeyPair
│   ├── peer.py                    # Доменная сущность Peer
│   ├── ip_allocator.py            # Выбор свободного IP из подсети
│   ├── ports/                     # ABC-абстракции (по одной на файл)
│   │   ├── wg_gateway.py          # AbstractWgGateway
│   │   ├── key_generator.py       # AbstractKeyGenerator
│   │   └── peer_repository.py     # AbstractPeerRepository
│   └── use_cases/
│       └── create_peer.py         # Оркестрация: wg show → IP → keygen → wg set → persist
│
├── wg/
│   ├── gateway.py                 # DockerWgGateway (локальный dev)
│   ├── http_gateway.py            # WgManagerHttpGateway (production через wg-manager)
│   ├── keygen.py                  # SubprocessKeyGenerator
│   └── parser.py                  # Парсинг wg show и wg0.conf (чистые функции)
│
├── wg_manager/                    # Отдельный микросервис (единственный с docker.sock)
│   ├── main.py                    # FastAPI, Swagger отключён
│   ├── docker_gateway.py          # Docker SDK — только whitelist-команды
│   ├── schemas.py                 # Строгая валидация входных данных
│   └── routers/internal.py        # /internal/* endpoints
│
├── worker/                        # Celery
│   ├── celery_app.py              # Celery instance + beat schedule
│   └── tasks/peers.py             # create_peer, revoke_peer, reconcile, cleanup
│
├── vpn/
│   └── link_builder.py            # Генерация vpn:// ссылки (чистая функция)
│
├── infrastructure/
│   ├── db/
│   │   ├── base.py                # SQLAlchemy DeclarativeBase
│   │   ├── session.py             # engine + фабрика сессий
│   │   └── models/peer.py         # ORM-модель таблицы peers
│   └── repositories/
│       ├── in_memory_peer_repository.py
│       └── postgres_peer_repository.py
│
├── bot/
│   ├── client.py                  # HTTP-клиент к FastAPI (enqueue + polling)
│   ├── main.py                    # Запуск aiogram
│   └── handlers/
│       ├── start.py               # /start
│       └── create_peer.py         # /create → polling loop
│
├── api/
│   ├── main.py
│   ├── dependencies.py            # DI-виринг
│   ├── schemas/
│   │   ├── peers.py               # CreatePeerRequest, PeerResponse
│   │   └── tasks.py               # TaskAcceptedResponse, TaskStatusResponse
│   └── routers/
│       ├── peers.py               # POST /peers → 202, GET /peers/{id}/config
│       └── tasks.py               # GET /tasks/{task_id}
│
└── config.py                      # Settings (pydantic-settings, читает .env)
```

## Тесты

```
tests/
├── unit/           # без внешних зависимостей
└── integration/    # требует запущенного amnezia-awg
```

```bash
make test                                       # unit
WG_HOST=45.155.55.97 make test-integration      # integration
```

## Архитектурные принципы

Зависимости направлены к `core` — domain не знает об инфраструктуре:

```
bot / api
    ↓
worker (Celery task)
    ↓
core/use_cases  ←  зависит только от core/ports (абстракций)
    ↑
infrastructure  ←  реализует абстракции
                   (WgManagerHttpGateway, PostgresPeerRepository, ...)
```

Чтобы сменить реализацию — написать новый класс-наследник и обновить `api/dependencies.py`.
