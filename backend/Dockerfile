# Единый образ модульного монолита show2go.
FROM python:3.13-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Зависимости (кэшируется, пока не менялся pyproject)
COPY backend/pyproject.toml ./
RUN uv venv && uv pip install \
    "litestar>=2.21.1" "uvicorn[standard]>=0.32.0" "pydantic[email]>=2.10.0" \
    "pydantic-settings>=2.6.0" "sqlalchemy[asyncio]>=2.0.0" "asyncpg>=0.30.0" \
    "alembic>=1.14.0" "redis[hiredis]>=5.2.0" "dishka>=1.4.0" "structlog>=24.4.0" \
    "httpx>=0.27.0" "aiosmtplib>=3.0.0" "PyJWT>=2.8.0" "passlib[bcrypt]>=1.7.4" "bcrypt>=3.2,<4.0"

# Корни Минцифры (Russian Trusted Root/Sub CA) — домены Альфы мигрируют на них;
# добавляются к certifi в платёжном клиенте (см. build_alfabank_http_client).
COPY backend/certs ./certs
ENV ALFABANK_CA_BUNDLE=/app/certs/russian_trusted_ca.pem

# Код + миграции
COPY backend/src ./src
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./
COPY backend/entrypoint.sh ./
RUN chmod +x entrypoint.sh

ENV PYTHONPATH=/app/src

EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
