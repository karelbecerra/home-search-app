# Design: add-listing-data

## Context

The repo has no code yet. See proposal.md (Why) for the motivation, and `TODO.md` D1, D2 and D4 for the agreed decisions this design implements. Toolchain on the dev machine: uv 0.13, Python 3.12–3.14, Node 26, pnpm 12. This change touches the backend only. Changes 2 and 3 build on the schema and layout chosen here, so the layout below is the contract for them.

## Goals / Non-Goals

**Goals:**
- A runnable backend skeleton with a migrated SQLite database, seeded from both datasets.
- Merging duplicates at ingest that is deterministic, explainable and unit-tested without a database.
- A project layout that keeps the core logic (normalize, merge) free of FastAPI and SQLAlchemy, so change 2 can follow the same pattern for search.

**Non-Goals:**
- Search, scoring and API-key security (change 2), and any frontend (change 3).
- Smarter duplicate matching (coordinates, fuzzy matching, address parsers). These are listed under "Ideas for later" in `TODO.md`.
- Live feed ingestion, scheduling, or a write API for listings.

## Decisions

### D-0. Repository layout and split readiness

Each main component lives in its own folder under `app/`, so it can later move to its own repository unchanged. The assessment files and planning docs stay in the root.

```
./                          assessment root (unchanged role)
  TASK.md APP.md PRINCIPLES.md TODO.md CLAUDE.md README.md
  home-search-demo.html  sample_listings.json  data/demo_listings.json
  openspec/                 planning (specs and changes)
  Makefile                  orchestration only: delegates to components
  app/
    backend/                FastAPI service (this change)  -> future repo "home-search-api"
    frontend/               Next.js app (change 3)          -> future repo "home-search-web"
```

Rules that keep the components independent:
- **No cross-component imports or relative paths.** Components only talk over the HTTP API (`/v1`, defined in change 2). The frontend never imports backend code or types; it keeps its own TypeScript mirror of the API schemas.
- **Each component is self-contained and runnable from its own folder:** its own manifest and lockfile, its own `Makefile` (backend) or `package.json` scripts (frontend), plus `README.md`, `.env.example`, `.gitignore` and tests. `cd app/backend && make test` works without the root.
- **The root `Makefile` only delegates** (`$(MAKE) -C app/backend …`, `pnpm --dir app/frontend …`) and holds the few cross-component tasks (`env`, `dev`). Nothing a component needs at runtime lives in the root.
- **Known, temporary exception (user decision, 2026-12-16):** seed data stays in the root (`sample_listings.json`, `data/demo_listings.json`). The backend reaches it only through the configurable settings `HS_SAMPLE_PATH` and `HS_DEMO_PATH`, whose defaults point to `../../`. This is the single cross-boundary reference. Moving the data into `app/backend/data/` is a planned post-MVP refactor (see `TODO.md`).
- The Python package is named `home_search_api` rather than `app`, which avoids a confusing `app/backend/app/` path and matches the future repo name.

### D-1. Backend layout

```
app/backend/
  pyproject.toml            uv project, requires-python >=3.13
  uv.lock
  Makefile                  setup, migrate, seed, seed-sample, dev, test, lint (+ secret in change 2)
  README.md  .env.example  .gitignore
  alembic.ini
  alembic/versions/         migrations
  home_search_api/
    main.py                 FastAPI app factory, /health
    config.py               Settings (pydantic-settings, env prefix HS_)
    db.py                   engine, session factory
    models.py               SQLAlchemy 2.0 typed models
    ingest/
      records.py            Pydantic models for sample and demo records (validation)
      normalize.py          property_key(address, city) -> str      [pure]
      merge.py              pick_canonical(group) -> record          [pure]
      loader.py             read + validate files, convert listedDaysAgo
      seed.py               `python -m home_search_api.ingest.seed [--no-demo]`
  tests/
```

Seed data (root, see the D-0 exception): `sample_listings.json` and `data/demo_listings.json`.

Alternative considered: one flat `home_search_api/` module. Rejected because change 2 adds `home_search_api/search/` in the same layout, and keeping pure logic in its own modules lets us test it without the database.

### D-2. Schema (`listings` table)

| column | type | notes |
| --- | --- | --- |
| `pk` | integer PK | surrogate key, never exposed |
| `source`, `source_id` | text | `UNIQUE(source, source_id)` (feed `id` → `source_id`) |
| `address`, `city`, `state`, `zip` | text | stored exactly as received |
| `price`, `bedrooms`, `sqft` | integer | CHECK >= 0 |
| `bathrooms` | float | CHECK >= 0 |
| `latitude`, `longitude` | float | |
| `listed_date` | date | |
| `status` | text | CHECK IN ('active','pending','sold') |
| `description` | text | |
| `property_key` | text | indexed |
| `is_canonical` | bool | indexed together with `city` for search |
| `is_demo` | bool | |
| `updated_at` | datetime (UTC) | |

Raw values are stored as received; only `property_key` is derived. A separate `properties` table was rejected for now: a single table with a flag is enough for one canonical record per group and keeps the search queries in change 2 simple.

### D-3. Property key normalization

`property_key = norm(address) + "|" + norm_city(city)`, where:

- `norm` lowercases the text and replaces `,` `.` with spaces, keeping `#` as its own token.
- It maps unit designators (`apt`, `apartment`, `unit`, `suite`, `ste`, `#`) to `unit`.
- It maps street suffixes using a small table (street→st, avenue→ave, road→rd, lane→ln, drive→dr, court→ct, boulevard→blvd, place→pl, terrace→ter, circle→cir, parkway→pkwy, highway→hwy) and collapses repeated whitespace.
- `norm_city` trims and lowercases.

Zip is excluded (A2/B8 disagree). Coordinates are excluded (they're the same for units in one building). The function is pure and table-driven, with unit tests on every sample pair plus the negative cases in the spec.

### D-4. Choosing the canonical record

For each `property_key` group: `max` by `(listed_date, reversed (source, source_id))`. In other words, the newest date wins, and on a tie the smallest `(source, source_id)` wins. The function is pure, works on plain records, and is unit-tested. After any upsert or delete, the seed recomputes the flags for **all** groups inside the same transaction. That's O(n) and trivial at this size; recomputing only the affected groups is a future optimization.

### D-5. The seed is atomic and idempotent

1. Load and validate every requested file into memory (Pydantic). Collect all errors, naming the file, position, `(source, id)` and field.
2. If there are any errors, exit non-zero and touch nothing.
3. Open one transaction. Upsert each record by `(source, source_id)`. With `--no-demo`, delete rows where `is_demo` is true. Recompute `property_key` and `is_canonical`. Commit.

Upsert rather than truncate-and-reload keeps `pk` values stable across runs. The seed prints a summary: records stored, canonical count, number of merged groups.

### D-6. Demo dataset

`data/demo_listings.json` holds about 40 hand-written records in the same shape as the sample, except that `listedDaysAgo` (an integer 0–90) replaces `listedDate`. Having both fields, or neither, is a validation error. It uses sources MLS_A and MLS_B with ids prefixed `D` (e.g. `DA101`, `DB201`), so they can't collide with the sample. Coverage (accepted defaults for `TODO.md` questions 21–25):

- the six sample cities, prices $300k–$900k, 1–5 bedrooms, so each city has several pages at a page size of 6
- 3 cross-feed duplicate pairs, including the same building with different units, which must *not* merge
- a few `pending` and `sold` listings, one listing with `listedDaysAgo` 0, and two listings with identical price and date (to exercise score ties in change 2)
- descriptions using the keywords Metro, garage, pool and yard

Demo addresses don't collide with sample addresses. `is_demo` is set from the file it came from, not from a field in the record.

### D-7. Configuration

`pydantic-settings` with the `HS_` prefix reads `HS_DATABASE_URL` (default `sqlite:///./home_search.db`, relative to `app/backend/`), `HS_SAMPLE_PATH` (default `../../sample_listings.json`) and `HS_DEMO_PATH` (default `../../data/demo_listings.json`). `app/backend/.env.example` is committed, and `.env` is gitignored (already covered). Change 2 adds the security settings to the same class.

### D-8. Testing approach

- Unit tests, no database: `normalize` (every sample pair, unit and city negatives) and `merge` (newest wins, tie on date, singletons).
- Loader tests: validation errors (negative price, bad status, bad date, both or neither date fields), and `listedDaysAgo` conversion with an injected "today".
- Seed integration tests on a temporary SQLite file:
  - the sample alone gives 12 records and 8 canonical
  - seeding twice is idempotent
  - `--no-demo` after a full seed removes the demo rows
  - an invalid record makes the run atomic (nothing changes)
  - a newer duplicate takes over as canonical
  - `sample_listings.json` is unchanged (hash before and after)
- A data check that `data/demo_listings.json` passes validation. Logic tests use their own fixtures, never the demo file.
- `/health` is tested with FastAPI's `TestClient`.

## Risks / Trade-offs

- [Hand-written normalization misses real-world variants (e.g. "N." vs "North", typos)] → Documented limitation. The table is easy to extend, and "Ideas for later" lists libpostal or usaddress and coordinate checks.
- [Newest-wins can pick a record with worse data quality] → Accepted per D1. Every raw record is kept, so the rule can be changed and recomputed without data loss.
- [Demo `listedDate` depends on the seed day, so scores differ between machines and days] → That's intended (D2/D4). Tests inject "today" and never use the demo file for logic assertions.
- [SQLite concurrency] → Single-user local demo. WAL mode isn't needed. Documented in the README.
- [Recomputing every group on each seed] → O(n), negligible for hundreds of rows. Noted for scale.

## Migration Plan

Greenfield. `make setup && make migrate && make seed` creates and fills the database. Rollback: delete the SQLite file and rerun. Alembic is the source of truth for the schema from the first migration onward.
