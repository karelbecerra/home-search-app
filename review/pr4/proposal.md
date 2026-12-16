# 📝 PR #4 Proposal

**Score:** 90/100

## Action: ✅ MERGE
Safe to merge. Address the improvements below in a follow-up if desired.

---

## 🔎 Findings

### 1. Reseeding keeps rows that were removed from the source files
**Finding:** In `app/backend/home_search_api/ingest/seed.py`, `apply_seed()` only inserts and updates rows. The only deletion is `delete(Listing).where(Listing.is_demo)`, and it runs only with `--no-demo`. If a record is removed from `sample_listings.json`, or from `data/demo_listings.json` during a full seed, its row stays in the database. `recompute_canonical()` still includes that row. Because it can win on `listed_date`, a delisted record can stay canonical and hide the current record from the other feed. The README says the seed is idempotent and that files are the source of truth, but the database stops matching the files.

**Proposal:** Fix

Make the seed a full sync: delete every stored row whose `(source, source_id)` is not in the validated input. This rule also covers `--no-demo`, because demo records are then absent from the input, so the special case for demo rows can go.

```python
# seed.py — apply_seed(), replacing the `if remove_demo:` block
incoming = {record.identity for record in records}
stale = [row for key, row in existing.items() if key not in incoming]
for row in stale:
    session.delete(row)
removed = len(stale)
removed_demo = sum(row.is_demo for row in stale)

session.flush()          # deletes are applied before recompute_canonical selects rows
recompute_canonical(session)
```

- Drop the `remove_demo` parameter, or keep it only for the summary, and add a `removed` count to `SeedSummary`. Change its message to something like `"… 0 removed (0 demo)."`.
- Update the "Seeding" steps in `app/backend/README.md` and design D-5: "rows not present in the input files are deleted".
- Add tests in `tests/test_seed.py`:
  - Seed the sample, then reseed without A4. A4 is gone and 7 rows are canonical.
  - Seed the sample, then reseed without A1. B7 becomes canonical for that property.
  - `test_no_demo_after_full_seed_removes_demo_rows` still passes unchanged.

---

### 2. `bathrooms` accepts `Infinity`
**Finding:** In `app/backend/home_search_api/ingest/records.py`, `_FeedFields.bathrooms` is declared as `float = Field(ge=0)`. Python's `json.loads` (used in `loader._read_array`) parses the bare tokens `Infinity`, `-Infinity` and `NaN`. Pydantic allows `inf` by default, and `inf >= 0` is true, so `"bathrooms": Infinity` passes validation. It also passes the database check `ck_listings_bathrooms_non_negative`, so it gets stored and will break scoring and sorting in change 2. `NaN` is rejected only by accident, because the `ge` comparison fails, and the error message ("greater than or equal to 0") is misleading. `latitude` and `longitude` are protected only by their range bounds.

**Proposal:** Fix

Reject non-finite floats for every feed field, and give `bathrooms` a sensible upper bound.

```python
# records.py
class _FeedFields(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, allow_inf_nan=False)
    ...
    bathrooms: float = Field(ge=0, le=50)
```

You could also reject these values when the JSON is parsed, so the error says which file and position is wrong:

```python
# loader.py — _read_array()
def _reject_constant(name: str) -> Any:
    raise ValueError(f"non-standard JSON constant {name}")

data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_constant)
```

If you add this, include `ValueError` in the `except` tuple. Then add tests to `tests/test_loader.py`, `test_wrong_types_are_not_coerced` or a new parametrized test: `("bathrooms", float("inf"))`, `("bathrooms", float("nan"))` and `("latitude", float("nan"))`. Each should produce an error naming the field. `write_json` already writes these values as `Infinity` and `NaN`.

---

### 3. `get_session` builds a new sessionmaker on every request
**Finding:** In `app/backend/home_search_api/db.py`, `get_session()` calls `make_session_factory(get_engine())()` for every request, so a new `sessionmaker` is created each time. It works, but it is wasted work on the request path. It also differs from the cached `get_engine()`, and the search routes in change 2 will call this dependency on every request.

**Proposal:** Improvement

Cache the factory the same way the engine is cached, and have the dependency use it.

```python
# db.py
@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return make_session_factory(get_engine())


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one session per request."""
    with get_session_factory()() as session:
        yield session
```

Nothing else needs to change. `tests/test_health.py` overrides `get_session` through `dependency_overrides`, so the tests are unaffected. If a later test changes settings at runtime, clear the cache with `get_session_factory.cache_clear()` together with `get_engine.cache_clear()`.
