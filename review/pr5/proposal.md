# 📝 PR #5 Proposal

**Score:** 91/100

## Action: ✅ MERGE
Safe to merge. Address the improvements below in a follow-up if desired.

---

## 🔎 Findings

### 1. The request path goes into logs unescaped, so a caller can forge log lines
**Finding:** Three log calls write `request.url.path` without escaping it:
- the access log in `request_context` (`app/backend/home_search_api/main.py`)
- the `"unhandled error ..."` log in `_unexpected_error` (`app/backend/home_search_api/api/errors.py`)
- the `"rejected request ..."` warning in `require_api_key` (`app/backend/home_search_api/api/security.py`)

Starlette percent-decodes `scope["path"]` before these calls see it. A request such as `GET /v1/x%E2%80%A8GET%20/v1/listings%20200%201.0ms%20request_id=deadbeef` therefore writes a Unicode line separator into the log, followed by a fake access line. Escapes like `%1B[...` (ANSI codes) and `%0B`, `%0C` and `%C2%85` also pass through. Python's `urlsplit` removes a decoded `\n` or `\r`, but it leaves these other characters, and many log viewers treat them as line breaks. The `security.py` warning can be triggered without a key, so anyone can do this. The path length is also unbounded.

**Proposal:** Fix

Add one helper that logs the raw path as received, still percent-encoded, with any remaining non-printable characters escaped and the length capped. Use it in all three log calls.

```python
# home_search_api/api/logging_utils.py (or in errors.py)
from fastapi import Request

MAX_LOGGED_PATH = 200

def loggable_path(request: Request) -> str:
    """The path as received (still percent-encoded), with control characters escaped and the length capped."""
    raw = request.scope.get("raw_path")
    path = raw.decode("latin-1") if raw else request.url.path
    # unicode_escape turns \n, \x1b, \u2028, ... into visible escapes
    safe = path.encode("unicode_escape").decode("ascii")
    return safe if len(safe) <= MAX_LOGGED_PATH else safe[:MAX_LOGGED_PATH] + "..."
```

```python
# main.py
access_logger.info("%s %s %s %.1fms request_id=%s",
                   request.method, loggable_path(request), status, ..., request.state.request_id)
```

Make the same change in `errors._unexpected_error` and `security.require_api_key`. Add a test that sends paths containing `%E2%80%A8`, `%1B%5B31m` and `%0B`, then asserts that every captured record from `home_search_api.access` and `home_search_api.security` has no character for which `str.isprintable()` is false, and that `"\n".join(...).splitlines()` gives one line per record.

---

### 2. Callers without a key can find out which `/v1` routes and methods exist
**Finding:** `require_api_key` is a dependency of the `/v1` router (`api/routes.py`: `APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])`). FastAPI only runs router dependencies after a route has matched. As a result, a request without a key gets:
- `401` for `GET /v1/listings`
- `404 not_found` for `GET /v1/anything-else`
- `405 method_not_allowed` with `Allow: GET` for `POST /v1/listings`

Comparing these answers shows which paths and methods exist. This contradicts the README and CLAUDE.md, which say every `/v1` path is key-protected. The existing tests don't catch it: `test_not_found_and_method_not_allowed_use_the_envelope` and `test_write_methods_are_rejected_with_405` both send a valid key.

**Proposal:** Fix

Check the key for every `/v1` path before routing, in the existing `request_context` middleware in `main.py`. Keep the router dependency as a second layer.

Inside middleware the response has to be returned directly. A raised `ApiError` would not reach the exception handlers, because `ExceptionMiddleware` sits inside user middleware.

```python
# api/security.py
def is_protected(path: str) -> bool:
    return path == "/v1" or path.startswith("/v1/")

def unauthorized_response(request: Request) -> JSONResponse:
    logger.warning("rejected request: missing or invalid API key path=%s request_id=%s",
                   loggable_path(request), getattr(request.state, "request_id", "-"))
    return error_response(401, "unauthorized", "A valid API key is required.",
                          headers={"WWW-Authenticate": "ApiKey"})
```

```python
# main.py, inside request_context, right after request_id is assigned
if is_protected(request.url.path) and not is_valid_key(
    request.headers.get(API_KEY_HEADER), settings
):
    response = unauthorized_response(request)
    status = 401
else:
    response = await call_next(request)
    status = response.status_code
```

The `try/finally` for the access log and the header code after it stay as they are. Also replace `request.url.path.startswith("/v1")` in the `no-store` check with `is_protected(...)`, so a path like `/v1abc` no longer gets `/v1` treatment.

CORS preflight keeps working: `CORSMiddleware` is added later, so it runs outside this middleware and answers preflight requests first.

Add these tests to `tests/test_security.py`:
- without a key, `GET /v1/nope`, `POST /v1/listings` and `GET /v1` each return 401 with a body identical to the missing-key 401
- with a key, they still return 404 and 405

In the README errors table, note that 404 and 405 on `/v1` are only returned after authentication.

---

### 3. The search service depends on the API layer
**Finding:** `app/backend/home_search_api/search/service.py` imports `ApiError` from `home_search_api.api.errors`. It also imports `ListingOut`, `ListingQuery` and `ListingsPage` from `home_search_api.api.schemas`. So the domain layer raises HTTP-shaped errors (status codes 400) and builds transport DTOs. The import direction is backwards: `api` should depend on `search`, not the other way round. This also goes against the CLAUDE.md rule that routes "map domain errors to 4xx responses". As it stands, the service can't be reused outside HTTP (a CLI or the Phase 2 assistant) or tested without importing FastAPI.

**Proposal:** Improvement

- **Errors:** Move them into the search package as plain domain exceptions, and let the API layer map them to HTTP.

  ```python
  # search/errors.py
  class SearchError(Exception):
      def __init__(self, code: str, message: str, field: str | None = None) -> None:
          super().__init__(message)
          self.code, self.message, self.field = code, message, field
  ```

  ```python
  # api/errors.py
  async def _search_error(_: Request, exc: Exception) -> JSONResponse:
      assert isinstance(exc, SearchError)
      return error_response(400, exc.code, exc.message, exc.field)
  # install_error_handlers: app.add_exception_handler(SearchError, _search_error)
  ```

- **Inputs and outputs:** Have `service.search_listings` take a search-layer dataclass, either a `SearchParams` holding `SearchCriteria` plus `target_budget`, `sort`, `page` and `page_size`, or the existing `SearchCriteria` plus those arguments. Have it return a domain result such as `core.Page[core.Scored]` plus the `also_listed_on` map. Move `_listing_out` and the `ListingsPage` assembly into `api/routes.py` or a small `api/mapping.py`.
- **Check:** Afterwards, `grep -r "home_search_api.api" home_search_api/search` should find nothing. A ruff `flake8-tidy-imports` banned-module rule can enforce that.

---

### 4. Every request loads all listings into memory
**Finding:** `search/repo.py::load_canonical` loads every canonical row as a full ORM object, plus all non-canonical `(property_key, source)` pairs, on every call.
- `GET /v1/listings` runs it even when the filters match a handful of rows, and even before the `unknown_city` check.
- `GET /v1/cities` runs the same full load just to read one column.

The README already documents this as a trade-off. Still, the cost is O(n) work and memory per request on endpoints anyone with the key can call in a loop. The cities endpoint pays for it with no benefit.

**Proposal:** Improvement

Keep `search/core.py` as the single source of truth for the rules, and only narrow what the repo returns:

1. **`/v1/cities`:** Query only the column: `session.scalars(select(Listing.city).where(Listing.is_canonical))`. Change `city_names` to accept `Iterable[str]`.
2. **SQL pre-filter for `/v1/listings`:** Add `WHERE` clauses for `min_price`, `max_price` and `min_bedrooms`, which can use the existing indexes. Still run `core.filter_listings` on the result, so the Python rules stay authoritative and the SQL only has to return a superset. Keep the city and keyword checks in Python unless `norm_city` can be reproduced exactly in SQL.
3. **`unknown_city` check:** Run it against the city list from step 1, not against the full records.
4. **`alsoListedOn`:** Compute it only for the items on the returned page, after pagination, with `WHERE property_key IN (...)`, not for the whole table.
5. **Later, if traffic grows:** Cache the canonical snapshot keyed on a data version that `seed.py` bumps. Note in the README's "Trade-off" section which of these steps are done.
