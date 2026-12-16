# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

Phase 1 is built incrementally as three OpenSpec changes in `openspec/changes/`: `add-listing-data` (backend foundation, ingest, seed), then `add-listing-search-api` (search API, API-key security), then `add-search-ui` (Next.js UI, proxy, Phase 2 preview). The backend in `app/backend/` is complete for Phase 1: data model, ingest, seed, `/health`, and the API-key protected search API (`/v1/listings`, `/v1/cities`). There's no `app/frontend/` yet. Check `openspec list` and each change's `tasks.md` for progress.

- `TASK.md`: the implementation brief and binding scope. It covers Phase 1 end to end and the Phase 2 visual preview.
- `APP.md`: the product problem and data model. Its search requirements are part of Phase 1.
- `home-search-demo.html`: a single-file visual reference for look and layout.
- `sample_listings.json`: the official assessment data. The backend seeds it into SQLite. Never edit it.
- `data/demo_listings.json`: 42 recent demo listings (`listedDaysAgo` instead of `listedDate`), seeded alongside the sample data. See D4 in `TODO.md`.
- `TODO.md`: open questions, confirmed decisions (D1, D2, …) and ideas for later. Read it before designing. When an open question gets answered, move it to Decided.
- `PRINCIPLES.md`: Divide and Conquer, plus Incremental Development (see below).
- `openspec/`: OpenSpec spec-driven workflow (`schema: spec-driven`). `openspec/specs/` fills as changes are archived.
- `README.md` (root) and `app/backend/README.md`: setup, seeding, configuration and the duplicate-merging rule.

When you add or change commands or layout, update the Commands and Architecture sections below so they match what actually exists.

## Tech stack

- Frontend: Next.js (App Router, TypeScript) and shadcn/ui (Tailwind).
- Backend: FastAPI, SQLite, SQLAlchemy 2.0 (typed `Mapped[]` / `mapped_column` style), Alembic migrations. The Python environment is managed with `uv`.
- Quality bar: polished, fast, responsive consumer product. Looks and UX matter.

## Repository layout (split-ready monorepo)

```
./            assessment files and docs (TASK.md, APP.md, TODO.md, sample_listings.json, data/), openspec/, root Makefile
app/backend/  FastAPI service, Python package `home_search_api`   (future repo: home-search-api)
app/frontend/ Next.js app                                          (future repo: home-search-web)
```

Each component must stay splittable into its own repository:
- No imports or relative paths across components. They talk only over the HTTP API (`/v1`). The frontend keeps its own TypeScript mirror of the API types.
- Each component is self-contained: its own manifest and lockfile, Makefile or `package.json` scripts, `README.md`, `.env.example`, `.gitignore` and tests, runnable from its own folder.
- The root `Makefile` only delegates (`$(MAKE) -C app/backend …`, `pnpm --dir app/frontend …`) plus the cross-component `env` and `dev` targets.
- Single known exception (temporary, until after the MVP): the backend seed reads the root `sample_listings.json` and `data/demo_listings.json` through `HS_SAMPLE_PATH` and `HS_DEMO_PATH`. Don't add other cross-boundary references.

Full rules: `add-listing-data` design D-0 and `TODO.md` D8.

## Commands

Backend (`cd app/backend`, uv; each `make` target wraps the command next to it; `make help` lists them):
- `make setup` / `uv sync`: install dependencies
- `make migrate` / `uv run alembic upgrade head`: create or migrate the SQLite schema (`app/backend/home_search.db`)
- `uv run alembic revision --autogenerate -m "msg"`: new migration after changing `home_search_api/models.py`
- `make seed` / `uv run python -m home_search_api.ingest.seed`: load the root `sample_listings.json` plus `data/demo_listings.json` (idempotent, atomic)
- `make seed-sample` / `uv run python -m home_search_api.ingest.seed --no-demo`: sample data only (removes demo rows)
- `make secret`: print a new API key; the app refuses to start without one, so put it in `app/backend/.env` as `HS_API_KEYS=<key>` (seed and migrations don't need it)
- `make dev` / `HS_ENABLE_DOCS=true uv run fastapi dev home_search_api/main.py --host 127.0.0.1`: dev server on port 8000, docs at `/docs`
- `make test` / `uv run pytest`: all tests
- `uv run pytest tests/test_core_score.py::test_score_with_target_budget_spec_example`: a single test
- `make lint`: `ruff check`, `ruff format --check`, `mypy` (strict); `make format` applies fixes

Root (orchestration; it only delegates to `app/backend`): `make setup migrate seed`, `make seed-sample`, `make secret`, `make dev-backend`, `make test-backend`, `make lint-backend`.

Manual API check: `KEY=$(grep ^HS_API_KEYS= app/backend/.env | cut -d= -f2 | cut -d, -f1)`, then `curl -H "X-API-Key: $KEY" "127.0.0.1:8000/v1/listings?targetBudget=500000"`.

Planned for change 3 (not there yet): the frontend under `app/frontend` with `pnpm dev`, `pnpm build`, `pnpm lint`, `pnpm typecheck`, `pnpm test` (Vitest), plus root `make env`, `make dev`, `make test`, `make lint`, `make build`.

OpenSpec: use `/opsx:propose`, `/opsx:apply` or `/opsx:apply-poc`, `/opsx:archive`, `/opsx:explore`, `/opsx:sync`, `/opsx:update` (skills live in `.claude/skills/openspec-*`). The CLI is `openspec`.

## The two phases (critical)

The phase boundary is by **feature**, not by layer. Phase 1 is full stack. Everything that belongs to the Search Assistant is Phase 2 and must not exist beyond a static UI preview.

**Phase 1: traditional search, end to end. Build it now; it is visually primary.**
- Backend: SQLite listings table seeded from `sample_listings.json` and the demo dataset, and a search endpoint with filters (city, minPrice, maxPrice, minBedrooms, description keyword), `targetBudget` and recency-based relevance scoring, sorting (relevance / price / newest), and pagination (page, pageSize, total, totalPages).
- Validation: invalid input returns a clear error response (minPrice > maxPrice, negative values, pageSize <= 0, page < 1, unknown or no-match city). It must never crash, return a silent empty result or return wrong data.
- Tests: no matches, tied scores (deterministic tiebreak), invalid filters, pagination boundaries.
- Frontend: header "Home Search", title and description, filter sidebar with Apply and Reset, results with count, sort dropdown, property cards (at least address, price, bedrooms and relevance score), pagination, and loading / no-results / error states. Filter state uses plain React state with TypeScript types. Client validation mirrors the server rules, but the server is the source of truth.

**Phase 2: Search Assistant. Visual preview only.**
- A visible panel near the top with a "Coming in Phase 2" badge, a short natural-language explanation, an example prompt ("Find me a 3-bedroom home in Vienna under $500,000 near Metro."), and a **disabled** input and **disabled** Send button.
- Forbidden: chat logic, NL parsing, AI/LLM calls, agent behavior, hidden/dormant handlers, feature flags or toggles, and any assistant endpoints, backend services, tables or data. The component should be purely presentational, with no state and no event handlers.

**Data rule:** listing data reaches the app **only** through the backend seed, from exactly two sources: `sample_listings.json` (unchanged) and the separate demo dataset. Demo records store `listedDaysAgo`, which the seed turns into `listedDate` at seed time so recency stays meaningful. The frontend never imports either file and never hard-codes listings. No other mock or fabricated listing data. Tests use their own fixtures, never the demo file.

## Architecture guidance

- Backend as built (`app/backend/home_search_api`):
  - `config.py`: settings with the `HS_` prefix; relative paths resolve against `app/backend/`.
  - `db.py` and `models.py`: a single `listings` table holding raw records plus `property_key`, `is_canonical` and `is_demo`.
  - `ingest/`: `records.py` (strict Pydantic validation; the plain `ListingRecord` dataclass), pure `normalize.py` and `merge.py`, `loader.py` (collects all errors, converts `listedDaysAgo`), and `seed.py` (one transaction, recomputes canonical flags).
  - `search/`: `core.py` (pure `filter_listings`, `score`, `sort_scored`, `paginate`; scoring constants live here), `repo.py` (canonical rows, `alsoListedOn`, city names) and `service.py` (domain checks in the fixed order `invalid_price_range`, `unknown_city`, `page_out_of_range`, then the core).
  - `api/`: `routes.py` (the `/v1` router; `get_today` is the dependency tests override to freeze time), `schemas.py` (query model with `extra=forbid` and camelCase response models), `security.py` (the `X-API-Key` router dependency) and `errors.py` (the `{error: {code, message, field, details}}` envelope for every failure).
  - `main.py`: `create_app(settings)` checks the serving config (`check_serving_config`), keeps docs off unless `HS_ENABLE_DOCS`, adds CORS only for explicit origins, and adds `nosniff`, `no-store` on `/v1`, and a request log without headers or query values.
  - Tests use fixtures from `tests/factories.py` and a migrated temporary SQLite database from `tests/conftest.py`. `conftest.py` clears `HS_*` env vars, ignores `.env` and sets a test key before importing the app, and provides `make_app` (frozen today) and an authenticated `client`.
- Backend: keep filter, score and paginate logic as pure functions over listing records, separate from FastAPI routes and SQLAlchemy queries, so the core logic can be unit-tested without HTTP or a DB. Routes validate input (Pydantic), call the core, and map domain errors to 4xx responses with a clear message.
- Security model (server-side proxy, `TODO.md` D5): the browser never calls FastAPI. It calls only same-origin Next.js route handlers (`/api/listings`, `/api/cities`), which forward to FastAPI `/v1` with `X-API-Key`, read from server-only env vars (`BACKEND_API_URL`, `BACKEND_API_KEY`). Never add a `NEXT_PUBLIC_` API URL or key, and never enable backend CORS for the app (`HS_CORS_ORIGINS` stays empty). Every new backend data route goes under the `/v1` router, so it's key-protected by default.
- Frontend: put all API calls in one small client module with typed request/response shapes that mirror the backend schemas (`app/backend/README.md` is the API contract). Components receive data and callbacks through props.
- Suggested components: `Header`, `SearchAssistantPreview`, `FilterPanel`, `ResultsView`, `PropertyCard`, `Pagination`.

## Domain notes

- `id` is unique only **per source**. Use `(source, id)` as the identity key everywhere (DB unique constraint, seed upserts, React keys).
- Feeds overlap: the same property appears from MLS_A and MLS_B with slightly different address, zip, price and description strings (e.g. A1/B7, A5/B11). City/state/zip may be inconsistent. Duplicates are merged at ingest: every raw record is kept, and the record with the newest `listedDate` in each group is the one searched (D1 in `TODO.md`). Other normalization (e.g. case-insensitive city match) is a deliberate decision, documented in the README.
- The scoring formula is our design: budget fit plus recency, with recency measured from the current date (D2 and D3 in `TODO.md`). Scoring functions take `now` as a parameter so tests are deterministic. The README must explain the formula and its trade-offs.

## Using the reference HTML

Take the **visual language** from `home-search-demo.html`:
- Palette: background `#f5f4ef`, text `#20342f`, header `#183d34`, accent/button `#205b48`, muted `#61736b`, eyebrow `#477566`, panel border `#dce3db`, input border `#cbd6cd`, soft-green secondary `#e9f1e9`, error `#a23525`.
- Shapes: white panels, 16px panel radius, 9px input radius, subtle shadow (`0 3px 12px #183d3408`), uppercase letter-spaced "eyebrow" labels, tight negative letter-spacing on headings.
- Layout: a 300px left sidebar plus a fluid results column (`max-width ~1180px`). It collapses to one column below ~650px with no horizontal scroll.

Map the palette into shadcn/Tailwind theme tokens (CSS variables) rather than hard-coding hex values in components.

Do **not** port its embedded listings array, its working chat/regex parser (Phase 2 is preview-only), its save/favorites feature or its status filter. Those are not in scope. Its client-side scoring is not the spec: relevance is computed in the backend.

## Working principles (PRINCIPLES.md)

- Divide and conquer: backend core, backend API, frontend client and UI components are separate parts with clear contracts. Don't split into extra services without need.
- Incremental: get a minimal runnable baseline first (e.g. seeded DB, then a working search endpoint with tests, then the UI wired to it). Add one vertical slice at a time, keeping both apps building and the tests green after each step.
