#!/usr/bin/env bash
# setup.sh — генератор .env-файла для amneziawg-tgbot
#
# Использование:
#   bash setup.sh                 # интерактивный режим
#   bash setup.sh --ci            # неинтерактивный режим (CI/CD, curl | bash)
#   bash setup.sh --output /path  # указать путь к выходному файлу

set -euo pipefail

# ─── Цвета ────────────────────────────────────────────────────────────────────
if [[ -t 1 ]]; then
    RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
    BLUE='\033[0;34m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'
else
    RED=''; GREEN=''; YELLOW=''; BLUE=''; CYAN=''; BOLD=''; NC=''
fi

# ─── Аргументы ────────────────────────────────────────────────────────────────
CI_MODE=false
ENV_FILE=".env"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --ci)           CI_MODE=true ;;
        --output|-o)    ENV_FILE="$2"; shift ;;
        --help|-h)
            echo "Usage: bash setup.sh [--ci] [--output <path>]"
            exit 0
            ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
    shift
done

# ─── Вспомогательные функции ──────────────────────────────────────────────────
info()    { echo -e "  ${GREEN}✓${NC} $*"; }
warn()    { echo -e "  ${YELLOW}⚠${NC}  $*"; }
error()   { echo -e "  ${RED}✗${NC}  $*" >&2; }
section() { echo -e "\n${BOLD}${BLUE}▶ $*${NC}"; }
ask()     {
    # ask <varname> <prompt> [default]
    local varname="$1" prompt="$2" default="${3:-}"
    local display_default=""
    [[ -n "$default" ]] && display_default=" [${default}]"
    read -r -p "  ${prompt}${display_default}: " value
    value="${value:-$default}"
    printf -v "$varname" '%s' "$value"
}

generate_hex() {
    # 32 байта → 64 символа hex
    openssl rand -hex 32 2>/dev/null \
        || cat /dev/urandom | tr -dc 'a-f0-9' | head -c 64
}

generate_password() {
    # буквенно-цифровой пароль 32 символа
    openssl rand -base64 32 2>/dev/null | tr -d '/+=\n' | head -c 32 \
        || cat /dev/urandom | tr -dc 'A-Za-z0-9' | head -c 32
}

detect_public_ip() {
    local ip
    for svc in \
        "https://api.ipify.org" \
        "https://ifconfig.me/ip" \
        "https://icanhazip.com" \
        "https://checkip.amazonaws.com"
    do
        ip=$(curl -s --max-time 5 "$svc" 2>/dev/null | tr -d '[:space:]') || continue
        if [[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
            echo "$ip"
            return 0
        fi
    done
    return 1
}

install_pkg() {
    local pkg="$1"
    if command -v apt-get &>/dev/null; then
        sudo apt-get install -y -q "$pkg" 2>/dev/null
    elif command -v yum &>/dev/null; then
        sudo yum install -y -q "$pkg" 2>/dev/null
    elif command -v apk &>/dev/null; then
        sudo apk add --quiet "$pkg" 2>/dev/null
    elif command -v brew &>/dev/null; then
        brew install "$pkg" 2>/dev/null
    else
        error "Не удалось установить $pkg — установите вручную"
        return 1
    fi
}

# ─── Баннер ───────────────────────────────────────────────────────────────────
echo -e "${BOLD}${BLUE}"
echo "  ╔══════════════════════════════════════════════╗"
echo "  ║      AmneziaWG TGBot — Setup Wizard          ║"
echo "  ╚══════════════════════════════════════════════╝"
echo -e "${NC}"
[[ "$CI_MODE" == true ]] && echo -e "  ${CYAN}Режим: неинтерактивный (--ci)${NC}\n"

# ─── Проверка существующего .env ──────────────────────────────────────────────
if [[ -f "$ENV_FILE" ]]; then
    if [[ "$CI_MODE" == true ]]; then
        warn ".env уже существует — перезаписываю (--ci)"
    else
        echo -e "\n  ${YELLOW}Файл ${ENV_FILE} уже существует.${NC}"
        ask confirm "Перезаписать? [y/N]" "N"
        if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
            echo "  Отменено."; exit 0
        fi
    fi
fi

# ─── Зависимости ──────────────────────────────────────────────────────────────
section "Проверка зависимостей"

# curl — нужен для определения IP
if ! command -v curl &>/dev/null; then
    warn "curl не найден — устанавливаю..."
    install_pkg curl && info "curl установлен" || true
else
    info "curl"
fi

# openssl — генерация секретов
if ! command -v openssl &>/dev/null; then
    warn "openssl не найден — устанавливаю..."
    install_pkg openssl && info "openssl установлен" \
        || warn "openssl не установлен — используется /dev/urandom fallback"
else
    info "openssl"
fi

# ─── BOT_TOKEN ────────────────────────────────────────────────────────────────
section "Telegram Bot Token"
echo -e "  Получи токен у @BotFather: ${CYAN}https://t.me/BotFather${NC}"

if [[ "$CI_MODE" == true ]]; then
    BOT_TOKEN="${BOT_TOKEN:-REPLACE_WITH_YOUR_BOT_TOKEN}"
    warn "BOT_TOKEN не задан — установлен placeholder (замените вручную)"
else
    while true; do
        ask BOT_TOKEN "BOT_TOKEN"
        [[ -n "$BOT_TOKEN" ]] && break
        error "BOT_TOKEN не может быть пустым"
    done
    info "BOT_TOKEN получен"
fi

# ─── WG_HOST ──────────────────────────────────────────────────────────────────
section "Публичный IP сервера (WG_HOST)"

echo -e "  Определяю публичный IP..."
if DETECTED_IP=$(detect_public_ip 2>/dev/null); then
    info "Определён IP: ${BOLD}${DETECTED_IP}${NC}"
    if [[ "$CI_MODE" == true ]]; then
        WG_HOST="$DETECTED_IP"
    else
        ask confirm "Использовать этот IP? [Y/n]" "Y"
        if [[ "$confirm" =~ ^[Nn]$ ]]; then
            ask WG_HOST "Введите WG_HOST вручную"
        else
            WG_HOST="$DETECTED_IP"
        fi
    fi
else
    warn "Не удалось определить IP автоматически"
    if [[ "$CI_MODE" == true ]]; then
        WG_HOST="REPLACE_WITH_SERVER_IP"
        warn "WG_HOST не задан — установлен placeholder"
    else
        ask WG_HOST "Введите публичный IP сервера"
    fi
fi

# ─── Порты ────────────────────────────────────────────────────────────────────
section "Порты и параметры"

if [[ "$CI_MODE" == true ]]; then
    APP_PORT="8000"
    AWG_UDP_PORT="51820"
    info "APP_PORT=8000, AWG_UDP_PORT=51820 (defaults)"
else
    ask APP_PORT      "APP_PORT (порт FastAPI)"            "8000"
    ask AWG_UDP_PORT  "AWG_UDP_PORT (UDP порт WireGuard)"  "51820"
    info "Порты: APP=${APP_PORT}, AWG=${AWG_UDP_PORT}"
fi

# ─── Генерация секретов ───────────────────────────────────────────────────────
section "Генерация секретов"

WG_MANAGER_SECRET=$(generate_hex)
POSTGRES_PASSWORD=$(generate_password)
REDIS_PASSWORD=$(generate_password)

info "WG_MANAGER_SECRET  (${#WG_MANAGER_SECRET} символов)"
info "POSTGRES_PASSWORD  (${#POSTGRES_PASSWORD} символов)"
info "REDIS_PASSWORD     (${#REDIS_PASSWORD} символов)"

# ─── Составные переменные ─────────────────────────────────────────────────────
POSTGRES_DB="amneziawg"
POSTGRES_USER="awg"
DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}"
REDIS_URL="redis://:${REDIS_PASSWORD}@redis:6379/0"
API_URL="http://${WG_HOST}:${APP_PORT}"

# ─── Запись .env ──────────────────────────────────────────────────────────────
section "Создание ${ENV_FILE}"

cat > "$ENV_FILE" <<EOF
# Создан setup.sh — $(date -u '+%Y-%m-%d %H:%M:%S UTC')
# ─────────────────────────────────────────────────────────────────────────────

# ── Telegram Bot ──────────────────────────────────────────────────────────────
BOT_TOKEN=${BOT_TOKEN}

# ── WireGuard ─────────────────────────────────────────────────────────────────
WG_HOST=${WG_HOST}
AWG_CONTAINER_NAME=amnezia-awg
AWG_INTERFACE=wg0
AWG_UDP_PORT=${AWG_UDP_PORT}
AWG_CONFIG_PATH=./data/awg

# ── wg-manager ────────────────────────────────────────────────────────────────
WG_MANAGER_URL=http://wg-manager:8001
WG_MANAGER_SECRET=${WG_MANAGER_SECRET}

# ── API ────────────────────────────────────────────────────────────────────────
APP_PORT=${APP_PORT}
API_URL=${API_URL}

# ── PostgreSQL ────────────────────────────────────────────────────────────────
POSTGRES_DB=${POSTGRES_DB}
POSTGRES_USER=${POSTGRES_USER}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
DATABASE_URL=${DATABASE_URL}

# ── Redis ─────────────────────────────────────────────────────────────────────
REDIS_PASSWORD=${REDIS_PASSWORD}
REDIS_URL=${REDIS_URL}
EOF

chmod 600 "$ENV_FILE"

echo ""
echo -e "${BOLD}${GREEN}  ✅  ${ENV_FILE} успешно создан!${NC}"
echo ""
echo -e "  ${BOLD}Следующий шаг:${NC}"
echo -e "    ${CYAN}make up${NC}        — запустить стек"
echo -e "    ${CYAN}make migrate${NC}   — применить миграции БД"
echo ""
echo -e "  ${YELLOW}⚠  Не добавляй .env в git (уже в .gitignore)${NC}"
echo ""
