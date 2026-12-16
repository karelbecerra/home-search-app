# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

No application code exists yet. The repo currently holds only the brief and references:

- `TASK.md`: the **current** assignment (frontend view only, two phases). It is the binding scope.
- `APP.md`: the wider product problem (full-stack listing search with scoring, pagination, tests). This is the **later** backend/integration target, not the current task.
- `home-search-demo.html`: a single-file visual reference for look and layout.
- `sample_listings.json`: sample data for the eventual backend.
- `PRINCIPLES.md`: Divide and Conquer, plus Incremental Development (see below).
- `openspec/`: OpenSpec spec-driven workflow (`schema: spec-driven`). `openspec/specs/` is empty so far.

When you scaffold the app, update the Commands and Architecture sections below so they match what actually exists.

## Tech stack (user-mandated)

- Frontend: Next.js (App Router, TypeScript) and shadcn/ui (Tailwind). This **overrides** TASK.md's fallback of "Vite + React".
- Backend (later, per APP.md): FastAPI, SQLite, SQLAlchemy 2.0 (typed `Mapped[]` / `mapped_column` style), Alembic migrations. The Python environment is managed with `uv`.
- Auth: a managed auth provider is planned, but TASK.md excludes authentication for now.
- Quality bar: polished, fast, responsive consumer product. Looks and UX matter.

Intended layout: `frontend/` (Next.js) and `backend/` (FastAPI, uv project), side by side at the repo root.

## Commands

These are the planned commands; confirm them against `package.json` / `pyproject.toml` once they exist.

Frontend (`cd frontend`, pnpm):
- `pnpm dev`: dev server
- `pnpm build`: production build (acceptance criterion: must pass)
- `pnpm lint`
- `pnpm exec tsc --noEmit`: type check
- `pnpm dlx shadcn@latest add <component>`: add a shadcn/ui component

Backend (`cd backend`, uv):
- `uv sync`: install dependencies
- `uv run fastapi dev app/main.py`: dev server
- `uv run pytest`: run all tests
- `uv run pytest tests/test_scoring.py::test_name -q`: run a single test
- `uv run alembic upgrade head` / `uv run alembic revision --autogenerate -m "msg"`: migrations

OpenSpec: use `/opsx:propose`, `/opsx:apply` or `/opsx:apply-poc`, `/opsx:archive`, `/opsx:explore`, `/opsx:sync`, `/opsx:update` (skills live in `.claude/skills/openspec-*`). The CLI is `openspec`.

## The two phases (critical)

**Phase 1: traditional search UI. Build it now; it is visually primary.**
- Header "Home Search", page title and description.
- Filter sidebar: city, min price, max price, min bedrooms, description keyword, target budget. Apply and Reset buttons.
- Filter state uses plain React state with a TypeScript type. Reset clears the form. Apply validates (at minimum `minPrice <= maxPrice`, non-negative numbers) and updates a local "applied filters" summary.
- Results area: heading, sort dropdown (Relevance / Price / Newest), card-layout structure, pagination controls, and an intentional **empty state** ("Property listings will appear here when search data is connected."). A neutral skeleton may hint at the card layout.
- No network requests in the current task. Shape the applied-filter object and the results props so a future API call can be dropped in at one seam (document where in the README).

**Phase 2: Search Assistant. Visual preview only.**
- A visible panel near the top with a "Coming in Phase 2" badge, a short natural-language explanation, an example prompt ("Find me a 3-bedroom home in Vienna under $500,000 near Metro."), and a **disabled** input and **disabled** Send button.
- Forbidden: chat logic, NL parsing, AI/LLM calls, agent behavior, hidden/dormant handlers, assistant endpoints, feature flags or toggles that could enable it. The component should be purely presentational, with no state and no event handlers.

**Strict scope for the current task:** no backend code, no API endpoints, no DB, no auth, no mock data, no fake property cards, and no importing `sample_listings.json` into the frontend. The FastAPI/SQLite stack only applies once the user starts the APP.md integration work.

## Using the reference HTML

Take only the **visual language** from `home-search-demo.html`:
- Palette: background `#f5f4ef`, text `#20342f`, header `#183d34`, accent/button `#205b48`, muted `#61736b`, eyebrow `#477566`, panel border `#dce3db`, input border `#cbd6cd`, soft-green secondary `#e9f1e9`, error `#a23525`.
- Shapes: white panels, 16px panel radius, 9px input radius, subtle shadow (`0 3px 12px #183d3408`), uppercase letter-spaced "eyebrow" labels, tight negative letter-spacing on headings.
- Layout: a 300px left sidebar plus a fluid results column (`max-width ~1180px`). It collapses to one column below ~650px with no horizontal scroll.

Do **not** port its embedded listings array, its working chat/regex parser, its scoring, its save/favorites feature or its status filter. Those contradict TASK.md. Map the palette into shadcn/Tailwind theme tokens (CSS variables) rather than hard-coding hex values in components.

## Domain notes (for the later APP.md backend work)

- `id` is unique only **per source**. Use `(source, id)` as the identity key everywhere (DB unique constraint, React keys).
- Feeds overlap: the same property appears from MLS_A and MLS_B with slightly different address, zip, price and description strings (e.g. A1/B7, A5/B11). City/state/zip may be inconsistent. Any dedup or normalization is a deliberate, documented decision.
- APP.md requires: filters (minPrice, maxPrice, minBedrooms, city, description keyword), relevance = targetBudget fit combined with recency (a scoring design you explain in the README), pagination with page/pageSize, explicit validation errors (minPrice > maxPrice, pageSize <= 0, unknown city) instead of empty or wrong results, and tests for no matches, tied scores (need a deterministic tiebreak), invalid input and page boundaries.

## Working principles (PRINCIPLES.md)

- Divide and conquer: small components with clear contracts (suggested: `Header`, `SearchAssistantPreview`, `FilterPanel`, `ResultsView`, `Pagination`). Don't split into extra services without need.
- Incremental: get a minimal runnable baseline first, then add one vertical slice at a time, keeping the app building and verified after each step (`pnpm build`, lint, type check).
