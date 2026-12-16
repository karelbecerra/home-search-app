# Tasks

Prerequisite: `add-listing-data` is applied (schema, seed and `/health` exist).

## 1. Security configuration

- [ ] 1.1 Extend `home_search_api/config.py` with `HS_API_KEYS` (comma-separated, `SecretStr`), `HS_ENABLE_DOCS` (default false) and `HS_CORS_ORIGINS` (default empty). Validators reject an empty key list, keys under 32 characters and a `*` origin, naming the setting but never the value. Add tests for each rejection, including an assertion that the key value is absent from the error text. Verify that `uv run pytest tests/test_config.py` passes.
- [ ] 1.2 Add a `secret` target to `app/backend/Makefile` (prints `secrets.token_urlsafe(32)`), delegated by a root `make secret`, and update `app/backend/.env.example` with placeholders for the new settings. Verify that `make secret` prints a 43-character key and that the backend starts with it in `app/backend/.env`.

## 2. Error envelope and app hardening

- [ ] 2.1 Implement `home_search_api/api/errors.py`: the `ApiError` exception and handlers for `ApiError`, `RequestValidationError` (`unknown_parameter` / `invalid_parameter`, with `details`), `HTTPException` (404/405) and unexpected `Exception` (generic 500, logged with a request id). Add tests for the envelope shape, multi-field `details`, and a 500 without internal text (using an injected failing route). Verify that `uv run pytest tests/test_errors.py` passes.
- [ ] 2.2 Update the app factory: disable docs and OpenAPI unless `HS_ENABLE_DOCS` is set, add CORS middleware only for explicit origins, add `nosniff` and `no-store` headers on `/v1`, and add request logging that never includes headers. Add tests: docs return 404 by default and 200 when enabled, no `Access-Control-Allow-Origin` for a foreign origin, and `/health` is exactly `{"status": "ok"}` without a key. Verify that `uv run pytest tests/test_app_hardening.py` passes.

## 3. API-key authentication

- [ ] 3.1 Implement `home_search_api/api/security.py`: a router dependency that compares `X-API-Key` against every configured key with `hmac.compare_digest`, and returns 401 `unauthorized` with `WWW-Authenticate: ApiKey`. Mount it on a `/v1` router. Add tests: a missing key and a wrong key give identical 401 bodies, both rotation keys are accepted, POST with a valid key gives 405, and captured logs never contain the key. Verify that `uv run pytest tests/test_security.py` passes.

## 4. Search core (pure)

- [ ] 4.1 Implement `home_search_api/search/core.py` with `filter_listings` (city case-insensitive, inclusive price bounds, minimum bedrooms, trimmed case-insensitive keyword with literal wildcards). Add unit tests for each filter, the bounds, a blank keyword and the keyword "%". Verify that `uv run pytest tests/test_core_filter.py` passes.
- [ ] 4.2 Implement `score` (named constants for half-life 30 days and weights 0.7/0.3, injected `today`, rounding as in design D-3). Add tests for the spec examples (93.0 and 50.0), budget fit clamped to 0, a future date giving recency 1.0, and `budgetFit` null without a target. Verify that `uv run pytest tests/test_core_score.py` passes.
- [ ] 4.3 Implement `sort_scored` (the four chains in design D-4) and `paginate`. Add tests for every sort, an exact score tie, the last partial page (14 items at a page size of 6 gives 2 on page 3), and an empty result giving `totalPages` 0. Verify that `uv run pytest tests/test_core_sort_page.py` passes.

## 5. Search API

- [ ] 5.1 Implement `home_search_api/search/repo.py`: load canonical rows plus the `alsoListedOn` map, and the city list (display spelling as in design D-5). Add repository tests on the seeded sample: 8 records, A1 `alsoListedOn` is ["MLS_B"], and 6 cities. Verify that `uv run pytest tests/test_repo.py` passes.
- [ ] 5.2 Implement the search service and the `GET /v1/listings` and `GET /v1/cities` routes: Pydantic query model (`extra=forbid`, camelCase aliases, ranges from the spec), domain checks in the order `invalid_price_range`, `unknown_city`, `page_out_of_range`, and the camelCase response models. Verify with `uv run pytest tests/test_api_search.py` covering every listing-search spec scenario, with "today" fixed.
- [ ] 5.3 Verify the API manually: run `make dev-backend` and use curl with and without the key. Confirm a 401 without the key, a ranked page with it, a 400 for `minPrice=600000&maxPrice=400000`, and a 422 for `pageSize=0`.

## 6. Documentation

- [ ] 6.1 Extend `app/backend/README.md` (the root README only links to it):
  - API reference: endpoints, parameters, response and error codes
  - the scoring formula with a worked example, and the reasons for measuring recency from today and for the tiebreak chain
  - security notes: API-key model, rotation, `make secret`, docs and CORS defaults, what is out of scope (user auth, rate limiting)
  - the trade-off of filtering in memory
  Verify that the README curl examples work against a running backend.
- [ ] 6.2 Update the `CLAUDE.md` architecture section for the server-side proxy model: the browser never calls FastAPI, the key lives only on the Next.js server (no `NEXT_PUBLIC_` API URL or key), CORS is off by default, and the real search module paths and commands. Verify that the commands listed in `CLAUDE.md` run as written.

## 7. Integration check

- [ ] 7.1 Run `make lint-backend test-backend` (ruff, mypy, pytest) and confirm everything passes. Then run a full seed, start the backend with a generated key, and confirm that `/v1/listings?targetBudget=500000` returns demo listings with visibly higher recency than the sample listings.
