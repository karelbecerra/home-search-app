# Tasks

## 1. Backend scaffold

- [ ] 1.1 Create `app/backend/` as a self-contained uv project (`requires-python >=3.13`, package `home_search_api`, its own `.gitignore`) with dependencies `fastapi[standard]`, `sqlalchemy`, `alembic` and `pydantic-settings`, and dev dependencies `pytest`, `ruff` and `mypy`. Verify that `uv sync` succeeds and `uv.lock` is created.
- [ ] 1.2 Add `home_search_api/config.py` (settings with the `HS_` prefix: database URL, sample path, demo path) and `app/backend/.env.example`. Verify that `uv run python -c "from home_search_api.config import Settings; print(Settings())"` prints the defaults.
- [ ] 1.3 Configure ruff and mypy in `pyproject.toml`. Verify that `uv run ruff check .` and `uv run mypy home_search_api` pass on the scaffold.

## 2. Schema and migrations

- [ ] 2.1 Add `home_search_api/db.py` (engine, session factory) and `home_search_api/models.py` with the `listings` table from design D-2 (unique `(source, source_id)`, CHECK constraints, indexes on `property_key` and `(is_canonical, city)`). Verify that `uv run mypy home_search_api` passes.
- [ ] 2.2 Initialize Alembic and generate the first migration from the models. Verify that `uv run alembic upgrade head` creates the table in a fresh SQLite file, and that `uv run alembic downgrade base` removes it.

## 3. Core ingest logic (pure)

- [ ] 3.1 Implement `home_search_api/ingest/normalize.py` (`property_key`) as in design D-3, with tests covering every sample duplicate pair (A1/B7, A2/B8, A3/B9, A5/B11), the different-unit and different-city negatives, and case, punctuation and whitespace variants. Verify that `uv run pytest tests/test_normalize.py` passes.
- [ ] 3.2 Implement `home_search_api/ingest/merge.py` (choose the canonical record per group: newest `listedDate`, ties to the `(source, id)` that sorts first), with tests for newest wins, a date tie, singletons, and reporting the other sources. Verify that `uv run pytest tests/test_merge.py` passes.

## 4. Loading, validation and demo data

- [ ] 4.1 Implement `home_search_api/ingest/records.py` and `home_search_api/ingest/loader.py`: Pydantic validation of sample and demo records, collecting all errors with file, position, `(source, id)` and field, and converting `listedDaysAgo` with an injectable "today". Add tests for a negative price, an unknown status, a bad date, demo records with both or neither date fields, and the date conversion. Verify that `uv run pytest tests/test_loader.py` passes.
- [ ] 4.2 Write `data/demo_listings.json` (about 40 records) following design D-6: six cities, $300k–$900k, 1–5 bedrooms, 3 cross-feed duplicate pairs plus a same-building different-unit pair, pending and sold listings, one listing at `listedDaysAgo` 0, one price and date tie, and the keywords Metro, garage, pool and yard. Add a data check test that the file passes loader validation. Verify that `uv run pytest tests/test_demo_data.py` passes.

## 5. Seed command

- [ ] 5.1 Implement `home_search_api/ingest/seed.py` (`python -m home_search_api.ingest.seed [--no-demo]`) as in design D-5: validate everything first, then in one transaction upsert by `(source, source_id)`, delete demo rows when `--no-demo` is set, recompute `property_key` and `is_canonical`, and print a summary. Verify by running it against a migrated database and checking the printed summary.
- [ ] 5.2 Add seed integration tests on a temporary SQLite database:
  - the sample alone gives 12 stored, 8 canonical (A1, A2, A3, A4, A5, A6, A7, B10)
  - seeding twice is idempotent
  - `--no-demo` after a full seed removes the demo rows
  - an invalid record leaves the database unchanged
  - a newer duplicate becomes canonical
  - `sample_listings.json` hash is unchanged
  Verify that `uv run pytest tests/test_seed.py` passes.

## 6. App skeleton, tooling and docs

- [ ] 6.1 Implement `home_search_api/main.py` (app factory) with `GET /health`, which returns `{"status": "ok"}` when a `SELECT 1` succeeds. Add a `TestClient` test. Verify that `uv run pytest tests/test_health.py` passes and that `uv run fastapi dev home_search_api/main.py` serves `/health`.
- [ ] 6.2 Add `app/backend/Makefile` (`setup`, `migrate`, `seed`, `seed-sample`, `dev`, `test`, `lint`) and a root `Makefile` that only delegates (`setup`, `migrate`, `seed`, `seed-sample`, `dev-backend`, `test-backend`, `lint-backend`, each calling `$(MAKE) -C app/backend …`). Verify that `cd app/backend && make setup migrate seed test lint` succeeds on its own, and that `make setup migrate seed test-backend lint-backend` succeeds from the root (with the SQLite file deleted).
- [ ] 6.3 Create `app/backend/README.md` (prerequisites, setup, migrate, seed and `--no-demo`, running, tests, configuration including `HS_SAMPLE_PATH` and `HS_DEMO_PATH`, the duplicate-merging rule and its limitations) and a root `README.md` (assessment overview, repository layout and split rules, quick start that links to the component README). Verify that following the backend README from inside `app/backend/` gives a seeded database and a healthy `/health`.
- [ ] 6.4 Update `CLAUDE.md` so its Commands and repository-state notes match the real layout (`app/backend/`, package `home_search_api`, `data/demo_listings.json`, the seed module path, component and root Make targets). Verify that every command listed in `CLAUDE.md` runs as written.

## 7. Integration check

- [ ] 7.1 Check split readiness: `grep -rn '\.\./' app/backend --include=*.py --include=*.toml --include=*.ini` finds no relative path outside the component except the documented `HS_SAMPLE_PATH` and `HS_DEMO_PATH` defaults. Then run the full backend check (`make lint-backend test-backend`). Then seed with and without demo data and confirm the canonical counts: 8 for the sample only; for the full seed, 8 plus the canonical demo count from the summary. Verify that all commands succeed and the counts match.
