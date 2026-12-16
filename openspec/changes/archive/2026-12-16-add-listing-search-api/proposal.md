# Proposal: add-listing-search-api

Step 2 of 3 for Phase 1 (traditional search, end to end). It depends on `add-listing-data`.

1. `add-listing-data`: data model, ingest, duplicate merging, seed.
2. **add-listing-search-api** (this change): search, relevance scoring, validation, API-key security.
3. `add-search-ui`: Next.js UI, server-side API proxy, Phase 2 Search Assistant preview, README.

## Why

`APP.md` asks for real search logic over the listings: filters, a relevance ranking based on target budget and recency, pagination, and deliberate handling of invalid input. The UI in step 3 needs a stable, typed contract to build against. The API must also not be open to anyone who can reach it: the agreed security model (`TODO.md` D5) is a server-held API key that only the Next.js server knows.

## What Changes

- `GET /v1/listings` searches canonical listings:
  - Filters: `city`, `minPrice`, `maxPrice`, `minBedrooms`, `keyword`.
  - `targetBudget` affects scoring.
  - `sort`: `relevance`, `price_asc`, `price_desc` or `newest`.
  - `page` and `pageSize` (default 6, maximum 50).
  - Returns page metadata, and per listing: score, `budgetFit`, `recency` and `alsoListedOn`.
- `GET /v1/cities` lists the selectable cities (from canonical listings).
- Relevance scoring as decided in D2/D3:
  - `score = 100 * (0.7 * budgetFit + 0.3 * recency)`, or `100 * recency` without a target budget.
  - Recency is measured from the current UTC date with a 30-day half-life.
  - Deterministic tiebreaks.
- Validation with one consistent error body, `{ "error": { "code", "message", "field", "details" } }`:
  - 422 for malformed, out-of-range or unknown parameters.
  - 400 for requests that are valid on their own but can't be satisfied (`minPrice > maxPrice`, unknown city, page past the end).
- **Security:**
  - API-key authentication on every `/v1` endpoint through the `X-API-Key` header, compared in constant time. Multiple keys are supported for rotation.
  - The backend refuses to start without a strong key (32 characters or more).
  - `/health` stays public and reveals nothing sensitive.
  - OpenAPI docs are off unless explicitly enabled.
  - No CORS by default, because the browser never calls the backend directly.
  - Unexpected errors return a generic 500 with no internal details.
  - Keys are never logged.
  - Input length and size limits, and SQL wildcard escaping for keywords.
  - The dev server binds to localhost.
- `make secret` generates a key. `.env.example` documents the variables.
- `CLAUDE.md` architecture guidance is updated for the server-side-proxy model (no browser-to-FastAPI calls, no public API URL or CORS).

## Capabilities

### New Capabilities
- `listing-search`: searching canonical listings: filters, relevance scoring, sorting, pagination, the city list, input validation and the error response format.
- `api-access-control`: how clients authenticate to the backend API and which hardening rules apply to it (API keys, public versus protected endpoints, docs exposure, CORS, error disclosure).

### Modified Capabilities
<!-- none: listing-ingestion behaviour is unchanged -->

## Impact

- New code: `app/backend/home_search_api/search/` (pure core and query), `app/backend/home_search_api/api/` (routes, schemas, errors, security), and tests.
- Settings: `HS_API_KEYS`, `HS_ENABLE_DOCS`, `HS_CORS_ORIGINS`.
- No new runtime dependencies (FastAPI, Pydantic and stdlib `hmac`/`secrets` cover it).
- Docs: `app/backend/README.md` (API reference, scoring explanation, security notes) and `CLAUDE.md`. The API reference is the contract the frontend (and a future split-out frontend repo) builds against.
- Out of scope: rate limiting and user authentication (both recorded in `TODO.md` ideas), the frontend (step 3), and anything for the Search Assistant (Phase 2).
- Accepted defaults from `TODO.md` that this change relies on: 2–8, 11, 12, 13. See design.md.
