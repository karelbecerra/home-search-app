# Home Search API (backend)

FastAPI + SQLite (SQLAlchemy 2.0, Alembic) service for the Home Search app. It loads MLS listing feeds into SQLite, merges cross-feed duplicates, and (from the next change) serves the search API.

This folder is a self-contained component (future repository `home-search-api`). Everything below runs from inside `app/backend/`.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) 0.13 or later (it installs a matching Python, 3.13+, if needed)
- `make` (optional; every target is a thin wrapper around a `uv run` command)

## Quick start

```bash
make setup      # uv sync: create .venv and install dependencies
make migrate    # uv run alembic upgrade head: create the SQLite schema
make seed       # load sample + demo listings (safe to rerun)
make dev        # http://127.0.0.1:8000/health -> {"status": "ok"}
```

| Target | Command | What it does |
| --- | --- | --- |
| `setup` | `uv sync` | Install dependencies |
| `migrate` | `uv run alembic upgrade head` | Create or upgrade the schema |
| `seed` | `uv run python -m home_search_api.ingest.seed` | Load the sample and demo datasets |
| `seed-sample` | `… seed --no-demo` | Load only `sample_listings.json` and remove demo rows |
| `dev` | `uv run fastapi dev home_search_api/main.py --host 127.0.0.1` | Dev server with reload (localhost only) |
| `test` | `uv run pytest` | Run all tests |
| `lint` | `ruff check`, `ruff format --check`, `mypy` (strict) | Lint, format check, type check |
| `format` | `ruff check --fix`, `ruff format` | Apply formatting |

Run a single test: `uv run pytest tests/test_seed.py::test_seeding_twice_is_idempotent`.

New migration after changing `home_search_api/models.py`: `uv run alembic revision --autogenerate -m "describe change"`.

## Configuration

Settings come from environment variables with the `HS_` prefix, or from a `.env` file in this folder (copy `.env.example`). Relative paths resolve against this folder, whatever the current directory is.

| Variable | Default | Purpose |
| --- | --- | --- |
| `HS_DATABASE_URL` | `sqlite:///./home_search.db` | Database. The file is gitignored. |
| `HS_SAMPLE_PATH` | `../../sample_listings.json` | Official sample feed (read only, never modified) |
| `HS_DEMO_PATH` | `../../data/demo_listings.json` | Recent demo listings |

The two data paths point outside this component on purpose. Until after the MVP, the seed data lives in the repository root. These two settings are the only reference that crosses the component boundary. When the backend moves to its own repository, copy the files into it and set the paths (or move them into `data/` here and change the defaults).

## Data model

One table, `listings`. Every raw feed record is stored exactly as received.

- **Identity** is `(source, source_id)`: feed ids are unique only within a source. This pair has a unique constraint and is the upsert key, so internal `pk` values stay stable across reseeds.
- **`property_key`** is the only derived column, used to find duplicates (see below).
- **`is_canonical`** marks the one record per property that search uses.
- **`is_demo`** marks rows that came from the demo dataset.
- CHECK constraints reject negative `price`, `bedrooms`, `bathrooms` and `sqft`, and any status other than `active`, `pending` or `sold`.

## Seeding

```bash
uv run python -m home_search_api.ingest.seed            # sample + demo
uv run python -m home_search_api.ingest.seed --no-demo  # sample only
```

1. **Validate everything first.** Strict types with no silent coercion (for example `"450000"` is not a price), required fields, no unknown fields, non-negative numbers, ISO dates and a known status. All errors across all files are reported, each with file, position, `(source, id)` and field. If anything is invalid, the seed exits with status 1 and **writes nothing**.
2. **One transaction.** Upsert by `(source, source_id)`. With `--no-demo`, demo rows are deleted. Then `property_key` and `is_canonical` are recomputed for every row.
3. **Summary**, for example:
   ```
   Stored 54 listings (12 sample, 42 demo): 54 inserted, 0 updated, 0 demo removed.
   Canonical 47 (8 sample, 39 demo); 7 merged duplicate groups.
   ```

Seeding is idempotent: a second run on the same day changes nothing.

### Demo dataset

`sample_listings.json` dates from August–September 2026. Scoring measures recency from today, so on its own the sample data would look uniformly old. `data/demo_listings.json` adds 42 recent listings across the same six cities.

Instead of a fixed `listedDate`, each demo record has `listedDaysAgo`, and the seed sets `listedDate = today (UTC) - listedDaysAgo`. Reseeding on a later day therefore refreshes the dates. A record that has both fields, or neither, is rejected.

The demo data also covers specific cases:
- three cross-feed duplicate pairs: one where the newer MLS_A record wins, one date tie, and one where the newer MLS_B record wins
- two units in one building, which must stay separate
- pending and sold listings
- a listing from today
- a price and date tie

Use `make seed-sample` to work with the official data only.

## Duplicate merging

The MLS_A and MLS_B feeds overlap: the same home appears in both with slightly different strings. In the sample, A1/B7, A2/B8, A3/B9 and A5/B11 are duplicates.

**Matching.** Two records describe the same property when their `property_key` is equal:

```
property_key = norm(address) + "|" + lowercase(trimmed city)
```

`norm` does the following:
- lowercases and turns punctuation into spaces
- maps unit words (`apt`, `apartment`, `unit`, `suite`, `ste`, `#`) to `unit`
- maps street suffixes to their short form (`street`→`st`, `avenue`→`ave`, `road`→`rd`, `court`→`ct`, and so on)
- collapses whitespace

So `123 Main St, Apt 4B` and `123 Main Street, Unit 4B` match. `Apt 4B` and `Apt 5C` do not, and neither does the same address in a different city. Zip code is ignored because feeds disagree on it (A2/B8). Coordinates are ignored because units in one building share them.

**Canonical choice.** In each group, the record with the newest `listedDate` is canonical. On a tie, the record whose `(source, source_id)` sorts first wins. The other records stay stored, and each canonical record can report the other feeds that list it ("Also listed on MLS_B"). The canonical record's own feed is not repeated in that list.

With the sample alone: 12 records are stored and 8 are canonical (A1, A2, A3, A4, A5, A6, A7, B10).

**Limitations (deliberate, for now):**
- Matching is purely textual. Variants outside the tables (`N` vs `North`, typos, `St` meaning *Saint*) won't match.
- Newest-wins can prefer a record with worse data. Because every raw record is kept, the rule can be changed and recomputed without losing data.
- Each seed recomputes every group. That's O(n), which is fine at this size.

Ideas for improvement (address parsing, coordinate checks) are tracked in the repository's `TODO.md`.

## Layout

```
home_search_api/
  main.py             FastAPI app factory, GET /health
  config.py           Settings (HS_ prefix)
  db.py               engine and session factory
  models.py           SQLAlchemy models (listings)
  ingest/
    records.py        feed record validation and the plain ListingRecord type
    normalize.py      property_key (pure)
    merge.py          canonical choice per group (pure)
    loader.py         read and validate datasets, convert listedDaysAgo
    seed.py           the seed command
alembic/versions/     migrations (Alembic is the source of truth for the schema)
tests/                pytest. Logic tests use their own fixtures; only test_demo_data.py reads the demo file.
```

## API

| Method | Path | Auth | Response |
| --- | --- | --- | --- |
| GET | `/health` | none | `200 {"status": "ok"}` when the database answers. `503 {"status": "unavailable"}` otherwise. |

The search endpoints (`/v1/listings`, `/v1/cities`) and API-key authentication come in the next change.

## Notes

- SQLite is used for a single-user local demo. WAL mode and connection pooling aren't needed at this scale.
- The dev server binds to `127.0.0.1` only.
