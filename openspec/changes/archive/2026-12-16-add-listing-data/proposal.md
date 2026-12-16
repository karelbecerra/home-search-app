# Proposal: add-listing-data

Step 1 of 3 for Phase 1 (traditional search, end to end):

1. **add-listing-data** (this change): backend foundation, data model, ingest with duplicate merging, seed.
2. `add-listing-search-api`: search, scoring, validation, API-key security.
3. `add-search-ui`: Next.js UI, server-side API proxy, Phase 2 Search Assistant preview, README.

## Why

The search experience in `APP.md` needs real listing data in a database before any search logic or UI can exist. The two feeds overlap: four of the twelve sample records are the same homes listed by both MLS_A and MLS_B. If nothing is done, search would show duplicates or outdated prices. The sample data is also 3–5 months old, which, given recency measured from today (D2 in `TODO.md`), would make recency scoring invisible. That is why a recent demo dataset is needed (D4).

## What Changes

- Monorepo layout prepared for a future split: every main component lives under `app/` (`app/backend/` now, `app/frontend/` in step 3) and is self-contained (its own manifest, lockfile, Makefile or scripts, README, `.env.example`, `.gitignore` and tests). The assessment files and planning docs stay in the root. The root `Makefile` only delegates.
- New `app/backend/` Python project managed with uv (package `home_search_api`; FastAPI app skeleton, SQLAlchemy 2.0, Alembic, pytest, ruff, mypy).
- SQLite schema for listings, created through an Alembic migration.
  - Identity is `(source, id)`.
  - Every raw feed record is kept.
  - Each record carries a `property_key` and an `is_canonical` flag (D1).
- Ingest pipeline:
  - Validates each record. The seed is atomic: an invalid file writes nothing.
  - Normalizes addresses into a `property_key`.
  - Merges duplicates: the newest `listedDate` wins, ties go to the `(source, id)` that sorts first.
- A demo dataset of about 40 recent listings in `data/demo_listings.json`. Records store `listedDaysAgo`, which the seed converts to `listedDate` when it runs.
- An idempotent seed command that loads `sample_listings.json` and the demo dataset. The `--no-demo` option loads only the sample data and removes any demo rows already seeded.
- A minimal `GET /health` endpoint, so the backend is runnable and checkable in this step.
- `app/backend/Makefile` (`setup`, `migrate`, `seed`, `seed-sample`, `dev`, `test`, `lint`) and a root `Makefile` that delegates to it (`setup`, `migrate`, `seed`, `dev-backend`, `test-backend`, `lint-backend`).
- `app/backend/README.md` (component setup, seeding, tests, duplicate merging) and a root `README.md` (assessment overview, repository layout, quick start that links to the component README). `CLAUDE.md` commands and layout updated to match what now exists.

## Capabilities

### New Capabilities
- `listing-ingestion`: how listing feed records are validated, stored, identified, merged into one canonical record per property, and seeded (sample and demo datasets).

### Modified Capabilities
<!-- none: no specs exist yet -->

## Impact

- New code: `app/backend/` (package `home_search_api`, Alembic migrations, tests, component Makefile, README, `.env.example`, `.gitignore`), `data/demo_listings.json` (root, temporary; see design D-0), root `Makefile` and `README.md`.
- New dependencies (backend): fastapi, uvicorn (via `fastapi[standard]`), sqlalchemy, alembic, pydantic-settings; dev: pytest, ruff, mypy.
- New local artifact: a SQLite database file (gitignored).
- `sample_listings.json` is read only, never modified.
- No frontend changes. No Search Assistant (Phase 2) code or data.
- Accepted defaults from `TODO.md` that this change relies on: 1a (tiebreak), 21–25 (demo data shape). See design.md.
