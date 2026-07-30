#!/usr/bin/env bash
set -euo pipefail

# Деплой модульного монолита: образы backend + frontend.
# Миграции прогоняет entrypoint backend при старте контейнера.
# Запуск: ./infra/deploy.sh (из корня) или ./deploy.sh (из infra/).
REGISTRY="registry.gitlab.com/alex-shtein/show2go"
SERVER="root@YOUR_SERVER_IP"
REMOTE_DIR="/opt/show2go"
COMPOSE="infra/docker-compose.yml"

cd "$(dirname "$0")/.."   # корень репозитория

echo "==> Сборка образов (linux/amd64)..."
DOCKER_DEFAULT_PLATFORM=linux/amd64 docker compose -f "$COMPOSE" build

echo "==> Пуш в GitLab Registry..."
docker push "$REGISTRY/backend:latest" &
docker push "$REGISTRY/frontend:latest" &
wait

echo "==> Подготовка директории на сервере..."
ssh "$SERVER" "mkdir -p $REMOTE_DIR/infra/certs"

echo "==> Копирование compose и сертификатов..."
scp infra/docker-compose.yml "$SERVER:$REMOTE_DIR/infra/docker-compose.yml"
scp infra/certs/certificate.crt infra/certs/private.key "$SERVER:$REMOTE_DIR/infra/certs/"

# echo "==> Копирование .env..."
# scp .env "$SERVER:$REMOTE_DIR/.env"

echo "==> Деплой на сервере (миграции — в entrypoint backend)..."
ssh "$SERVER" "cd $REMOTE_DIR && docker compose -f infra/docker-compose.yml pull && docker compose -f infra/docker-compose.yml up -d --remove-orphans"

echo ""
echo "Готово! https://show2go.ru"
