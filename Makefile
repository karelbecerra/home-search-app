# Orchestration only: every target delegates to a component under app/, except the
# cross-component `env` and `dev` targets.
.DEFAULT_GOAL := help
.PHONY: help setup env migrate seed seed-sample secret dev dev-backend dev-frontend \
	build test test-backend test-frontend lint lint-backend lint-frontend check-secrets

BACKEND := app/backend
FRONTEND := app/frontend
BACKEND_ENV := $(BACKEND)/.env
FRONTEND_ENV := $(FRONTEND)/.env.local

help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install dependencies for all components
	$(MAKE) -C $(BACKEND) setup
	pnpm --dir $(FRONTEND) install

# One shared API key: the backend accepts it (HS_API_KEYS) and the Next.js server sends it
# (BACKEND_API_KEY). Existing files are never overwritten; a missing one reuses the key of
# the other, or both get a new key.
env: ## Write app/backend/.env and app/frontend/.env.local with one shared key (only if missing)
	@set -e; umask 077; \
	if [ -f $(BACKEND_ENV) ] && [ -f $(FRONTEND_ENV) ]; then \
		echo "$(BACKEND_ENV) and $(FRONTEND_ENV) already exist; left unchanged."; exit 0; \
	fi; \
	key=""; \
	if [ -f $(BACKEND_ENV) ]; then key=$$(sed -n 's/^HS_API_KEYS=//p' $(BACKEND_ENV) | cut -d, -f1); fi; \
	if [ -z "$$key" ] && [ -f $(FRONTEND_ENV) ]; then key=$$(sed -n 's/^BACKEND_API_KEY=//p' $(FRONTEND_ENV)); fi; \
	if [ -z "$$key" ]; then key=$$($(MAKE) -s --no-print-directory -C $(BACKEND) secret); fi; \
	if [ ! -f $(BACKEND_ENV) ]; then \
		sed "s|^HS_API_KEYS=.*|HS_API_KEYS=$$key|" $(BACKEND)/.env.example > $(BACKEND_ENV); \
		echo "Wrote $(BACKEND_ENV)"; \
	fi; \
	if [ ! -f $(FRONTEND_ENV) ]; then \
		sed "s|^BACKEND_API_KEY=.*|BACKEND_API_KEY=$$key|" $(FRONTEND)/.env.example > $(FRONTEND_ENV); \
		echo "Wrote $(FRONTEND_ENV)"; \
	fi

migrate: ## Create or upgrade the backend database schema
	$(MAKE) -C $(BACKEND) migrate

seed: ## Seed sample and demo listings
	$(MAKE) -C $(BACKEND) seed

seed-sample: ## Seed only sample_listings.json (removes demo rows)
	$(MAKE) -C $(BACKEND) seed-sample

secret: ## Print a new random API key
	@$(MAKE) -s --no-print-directory -C $(BACKEND) secret

dev: ## Run backend (:8000) and frontend (:3000) together; Ctrl-C stops both
	@trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT; \
	$(MAKE) -C $(BACKEND) dev & \
	pnpm --dir $(FRONTEND) dev & \
	wait

dev-backend: ## Run the backend dev server
	$(MAKE) -C $(BACKEND) dev

dev-frontend: ## Run the frontend dev server
	pnpm --dir $(FRONTEND) dev

build: ## Production build of the frontend (the backend has no build step)
	pnpm --dir $(FRONTEND) build

test: test-backend test-frontend ## Run all tests

test-backend: ## Run backend tests
	$(MAKE) -C $(BACKEND) test

test-frontend: ## Run frontend tests
	pnpm --dir $(FRONTEND) test

lint: lint-backend lint-frontend ## Lint and type check everything (ruff, mypy, eslint, tsc)

lint-backend: ## Lint and type check the backend
	$(MAKE) -C $(BACKEND) lint

lint-frontend: ## Lint and type check the frontend
	pnpm --dir $(FRONTEND) lint
	pnpm --dir $(FRONTEND) typecheck

check-secrets: ## Fail if the API key or URL appears in the built frontend (run after build)
	pnpm --dir $(FRONTEND) check:secrets
