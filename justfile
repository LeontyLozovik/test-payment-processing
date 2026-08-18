set shell := ["powershell.exe", "-NoLogo", "-Command"]

default:
    @just --list

install:
    uv sync

install-all:
    uv sync --all-groups

run:
    uv run python -m uvicorn src.main:app --reload

migrate:
    alembic upgrade head

migrate-create message:
    alembic revision --autogenerate -m "{{ message }}"

lint:
    ruff check src/

format:
    ruff format src/

lint-fix:
    ruff check --fix src/

check: lint
    ruff format --check src/
    pyright src/

pre-commit-install:
    uv run pre-commit install

pre-commit-run:
    uv run pre-commit run --all-files

pre-commit-update:
    uv run pre-commit autoupdate

build:
    docker build -t test-payment-processing:latest .

docker-up:
    docker-compose up -d

docker-down:
    docker-compose down

docker-logs:
    docker-compose logs -f

lock:
    uv lock

update:
    uv lock --upgrade

run-dispatcher:
    python -m src.jobs.outbox_dispatcher

run-consumer:
    python -m src.jobs.payment_consumer

setup: install-all pre-commit-install
    @echo "Development environment is ready!"