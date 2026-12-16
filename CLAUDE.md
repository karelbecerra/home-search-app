# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

No application code exists yet. The repo currently holds only the brief and references:

- `TASK.md`: the implementation brief and binding scope. It covers Phase 1 end to end and the Phase 2 visual preview.
- `APP.md`: the product problem and data model. Its search requirements are part of Phase 1.
- `home-search-demo.html`: a single-file visual reference for look and layout.
- `sample_listings.json`: the official assessment data. The backend seeds it into SQLite. Never edit it.
- Demo dataset (planned, e.g. `data/demo_listings.json`): recent demo listings, seeded alongside the sample data. See D4 in `TODO.md`.
- `TODO.md`: open questions, confirmed decisions (D1, D2, …) and ideas for later. Read it before designing. When an open question gets answered, move it to Decided.
- `PRINCIPLES.md`: Divide and Conquer, plus Incremental Development (see below).
- `openspec/`: OpenSpec spec-driven workflow (`schema: spec-driven`). `openspec/specs/` is empty so far.

When you scaffold the app, update the Commands and Architecture sections below so they match what actually exists.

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

These are the planned commands; confirm them against `package.json` / `pyproject.toml` once they exist.

Frontend (`cd app/frontend`, pnpm):
- `pnpm dev`: dev server
- `pnpm build`: production build
- `pnpm lint`
- `pnpm typecheck`: type check (`tsc --noEmit`)
- `pnpm test` / `pnpm test src/lib/search/validate.test.ts`: all Vitest tests / a single file
- `pnpm dlx shadcn@latest add <component>`: add a shadcn/ui component

Backend (`cd app/backend`, uv; `make` targets wrap these):
- `uv sync`: install dependencies
- `uv run alembic upgrade head`: create or migrate the SQLite schema
- `uv run alembic revision --autogenerate -m "msg"`: new migration
- `uv run python -m home_search_api.ingest.seed [--no-demo]`: load the root `sample_listings.json` plus the demo dataset (must be idempotent); `--no-demo` loads the sample data only
- `uv run fastapi dev home_search_api/main.py`: dev server
- `uv run pytest`: run all tests
- `uv run pytest tests/test_core_score.py::test_name -q`: run a single test

Root (orchestration): `make setup env migrate seed dev`, `make test`, `make lint`, `make build`.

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

- Backend: keep filter, score and paginate logic as pure functions over listing records, separate from FastAPI routes and SQLAlchemy queries, so the core logic can be unit-tested without HTTP or a DB. Routes validate input (Pydantic), call the core, and map domain errors to 4xx responses with a clear message.
- Frontend: put all API calls in one small client module with typed request/response shapes that mirror the backend schemas. Components receive data and callbacks through props. The browser calls only same-origin Next.js route handlers (`/api/listings`, `/api/cities`). Those forward to FastAPI with `X-API-Key`, read from server-only env vars (`BACKEND_API_URL`, `BACKEND_API_KEY`; never `NEXT_PUBLIC_`). CORS stays off on the backend. See `TODO.md` D5.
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
