# Home Search API: component tasks. Runs from this folder without the repository root.
.DEFAULT_GOAL := help
.PHONY: help setup migrate seed seed-sample build-db dev secret test lint format

HOST ?= 127.0.0.1
PORT ?= 8000

help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-12s %s\n", $$1, $$2}'

setup: ## Install dependencies (uv sync)
	uv sync

migrate: ## Create or upgrade the SQLite schema
	uv run alembic upgrade head

seed: ## Load the sample and demo datasets (idempotent)
	uv run python -m home_search_api.ingest.seed

seed-sample: ## Load only sample_listings.json and remove demo rows
	uv run python -m home_search_api.ingest.seed --no-demo

build-db: ## Migrate and seed in one step (the deploy-time database build)
	uv run python -m home_search_api.ingest.build_db

dev: ## Run the dev server on 127.0.0.1:8000 (API docs enabled at /docs)
	HS_ENABLE_DOCS=true uv run fastapi dev home_search_api/main.py --host $(HOST) --port $(PORT)

secret: ## Print a new random API key for HS_API_KEYS
	@uv run python -c "import secrets; print(secrets.token_urlsafe(32))"

test: ## Run the test suite
	uv run pytest

lint: ## Lint, check formatting and type check
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

format: ## Apply formatting and safe lint fixes
	uv run ruff check --fix .
	uv run ruff format .
