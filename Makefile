.PHONY: dev dev-down up down down-v logs ps shell-postgres supadmin \
        rebuild-backend rebuild-frontend logs-backend logs-frontend migrate \
        test test-unit test-integration test-e2e test-up test-down

REGISTRY = registry.gitlab.com/alex-shtein/show2go
COMPOSE  = docker compose -f infra/docker-compose.yml

# ── Запуск ─────────────────────────────────────────────────────────────────────

dev:
	@if [ ! -f .env ]; then cp .env.example .env; echo "Создан .env из .env.example — заполните секреты"; fi
	$(COMPOSE) up -d --scale frontend=0
	@echo ""
	@echo "Бэкенд готов. Запусти фронтенд:"
	@echo "  cd frontend && npm run dev"
	@echo "Сайт: http://localhost:5173"

dev-down:
	$(COMPOSE) down

up:
	@if [ ! -f .env ]; then cp .env.example .env; echo "Создан .env из .env.example — заполните секреты"; fi
	$(COMPOSE) up --build -d
	@echo ""
	@echo "Сайт:    http://localhost"

down:
	$(COMPOSE) down

down-v:
	$(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

# ── Пересборка / логи ──────────────────────────────────────────────────────────

rebuild-backend:
	$(COMPOSE) up --build -d backend

rebuild-frontend:
	$(COMPOSE) up --build -d frontend

logs-backend:
	$(COMPOSE) logs -f backend

logs-frontend:
	$(COMPOSE) logs -f frontend

# ── Миграции ───────────────────────────────────────────────────────────────────
# Единый Alembic; entrypoint backend и так гонит upgrade head при старте.

migrate:
	$(COMPOSE) exec backend alembic upgrade head

# ── Утилиты ────────────────────────────────────────────────────────────────────

shell-postgres:
	$(COMPOSE) exec postgres psql -U $${POSTGRES_USER:-show2go} -d show2go

superadmin:
	@test -n "$(EMAIL)" || (echo "Использование: make supadmin EMAIL=user@example.com" && exit 1)
	$(COMPOSE) exec backend python -m show2go.modules.auth.presentation.cli.create_superadmin $(EMAIL)

# ── Тесты (монолит) ──────────────────────────────────────────────────────────
# Юнит/интеграция — в backend/tests/modules (прогон backend/.venv).
# Интеграционные сами поднимают postgres-test (см. backend/tests/conftest.py).
# E2E — против полного тестового стека (infra/docker-compose.test.yml).

TEST_COMPOSE = docker compose -f infra/docker-compose.test.yml
VENV_PY      = $(CURDIR)/backend/.venv/bin/python

test: test-unit test-integration

test-unit:
	cd backend && $(VENV_PY) -m pytest tests/modules/*/unit tests/unit tests/config -v

test-integration:
	cd backend && $(VENV_PY) -m pytest tests/modules/*/integration -v

test-up:
	$(TEST_COMPOSE) up -d --build --wait

test-down:
	$(TEST_COMPOSE) down -v

test-e2e:
	$(TEST_COMPOSE) up -d --build --wait
	cd backend && $(VENV_PY) -m pytest tests/e2e -v
