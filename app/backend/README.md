# Home Search API (backend)

FastAPI + SQLite (SQLAlchemy 2.0, Alembic) service for the Home Search app. It loads MLS listing feeds into SQLite, merges cross-feed duplicates, and serves a read-only search API protected by an API key.

This folder is a self-contained component (future repository `home-search-api`). Everything below runs from inside `app/backend/`.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) 0.13 or later (it installs a matching Python, 3.13+, if needed)
- `make` (optional; every target is a thin wrapper around a `uv run` command)

## Quick start

```bash
make setup      # uv sync: create .venv and install dependencies
make migrate    # uv run alembic upgrade head: create the SQLite schema
make seed       # load sample + demo listings (safe to rerun)
echo "HS_API_KEYS=$(make -s secret)" >> .env   # the API refuses to start without a key
make dev        # http://127.0.0.1:8000/health -> {"status": "ok"}, docs at /docs
```

| Target | Command | What it does |
| --- | --- | --- |
| `setup` | `uv sync` | Install dependencies |
| `migrate` | `uv run alembic upgrade head` | Create or upgrade the schema |
| `seed` | `uv run python -m home_search_api.ingest.seed` | Load the sample and demo datasets |
| `seed-sample` | `… seed --no-demo` | Load only `sample_listings.json` and remove demo rows |
| `build-db` | `uv run python -m home_search_api.ingest.build_db` | Migrate, then seed sample and demo data, in one step (the deploy-time build) |
| `dev` | `HS_ENABLE_DOCS=true uv run fastapi dev home_search_api/main.py --host 127.0.0.1` | Dev server with reload (localhost only, docs on) |
| `secret` | `python -c "import secrets; print(secrets.token_urlsafe(32))"` | Print a new 43-character API key |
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
| `HS_DATABASE_READ_ONLY` | `false` | Open the SQLite file read-only and immutable (no writes, no journal or lock files), for a read-only filesystem such as Vercel. The API refuses to start if the file is missing. The seed and migrations ignore it. |
| `HS_SAMPLE_PATH` | `../../data/sample_listings.json` | Official sample feed (read only, never modified) |
| `HS_DEMO_PATH` | `../../data/demo_listings.json` | Recent demo listings |
| `HS_API_KEYS` | *(none: required to serve)* | Comma-separated API keys, each 32+ characters. Several keys allow rotation. |
| `HS_ENABLE_DOCS` | `false` | Serve `/docs`, `/redoc` and `/openapi.json` |
| `HS_CORS_ORIGINS` | *(empty)* | Explicit browser origins allowed to call the API. `*` is rejected. |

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

### One-step build (deployments)

```bash
make build-db   # uv run python -m home_search_api.ingest.build_db: alembic upgrade head, then the full seed
```

It is idempotent and exits non-zero when the seed fails. On Vercel it runs as the build script (`[tool.vercel.scripts] build` in `pyproject.toml`): the database is created at deploy time, bundled with the API function, and served with `HS_DATABASE_READ_ONLY=true`. Demo dates are therefore relative to the deploy date. See the root README, "Deploy (Vercel)".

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

Ideas for improvement (address parsing, coordinate checks) are tracked in the repository's `assessment/TODO.md`.

## Layout

```
home_search_api/
  main.py             app factory: hardening, middleware, GET /health
  config.py           Settings (HS_ prefix)
  db.py               engine and session factory
  models.py           SQLAlchemy models (listings)
  api/
    routes.py         /v1 router (GET /v1/listings, GET /v1/cities)
    schemas.py        query model (extra=forbid) and camelCase response models
    security.py       X-API-Key check (router dependency)
    errors.py         error envelope and exception handlers
  search/
    core.py           filter, score, sort, paginate (pure)
    repo.py           canonical rows, alsoListedOn, city names
    service.py        domain checks + core -> response
  ingest/
    records.py        feed record validation and the plain ListingRecord type
    normalize.py      property_key (pure)
    merge.py          canonical choice per group (pure)
    loader.py         read and validate datasets, convert listedDaysAgo
    seed.py           the seed command
    build_db.py       migrate + seed in one step (deploy-time build)
alembic/versions/     migrations (Alembic is the source of truth for the schema)
tests/                pytest. Logic tests use their own fixtures; only test_demo_data.py reads the demo file.
```

## API

All responses are JSON. Every `/v1` endpoint needs the `X-API-Key` header and is read only (GET). The examples assume `KEY` holds a configured key, for example `KEY=$(grep ^HS_API_KEYS= .env | cut -d= -f2 | cut -d, -f1)`.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | none | `200 {"status": "ok"}` when the database answers. `503 {"status": "unavailable"}` otherwise. Nothing else is revealed. |
| GET | `/v1/listings` | `X-API-Key` | Search canonical listings |
| GET | `/v1/cities` | `X-API-Key` | Cities for the city filter |

### `GET /v1/listings`

```bash
curl -s -H "X-API-Key: $KEY" "http://127.0.0.1:8000/v1/listings?city=Vienna&targetBudget=500000&pageSize=3"
curl -s -H "X-API-Key: $KEY" "http://127.0.0.1:8000/v1/listings?near=22180&targetBudget=500000"
```

| Parameter | Type and range | Meaning |
| --- | --- | --- |
| `city` | string, at most 100 characters | Exact city, ignoring case and surrounding spaces. A city that no listing has gives `400 unknown_city`. |
| `minPrice`, `maxPrice` | integer, 0 to 100,000,000 | Inclusive price bounds. `minPrice > maxPrice` gives `400 invalid_price_range`. |
| `minBedrooms` | integer, 0 to 20 | At least this many bedrooms |
| `keyword` | string, at most 100 characters | Case-insensitive substring of the description, trimmed. Blank means no filter. `%` and `_` are literal. |
| `targetBudget` | integer, 1 to 100,000,000 | Turns on the budget part of the score (see [Relevance scoring](#relevance-scoring)). It must lie within `minPrice` and `maxPrice` when they are given, otherwise `400 target_budget_outside_range`. |
| `near` | string, at most 100 characters | A 5-digit zip code or a city (ignoring case and surrounding spaces). Turns on the location part of the score: closer homes rank higher, none are excluded. Blank means no location. A zip or city that no listing has gives `400 unknown_location`. |
| `sort` | `relevance` (default), `price_asc`, `price_desc`, `newest` | Sort order. Ties always follow the chain below. |
| `page` | integer, 1 or more (default 1) | A page past the end gives `400 page_out_of_range`. Page 1 of an empty result is a normal `200`. |
| `pageSize` | integer, 1 to 50 (default 6) | |

Any other parameter is rejected with `422 unknown_parameter` (this catches typos like `minprice`).

Response:

```json
{
  "items": [
    {
      "source": "MLS_A", "id": "A5", "address": "55 Elm Ct", "city": "Vienna", "state": "VA",
      "zip": "22180", "price": 470000, "bedrooms": 3, "bathrooms": 2.0, "sqft": 1300,
      "listedDate": "2026-09-04", "status": "active",
      "description": "Quiet cul-de-sac, walkable to Metro. No pets.",
      "score": 69.1, "budgetFit": 0.947, "budgetDelta": -0.06, "recency": 0.093,
      "proximity": null, "distanceMiles": null, "alsoListedOn": ["MLS_B"]
    }
  ],
  "page": 1, "pageSize": 3, "total": 1, "totalPages": 1, "sort": "relevance"
}
```

(This is the output with only the sample data seeded, `make seed-sample`, on 2026-12-16. The listing is 103 days old, so its recency is low. With the demo data, Vienna has more recent listings that rank higher.)

Only canonical listings appear (one per property; see [Duplicate merging](#duplicate-merging)), with every status included. `alsoListedOn` names the other feeds that list the same property. `budgetFit` and `budgetDelta` are `null` without `targetBudget`, and `proximity` and `distanceMiles` are `null` without `near`; the keys are always present. Coordinates are not returned.

### `GET /v1/cities`

```bash
curl -s -H "X-API-Key: $KEY" http://127.0.0.1:8000/v1/cities
# {"items":["Chantilly","Fairfax","Manassas","Reston","Springfield","Vienna"]}
```

These are the distinct cities of canonical listings, sorted. Spellings that differ only in case or spacing are merged, and the most common spelling is shown.

### Errors

Every error, including 404, 405 and 500, has the same shape:

```json
{"error": {"code": "invalid_parameter", "message": "pageSize: Input should be greater than or equal to 1.",
           "field": "pageSize", "details": [{"field": "pageSize", "code": "invalid_parameter", "message": "..."}]}}
```

| Status | Code | When |
| --- | --- | --- |
| 400 | `invalid_price_range` | `minPrice` > `maxPrice` |
| 400 | `target_budget_outside_range` | `targetBudget` is below `minPrice` or above `maxPrice` (only the bounds that are given) |
| 400 | `unknown_city` | `city` matches no listing |
| 400 | `unknown_location` | `near` matches no listing's zip or city |
| 400 | `page_out_of_range` | `page` is past the last page |
| 401 | `unauthorized` | Missing or wrong `X-API-Key`. Both cases get the same body. |
| 404 | `not_found` | Unknown path |
| 405 | `method_not_allowed` | Any method other than GET on `/v1` |
| 422 | `invalid_parameter` | Wrong type or out of range. `details` lists every bad field. |
| 422 | `unknown_parameter` | Parameter not in the table above |
| 500 | `internal_error` | Unexpected failure. The body is generic; details go to the server log with a request id. |

422 means "this parameter is malformed". 400 means "the parameters are well-formed but the request can't be satisfied". The 400 checks run in a fixed order (price range, then target budget, then city, then location, then page), so the error is predictable. An unknown city returns 400 rather than an empty list, so a typo is never mistaken for "no homes". A known city where nothing matches the other filters returns `200` with an empty list.

## Relevance scoring

```
recency     = 0.5 ^ (ageDays / 30)              ageDays = today (UTC) - listedDate, at least 0
budgetDelta = (price - targetBudget) / targetBudget          signed: -0.1 is 10% under, 0.12 is 12% over
budgetFit   = 1                                 when -3% <= budgetDelta <= 0   (the band)
            = max(0, 1 - budgetDelta / 0.30)    over the target: 0 at 30% over
            = max(0, 1 - (|budgetDelta| - 0.03) / 0.57)   under the band: 0 at 60% under
anchor      = mean latitude and longitude of all listings in the `near` zip or city
proximity   = 0.5 ^ (distanceMiles / 5)         distanceMiles = great-circle distance to the anchor

score = 100 * (weighted sum of the active signals)
```

| Active signals | budgetFit | proximity | recency |
| --- | --- | --- | --- |
| none | – | – | 1.0 |
| `targetBudget` | 0.7 | – | 0.3 |
| `near` | – | 0.7 | 0.3 |
| `targetBudget` + `near` | 0.5 | 0.3 | 0.2 |

The constants (`BUDGET_BAND_PERCENT`, `OVER_TOLERANCE`, `UNDER_TOLERANCE`, `PROXIMITY_HALF_DISTANCE_MILES`, `WEIGHTS`, `HALF_LIFE_DAYS`) are named at the top of `search/core.py`.

Budget fit for a 500,000 target:

| price | budgetDelta | budgetFit |
| --- | --- | --- |
| 485,000 to 500,000 | -0.03 to 0 | 1.0 |
| 450,000 | -0.1 | 0.877 |
| 400,000 | -0.2 | 0.702 |
| 200,000 or less | -0.6 or less | 0 |
| 550,000 | 0.1 | 0.667 |
| 600,000 | 0.2 | 0.333 |
| 650,000 or more | 0.3 or more | 0 |

Worked example (today is 2026-12-16, `targetBudget` is 500,000, no `near`):

| Listing | price | listed | budgetFit | recency | score |
| --- | --- | --- | --- | --- | --- |
| A | 450,000 | 2026-12-16 | 1 - (0.10 - 0.03) / 0.57 = 0.877 | 0.5^0 = 1.0 | 100 * (0.614 + 0.30) = **91.4** |
| B | 500,000 | 2026-11-16 | 1.0 | 0.5^(30/30) = 0.5 | 100 * (0.70 + 0.15) = **85.0** |
| C | 560,000 | 2026-12-16 | 1 - 0.12 / 0.30 = 0.6 | 1.0 | 100 * (0.42 + 0.30) = **72.0** |
| D | 1,000,000 | 2026-12-16 | 0 (clamped) | 1.0 | **30.0** |

The design choices behind it (decisions D2, D3 and D9 in the repository's `assessment/TODO.md`):
- **Budget fit is the main signal.** A buyer's budget is a hard constraint, while freshness is a preference.
- **Going over the target costs twice as much as going under it.** A buyer can usually afford a cheaper home but maybe not a dearer one. The fit reaches 0 at 30% over and 60% under. The old symmetric curve reached 0 only at ±100%, which kept homes 20% over budget near the top.
- **A small band under the target is a perfect fit.** Buyers don't see 485,000 and 500,000 as different on a 500,000 budget. The band check uses integers, so a price exactly 3% under is always inside it. The under-target slope starts at the band's edge, so the curve has no jump.
- **The fit never goes negative.** Every price beyond a tolerance gets fit 0, so a far-off price can't push a score below its other parts. Those listings tie on budget and are ordered by recency (and proximity), then the tiebreak chain.
- **`budgetDelta` says which way the price misses.** The card shows it as "12% over target" or "5% under target".
- **Recency halves every 30 days.** New listings rise to the top, and older ones fade smoothly rather than dropping off at a cutoff. A listing dated in the future counts as listed today.
- **Measured from today, at request time.** Scores reflect real freshness, so they change from day to day. That's why the demo dataset uses relative dates, and why tests freeze "today". The official sample listings (August and September 2026) score low on recency now. That's expected: they're months old. The recency weight is deliberately not raised to make up for it.
- **Location ranks, it doesn't filter.** `near` takes a zip or a city and gives each listing a proximity that halves every 5 miles. In this data, cities are 5 to 16 miles apart and every listing is within about 3 miles of its city's center, so a home in the same city scores about 0.65 to 1.0, the next city over about 0.5, and the far side of the area 0.1 to 0.2. To restrict results to one city, use `city`; the two combine.
- **The anchor comes from our own listings.** It's the mean coordinates of all canonical listings in that zip or city, whatever the other filters are, so it doesn't move when you change the price or bedroom filters. No outside geo data is needed. The trade-offs: a zip with a single listing puts the anchor on that home (0.0 mi), the anchor shifts slightly when the data is reseeded, and a place with no listings can't be used as an anchor.
- **Without a target budget or a location, those parts drop out.** Their fields are `null`, and the weights table picks the row for the signals that remain.
- **Rounding.** `score` has one decimal place, `distanceMiles` one, and `budgetFit`, `budgetDelta`, `proximity` and `recency` three. The score is computed from the unrounded parts. Sorting uses the rounded score, so two cards that show the same score are ordered by the visible tiebreaks rather than by invisible float differences.

**Tiebreak chain.** Every sort ends in the same deterministic chain, so repeated requests and pages never reshuffle:

| sort | keys, in order |
| --- | --- |
| `relevance` | score desc, listedDate desc, price asc, (source, id) asc |
| `price_asc` | price asc, score desc, listedDate desc, (source, id) asc |
| `price_desc` | price desc, score desc, listedDate desc, (source, id) asc |
| `newest` | listedDate desc, score desc, price asc, (source, id) asc |

On an equal score, the newer listing comes first, then the cheaper one, then `(source, id)` as a stable final key.

### Trade-off: filtering in memory

Each request loads all canonical rows and runs filter, score, sort and paginate in Python (`search/core.py`). That keeps one readable, unit-tested implementation of the rules (edge cases such as ties and inclusive bounds are plain function tests), and it is fast for hundreds to a few thousand listings. It is O(n) per request, though. The scaling path is to push the filters into SQL `WHERE` clauses (indexes on `is_canonical` and `city` already exist), score only the reduced set in Python, and later precompute or cache.

## Security

The intended deployment: the **browser never calls this API**. The Next.js server calls it on the browser's behalf and holds the key in a server-only environment variable. So:

- **API key on every `/v1` route.** A router-level dependency compares `X-API-Key` against every configured key with `hmac.compare_digest`, without stopping at the first match. New routes under `/v1` are protected by default. A missing key and a wrong key get the same 401 with `WWW-Authenticate: ApiKey`.
- **Strong configuration or no start.** The app refuses to start when `HS_API_KEYS` is empty, when any key is shorter than 32 characters, or when `HS_CORS_ORIGINS` contains `*`. The error names the setting, never the value. Keys are `SecretStr`, so they never appear in reprs or logs. The seed and migrations don't need a key.
- **Rotation.** Put the new key next to the old one (`HS_API_KEYS=new,old`), move clients to the new key, then remove the old one.
- **Generating keys.** `make secret` prints `secrets.token_urlsafe(32)` (43 characters). `.env` is gitignored, and `.env.example` holds placeholders only.
- **Minimal public surface.** `/health` returns only the status. `/docs`, `/redoc` and `/openapi.json` return 404 unless `HS_ENABLE_DOCS=true` (`make dev` turns this on locally).
- **No CORS by default.** No CORS headers are sent unless explicit origins are configured, and then only for GET without credentials.
- **No leaks.** Unexpected errors return a generic 500. `/v1` responses carry `Cache-Control: no-store`, and every response carries `X-Content-Type-Options: nosniff`. The request log records method, path, status, duration and request id, never headers or query values. Tests assert that the key never appears in logs or responses.
- **Read only and local.** Only GET exists on `/v1` (anything else gets 405). The dev server binds to `127.0.0.1`. Input sizes are bounded (city and keyword at most 100 characters, page size at most 50).

Out of scope for now (tracked in the repository's `assessment/TODO.md`): user accounts or login, rate limiting, per-client scoped keys, and request signing. A shared static key authenticates *the frontend server*, not users.

## Notes

- SQLite is used for a single-user local demo. WAL mode and connection pooling aren't needed at this scale.
- The dev server binds to `127.0.0.1` only.
