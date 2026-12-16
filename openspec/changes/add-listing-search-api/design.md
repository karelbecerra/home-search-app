# Design: add-listing-search-api

## Context

This builds on `add-listing-data`: a `listings` table with `is_canonical`, `property_key` and `is_demo`, the `app/backend/home_search_api` package layout (and the split-readiness rules in `add-listing-data` design D-0), `HS_`-prefixed settings, and pure core modules tested without a database. The decisions it implements are `TODO.md` D1–D5 plus the accepted defaults 2–8, 11, 12 and 13. The specs define the externally visible contract. This document covers how to build it.

```
browser --> Next.js server (step 3, holds the key) --X-API-Key--> FastAPI /v1/*
                                                                     |
                     route (Pydantic query model, extra=forbid) -----+
                        |  422 invalid_parameter / unknown_parameter
                        v
                     search service
                        |  1. load canonical rows (repo)
                        |  2. city check  -> 400 unknown_city
                        |  3. core: filter -> score(now) -> sort -> paginate
                        |                                  -> 400 page_out_of_range
                        v
                     response schemas (camelCase JSON)
```

## Goals / Non-Goals

**Goals:**
- One source of truth for search semantics: pure Python functions that unit tests can call directly, without a database or HTTP.
- An API contract that is clear, typed and stable for step 3 (camelCase JSON, versioned under `/v1`).
- A small but real security baseline: authentication by server-held key, a minimal public surface, safe defaults, and no information leaks.

**Non-Goals:**
- User accounts or login, rate limiting, and request signing (recorded as ideas in `TODO.md`).
- Pushing filters and scoring down into SQL (a scaling path; see Risks).
- Any frontend work, and anything for the Search Assistant.

## Decisions

### D-1. Filter, score, sort and paginate in a pure Python core
`home_search_api/search/core.py` works on plain `ListingRecord` dataclasses:

- `filter_listings(records, criteria) -> list`
- `score(record, target_budget, today) -> Scored`
- `sort_scored(items, sort) -> list`
- `paginate(items, page, page_size) -> Page`

The repository (`home_search_api/search/repo.py`) loads every canonical row, together with an `alsoListedOn` map computed from `property_key` groups, in two simple queries.

**Why:** this gives one implementation of the semantics. The edge cases `APP.md` asks for (ties, boundaries, invalid values) become plain unit tests, and the scoring is easy to read in the README.

**Alternative:** SQL `WHERE` plus a SQL scoring expression. That scales better, but it splits the logic across two places, and SQLite date math and the floating-point half-life make the tests harder to read. Rejected for this size of data; documented as the scaling path.

### D-2. Validating the request
- A Pydantic model for query parameters (`Annotated[..., Query()]` fields with aliases such as `minPrice`, `extra="forbid"`) enforces types and ranges. A custom handler for `RequestValidationError` maps errors to 422:
  - unexpected parameters become `unknown_parameter`
  - everything else becomes `invalid_parameter`
  - `details` gets one entry per field error, and `field` holds the first one
- Checks that involve several fields or the data run in the service, in a fixed order so the error is predictable: `invalid_price_range`, then `unknown_city`, then `page_out_of_range`. They raise a domain `ApiError(status, code, message, field)`.
- Keyword and city are trimmed, and a blank string counts as absent. Keyword matching is `keyword.casefold() in description.casefold()`. Because matching happens in Python, `%` and `_` are literal by construction. The SQL-escaping requirement only applies if filtering ever moves into SQL, and a regression test guards it.

### D-3. Scoring and time
- `today` is injected: the route passes `datetime.now(UTC).date()` through a dependency that tests override.
- `HALF_LIFE_DAYS = 30`, `BUDGET_WEIGHT = 0.7` and `RECENCY_WEIGHT = 0.3` are named constants in `core.py`.
- `budgetFit` and `recency` are returned rounded to 3 decimals, `score` to 1 decimal. Sorting uses the **rounded** score, so two cards showing the same score are ordered by the visible tiebreak chain rather than by invisible float differences.

### D-4. Sort chains
| sort | keys |
| --- | --- |
| relevance | -score, -listedDate, price, (source, id) |
| price_asc | price, -score, -listedDate, (source, id) |
| price_desc | -price, -score, -listedDate, (source, id) |
| newest | -listedDate, -score, price, (source, id) |

This is implemented as a tuple key with a single `sorted()` call.

### D-5. Response shape
`GET /v1/listings` returns `{ items: Listing[], page, pageSize, total, totalPages, sort }`. Each `Listing` is camelCase and includes `budgetFit: number | null`, `recency: number`, `score: number` and `alsoListedOn: string[]`. Latitude and longitude are omitted because the UI doesn't need them. `GET /v1/cities` returns `{ items: string[] }`; the display name is the most common raw spelling for that normalized city, with ties going to the spelling that sorts first. Pydantic response models drive the OpenAPI schema, which step 3 mirrors in TypeScript.

### D-6. Security design (`home_search_api/api/security.py`, `home_search_api/config.py`)
- **Key transport:** the `X-API-Key` header, checked by a router-level dependency on the `/v1` router, so every endpoint added later is protected by default. `/health` lives outside that router.
- **Comparison:** `hmac.compare_digest` against **every** configured key, without stopping early, which avoids timing differences between keys. A missing header and a wrong key produce the same 401 body and a `WWW-Authenticate: ApiKey` header.
- **Configuration:** `HS_API_KEYS` is a comma-separated list (for rotation). A settings validator rejects an empty list, keys shorter than 32 characters, and `HS_CORS_ORIGINS` containing `*`. It names the setting in the error, never the value. Settings use `SecretStr`, so values don't appear in a repr or in logs.
- **Key generation:** `make secret` runs `secrets.token_urlsafe(32)`, giving 43 characters. `.env.example` has placeholders only, and `.env` stays gitignored. Tests set keys through settings overrides, never through committed values.
- **Docs:** `docs_url`, `redoc_url` and `openapi_url` are `None` unless `HS_ENABLE_DOCS=true`. The `make dev-backend` target enables them locally.
- **CORS:** no middleware unless `HS_CORS_ORIGINS` is set, and then only an explicit list with GET only and no credentials. The intended deployment (step 3) never needs it.
- **Errors:** exception handlers turn `HTTPException` (404, 405), `ApiError`, `RequestValidationError` and any other `Exception` into the error envelope. Unexpected exceptions are logged with a request id and return a generic 500.
- **Logging:** a request log line records method, path, status and duration, but never headers or query values for `X-API-Key`. A test captures log output and asserts the key isn't in it.
- **Response headers:** `X-Content-Type-Options: nosniff` and `Cache-Control: no-store` on `/v1` responses.
- **Binding:** `make dev-backend` binds to `127.0.0.1`.

**Alternatives considered:**
- *Bearer JWT:* there are no users or claims to carry, so it adds key-management complexity for no gain.
- *mTLS:* overkill for local and dev.
- *Public `NEXT_PUBLIC_` token:* visible to every visitor, so it provides no security.

### D-7. Testing approach
- Core unit tests:
  - each filter
  - inclusive price bounds
  - keyword case and wildcard handling
  - the score formula with the spec's worked examples (93.0 and 50.0)
  - future dates
  - every sort chain and an exact tie
  - pagination: last partial page, page past the end, empty first page
- API tests (`TestClient` on a temporary seeded database, with "today" fixed):
  - all status codes and error codes from the specs
  - error-envelope shape, including multi-field `details`
  - `alsoListedOn`
  - the cities list
- Security tests:
  - 401 for a missing or wrong key, and identical bodies for both
  - both rotation keys accepted
  - startup refused for missing, weak or wildcard settings
  - `/health` public and minimal
  - docs 404 by default
  - no CORS header for a foreign origin
  - 500 body without details (using an injected failing dependency)
  - key absent from logs
  - POST returns 405

## Risks / Trade-offs

- [Loading every canonical row on each request is O(n) in memory and CPU] → Fine for hundreds or a few thousand rows. The scaling path is to push filters into SQL `WHERE` and keep scoring in Python on the reduced set, then precompute or index as needed. Documented in the README.
- [A shared static key can leak (logs, a committed `.env`)] → Rotation through multiple keys, key-free logging, `.env` gitignored, startup checks for key strength. Real user auth is out of scope.
- [Scores change daily (D2)] → Intended. Tests freeze "today", and the README explains it.
- [Rejecting unknown parameters can break a client that sends extra ones] → It's deliberate: it surfaces typos such as `minprice`. The only client is our own proxy in step 3, which sends only allowed parameters.
- [Unknown city returns 400 while other no-match cases return 200 and an empty list] → Deliberate and documented (`TODO.md` 4). The UI's city dropdown comes from `/v1/cities`, so users won't normally hit it.

## Migration Plan

No schema change. Deploy by setting `HS_API_KEYS` in `app/backend/.env` (generated with `make secret`); without it, startup fails by design. Rollback: revert the change. The data from step 1 is unaffected.
