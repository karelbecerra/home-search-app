# Orchestration only: every target delegates to a component under app/.
.DEFAULT_GOAL := help
.PHONY: help setup migrate seed seed-sample secret dev-backend test-backend lint-backend

BACKEND := app/backend

help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup: ## Install dependencies for all components
	$(MAKE) -C $(BACKEND) setup

migrate: ## Create or upgrade the backend database schema
	$(MAKE) -C $(BACKEND) migrate

seed: ## Seed sample and demo listings
	$(MAKE) -C $(BACKEND) seed

seed-sample: ## Seed only sample_listings.json (removes demo rows)
	$(MAKE) -C $(BACKEND) seed-sample

secret: ## Print a new random API key
	@$(MAKE) -s -C $(BACKEND) secret

dev-backend: ## Run the backend dev server
	$(MAKE) -C $(BACKEND) dev

test-backend: ## Run backend tests
	$(MAKE) -C $(BACKEND) test

lint-backend: ## Lint and type check the backend
	$(MAKE) -C $(BACKEND) lint
