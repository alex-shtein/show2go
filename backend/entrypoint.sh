#!/bin/sh
set -e

echo "Применение миграций..."
alembic upgrade head

echo "Запуск show2go..."
exec uvicorn show2go.main:app --host 0.0.0.0 --port 8000 --timeout-graceful-shutdown 30
