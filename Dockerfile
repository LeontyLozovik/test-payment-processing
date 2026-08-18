FROM python:3.14-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /build

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock* ./

RUN uv sync --frozen --no-install-project

COPY src ./src
COPY alembic.ini ./

RUN uv sync --frozen

#----------------------------------------------

FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY --from=builder /build/.venv /app/.venv

COPY --from=builder /build/src ./src
COPY --from=builder /build/alembic.ini ./

EXPOSE 80

CMD ["fastapi", "run", "src/main.py", "--port", "80"]
