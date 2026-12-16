# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

Phase 1 was built incrementally as three OpenSpec changes, now archived in `openspec/changes/archive/`: `add-listing-data` (backend foundation, ingest, seed), then `add-listing-search-api` (search API, API-key security), then `add-search-ui` (Next.js UI, proxy, Phase 2 preview). A fourth change, `refine-relevance-scoring` (relevance v2: asymmetric budget fit with a tolerance band, the optional `near` location signal, a weights table, and the target-within-price-range check; `assessment/TODO.md` D9), is archived there too. Phase 1 is complete: the backend in `app/backend/` (data model, ingest, seed, `/health`, and the API-key protected search API `/v1/listings`, `/v1/cities`) and the Next.js UI in `app/frontend/` (search page, same-origin proxy, Phase 2 preview). The current requirements live in the main specs under `openspec/specs/` (`listing-ingestion`, `listing-search`, `api-access-control`, `search-api-proxy`, `search-ui`, `search-assistant-preview`, `hosting`). A fifth change, `add-vercel-deployment` (one Vercel project with Services, database built at deploy time and served read-only; `assessment/TODO.md` D10), is archived there too; the app is live at https://home-search-app-nu.vercel.app. New work starts as a new change (`/opsx:propose`); `openspec list` shows active changes.

The assessment brief and planning docs live in `assessment/`:
- `assessment/TASK.md`: the implementation brief and binding scope. It covers Phase 1 end to end and the Phase 2 visual preview.
- `assessment/APP.md`: the product problem and data model. Its search requirements are part of Phase 1.
- `assessment/home-search-demo.html`: a single-file visual reference for look and layout.
- `assessment/TODO.md`: open questions, confirmed decisions (D1, D2, …) and ideas for later. Read it before designing. When an open question gets answered, move it to Decided.
- `assessment/PRINCIPLES.md`: Divide and Conquer, plus Incremental Development (see below).
- `assessment/RELEVANCE.md`: the relevance formula, examples and trade-offs in one page.

Seed data lives in `data/`:
- `data/sample_listings.json`: the official assessment data. The backend seeds it into SQLite. Never edit it.
- `data/demo_listings.json`: 42 recent demo listings (`listedDaysAgo` instead of `listedDate`), seeded alongside the sample data. See D4 in `assessment/TODO.md`.

Other root files:
- `openspec/`: OpenSpec spec-driven workflow (`schema: spec-driven`). `openspec/specs/` holds the main specs, updated when a change is archived; `openspec/changes/archive/` keeps the archived changes with their proposals, designs and tasks.
- `README.md` (root) and `app/backend/README.md`: setup, seeding, configuration, the duplicate-merging rule and the Vercel deployment ("Deploy (Vercel)").
- `vercel.json` and `.vercelignore`: deployment orchestration (Vercel Services). `web` = `app/frontend` (the only public service), `api` = `app/backend` (internal, reached through a binding injected as `BACKEND_API_URL`). `.vercelignore` keeps `.env*` and `*.db` out of uploads and must keep `data/` (the build seeds from it).

When you add or change commands or layout, update the Commands and Architecture sections below so they match what actually exists.

## Tech stack

- Frontend: Next.js (App Router, TypeScript) and shadcn/ui (Tailwind).
- Backend: FastAPI, SQLite, SQLAlchemy 2.0 (typed `Mapped[]` / `mapped_column` style), Alembic migrations. The Python environment is managed with `uv`.
- Quality bar: polished, fast, responsive consumer product. Looks and UX matter.

## Repository layout (split-ready monorepo)

```
./            README.md, CLAUDE.md, root Makefile, vercel.json + .vercelignore (deploy), data/ (sample and demo listings), openspec/
assessment/   brief and planning docs (TASK.md, APP.md, TODO.md, PRINCIPLES.md, RELEVANCE.md, home-search-demo.html)
app/backend/  FastAPI service, Python package `home_search_api`   (future repo: home-search-api)
app/frontend/ Next.js app                                          (future repo: home-search-web)
```

Each component must stay splittable into its own repository:
- No imports or relative paths across components. They talk only over the HTTP API (`/v1`). The frontend keeps its own TypeScript mirror of the API types.
- Each component is self-contained: its own manifest and lockfile, Makefile or `package.json` scripts, `README.md`, `.env.example`, `.gitignore` and tests, runnable from its own folder.
- The root `Makefile` only delegates (`$(MAKE) -C app/backend …`, `pnpm --dir app/frontend …`) plus the cross-component `env` and `dev` targets.
- Single known exception (temporary, until after the MVP): the backend seed reads `data/sample_listings.json` and `data/demo_listings.json` through `HS_SAMPLE_PATH` and `HS_DEMO_PATH`. Don't add other cross-boundary references.

Full rules: `add-listing-data` design D-0 and `assessment/TODO.md` D8.

## Commands

Backend (`cd app/backend`, uv; each `make` target wraps the command next to it; `make help` lists them):
- `make setup` / `uv sync`: install dependencies
- `make migrate` / `uv run alembic upgrade head`: create or migrate the SQLite schema (`app/backend/home_search.db`)
- `uv run alembic revision --autogenerate -m "msg"`: new migration after changing `home_search_api/models.py`
- `make seed` / `uv run python -m home_search_api.ingest.seed`: load `data/sample_listings.json` plus `data/demo_listings.json` (idempotent, atomic)
- `make seed-sample` / `uv run python -m home_search_api.ingest.seed --no-demo`: sample data only (removes demo rows)
- `make build-db` / `uv run python -m home_search_api.ingest.build_db`: migrate + full seed in one step; the Vercel build script (`[tool.vercel.scripts] build`)
- `make secret`: print a new API key; the app refuses to start without one, so put it in `app/backend/.env` as `HS_API_KEYS=<key>` (seed and migrations don't need it)
- `make dev` / `HS_ENABLE_DOCS=true uv run fastapi dev home_search_api/main.py --host 127.0.0.1`: dev server on port 8000, docs at `/docs`
- `make test` / `uv run pytest`: all tests
- `uv run pytest tests/test_core_score.py::test_score_with_target_budget_spec_example`: a single test
- `make lint`: `ruff check`, `ruff format --check`, `mypy` (strict); `make format` applies fixes

Frontend (`cd app/frontend`, pnpm; needs `.env.local` with `BACKEND_API_URL` and `BACKEND_API_KEY`, see `.env.example`):
- `pnpm install`: install dependencies
- `pnpm dev`: dev server on port 3000 (the backend must be running)
- `pnpm build` / `pnpm start`: production build and server
- `pnpm lint`: ESLint; `pnpm typecheck`: `next typegen && tsc --noEmit` (typegen first, because `LayoutProps` and route types are generated)
- `pnpm test`: all Vitest tests (jsdom); `pnpm test src/components/FilterPanel`: one file; `pnpm test -t "Reset clears"`: tests whose name matches; `pnpm test:watch`
- `pnpm check:secrets`: after a build, fails if the API key or backend URL appears in `.next/static` or prerendered pages

Root (orchestration; delegates to the components, plus the cross-component `env` and `dev`; `make help` lists them):
- `make setup env migrate seed`: install both apps, write one shared key to `app/backend/.env` and `app/frontend/.env.local` (only files that are missing), create and seed the database
- `make dev`: both servers (backend :8000, frontend :3000); Ctrl-C stops both
- `make test`, `make lint` (ruff, mypy, eslint, tsc), `make build` (frontend), `make check-secrets`
- per component: `make dev-backend`, `make dev-frontend`, `make test-backend`, `make test-frontend`, `make lint-backend`, `make lint-frontend`, `make seed-sample`, `make secret`

Deploy (Vercel, from the root; details in the root README "Deploy (Vercel)"): `vercel deploy` (preview), `vercel deploy --prod`. Project env vars: `HS_API_KEYS` and `BACKEND_API_KEY` (one key), `HS_DATABASE_READ_ONLY=true`.

Manual API check: `KEY=$(grep ^HS_API_KEYS= app/backend/.env | cut -d= -f2 | cut -d, -f1)`, then `curl -H "X-API-Key: $KEY" "127.0.0.1:8000/v1/listings?targetBudget=500000"`.

Proxy check: `curl "localhost:3000/api/listings?city=Vienna"` (no key needed; the Next.js server adds it).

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
  - `config.py`: settings with the `HS_` prefix; relative paths resolve against `app/backend/`. `HS_DATABASE_READ_ONLY` makes the API open the SQLite file read-only and immutable, and refuse to start if it is missing (deployments).
  - `db.py` and `models.py`: a single `listings` table holding raw records plus `property_key`, `is_canonical` and `is_demo`. `make_engine(url, read_only=…)`.
  - `ingest/`: `records.py` (strict Pydantic validation; the plain `ListingRecord` dataclass), pure `normalize.py` and `merge.py`, `loader.py` (collects all errors, converts `listedDaysAgo`), `seed.py` (one transaction, recomputes canonical flags) and `build_db.py` (migrate + seed, the deploy-time build).
  - `search/`: `core.py` (pure `filter_listings`, `score`, `sort_scored`, `paginate`; scoring constants live here), `repo.py` (canonical rows, `alsoListedOn`, city names) and `service.py` (domain checks in the fixed order `invalid_price_range`, `target_budget_outside_range`, `unknown_city`, `unknown_location` (resolves the `near` anchor), `page_out_of_range`, then the core).
  - `api/`: `routes.py` (the `/v1` router; `get_today` is the dependency tests override to freeze time), `schemas.py` (query model with `extra=forbid` and camelCase response models), `security.py` (the `X-API-Key` router dependency) and `errors.py` (the `{error: {code, message, field, details}}` envelope for every failure).
  - `main.py`: `create_app(settings)` checks the serving config (`check_serving_config`), keeps docs off unless `HS_ENABLE_DOCS`, adds CORS only for explicit origins, and adds `nosniff`, `no-store` on `/v1`, and a request log without headers or query values.
  - Tests use fixtures from `tests/factories.py` and a migrated temporary SQLite database from `tests/conftest.py`. `conftest.py` clears `HS_*` env vars, ignores `.env` and sets a test key before importing the app, and provides `make_app` (frozen today) and an authenticated `client`.
- Backend: keep filter, score and paginate logic as pure functions over listing records, separate from FastAPI routes and SQLAlchemy queries, so the core logic can be unit-tested without HTTP or a DB. Routes validate input (Pydantic), call the core, and map domain errors to 4xx responses with a clear message.
- Security model (server-side proxy, `assessment/TODO.md` D5): the browser never calls FastAPI. It calls only same-origin Next.js route handlers (`/api/listings`, `/api/cities`), which forward to FastAPI `/v1` with `X-API-Key`, read from server-only env vars (`BACKEND_API_URL`, `BACKEND_API_KEY`). Never add a `NEXT_PUBLIC_` API URL or key, and never enable backend CORS for the app (`HS_CORS_ORIGINS` stays empty). Every new backend data route goes under the `/v1` router, so it's key-protected by default.
- Frontend as built (`app/frontend/src`). Next.js 16 with Cache Components: read the bundled docs in `node_modules/next/dist/docs/` before using Next APIs (`app/frontend/AGENTS.md`); e.g. route handlers can't export `dynamic`, and `useSearchParams` needs a `Suspense` boundary.
  - `lib/server/backend.ts`: the proxy (`server-only`). `forward(endpoint, request, env, …)` uses fixed backend paths (resolved under `BACKEND_API_URL`, keeping its path prefix), a query-parameter allowlist (`ALLOWED_LISTING_PARAMS`; update it when the API gains a parameter), `redirect: "error"`, a 5 s timeout and `no-store`. 200/400/422 pass through; other statuses → 502, timeout → 504. `app/api/{listings,cities}/route.ts` only call it.
  - `lib/search/`: `types.ts` (hand-maintained mirror of the backend contract), `url.ts` (URL ⇄ `AppliedSearch`; lenient parse, canonical order, defaults omitted), `validate.ts` (client rules mirroring the server), `format.ts`. All pure and unit-tested.
  - `lib/api.ts`: the only browser `fetch` (`ApiRequestError` with `isValidation`); `lib/use-listings.ts` (abort + stale-result guard, derived loading, `retry`), `lib/use-cities.ts`.
  - `components/SearchExperience.tsx`: the client boundary. The URL is the applied search; every action `router.push`es a new URL and focuses the results heading. `FilterPanel` holds the draft and is remounted (keyed by the applied filters) when the URL changes. Server field errors (`error.field`) are shown on that input.
  - `ResultsView` (loading / error / empty / results), `ResultsToolbar`, `PropertyCard`, `ScoreHint`, `Pagination`, `AppliedFiltersSummary`, `PropertyIllustration`, `Header`, `SearchSkeleton`; `components/ui/` holds shadcn primitives (style radix-nova; `cn` comes from the `cn` package).
  - `SearchAssistantPreview.tsx`: server component, static and disabled; its tests also assert that `src/app/api` holds only `listings` and `cities`.
  - Theme: palette and shape tokens are CSS variables in `app/globals.css` (`bg-header`, `text-eyebrow`, `rounded-panel`, `shadow-panel`, the `eyebrow` utility); no hex values in components. Security headers (CSP etc.) are in `next.config.ts`.
  - Tests: `*.test.ts(x)` next to the code; `src/test/fixtures.ts` (`makeListing`, `makePage`), `src/test/navigation.ts` (mock `next/navigation` with `vi.mock("next/navigation", async () => (await import("@/test/navigation")).navigationMock)`), and `SearchExperience` accepts `listingsFetcher` / `citiesFetcher` for injection. `setup.ts` polyfills what Radix Select needs in jsdom.

## Domain notes

- `id` is unique only **per source**. Use `(source, id)` as the identity key everywhere (DB unique constraint, seed upserts, React keys).
- Feeds overlap: the same property appears from MLS_A and MLS_B with slightly different address, zip, price and description strings (e.g. A1/B7, A5/B11). City/state/zip may be inconsistent. Duplicates are merged at ingest: every raw record is kept, and the record with the newest `listedDate` in each group is the one searched (D1 in `assessment/TODO.md`). Other normalization (e.g. case-insensitive city match) is a deliberate decision, documented in the README.
- The scoring formula is our design: budget fit, proximity to the optional `near` location and recency, weighted by which signals apply, with recency measured from the current date (D2, D3 and D9 in `assessment/TODO.md`; summary in `assessment/RELEVANCE.md`). Scoring functions take `now` as a parameter so tests are deterministic. The README must explain the formula and its trade-offs.

## Using the reference HTML

Take the **visual language** from `assessment/home-search-demo.html`:
- Palette: background `#f5f4ef`, text `#20342f`, header `#183d34`, accent/button `#205b48`, muted `#61736b`, eyebrow `#477566`, panel border `#dce3db`, input border `#cbd6cd`, soft-green secondary `#e9f1e9`, error `#a23525`.
- Shapes: white panels, 16px panel radius, 9px input radius, subtle shadow (`0 3px 12px #183d3408`), uppercase letter-spaced "eyebrow" labels, tight negative letter-spacing on headings.
- Layout: a 300px left sidebar plus a fluid results column (`max-width ~1180px`). It collapses to one column below ~650px with no horizontal scroll.

Map the palette into shadcn/Tailwind theme tokens (CSS variables) rather than hard-coding hex values in components.

Do **not** port its embedded listings array, its working chat/regex parser (Phase 2 is preview-only), its save/favorites feature or its status filter. Those are not in scope. Its client-side scoring is not the spec: relevance is computed in the backend.

## Working principles (assessment/PRINCIPLES.md)

- Divide and conquer: backend core, backend API, frontend client and UI components are separate parts with clear contracts. Don't split into extra services without need.
- Incremental: get a minimal runnable baseline first (e.g. seeded DB, then a working search endpoint with tests, then the UI wired to it). Add one vertical slice at a time, keeping both apps building and the tests green after each step.
