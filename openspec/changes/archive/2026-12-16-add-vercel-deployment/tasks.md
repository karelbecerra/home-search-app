# Tasks

## 1. Backend: read-only serving

- [x] 1.1 Add `database_read_only` (`HS_DATABASE_READ_ONLY`, default false) to `config.py` and to `app/backend/.env.example`; verify a `test_config.py` case parses `true`.
- [x] 1.2 Give `make_engine` a `read_only` flag. For a SQLite file it opens `file:<abs>?mode=ro&immutable=1&uri=true`. Verify a test where a write on the read-only engine raises and a read succeeds, and a test where no `-journal` or `-wal` file appears next to a read-only (chmod 0444) database file.
- [x] 1.3 In `create_app`, pass the flag. If the flag is on and the SQLite file is missing, raise `ConfigError` naming the file. Verify tests: the app with read-only on serves `/health` and `/v1/listings` from a seeded database, and a missing file fails startup.

## 2. Backend: one-step database build

- [x] 2.1 Add `home_search_api/ingest/build_db.py` (alembic upgrade head, then seed; non-zero exit on failure) and `make build-db`. Verify a `test_build_db.py` test builds a fresh database from fixture datasets (canonical rows present) and returns non-zero for an invalid dataset.
- [x] 2.2 In `pyproject.toml`, add `[tool.vercel.scripts] build = "python -m home_search_api.ingest.build_db"` and add `.python-version` (`3.14`). Verify `make lint` and `make test` pass.
- [x] 2.3 Document `make build-db` and `HS_DATABASE_READ_ONLY` in `app/backend/README.md`. Verify the documented command runs as written against a temp database URL.

## 3. Frontend: base-URL-relative proxy paths

- [x] 3.1 Change `backendUrl` in `lib/server/backend.ts` to resolve the fixed paths relative to the base (trailing slash normalized). Verify new `backend.test.ts` cases (base with a prefix, with and without a trailing slash, bare origin) and that the existing tests stay green (`pnpm test`, `pnpm lint`, `pnpm typecheck`).

## 4. Deployment config and docs

- [x] 4.1 Add root `vercel.json` (services `web` and `api`, binding `BACKEND_API_URL`, rewrite `/(.*)` → `web`) and root `.vercelignore`. Verify the JSON parses, and verify with `vercel build`, or a file listing, that `.env`, `.env.local` and `*.db` are excluded while `data/` is included.
- [x] 4.2 Add a "Deploy (Vercel)" section to the root `README.md`: architecture, env vars, deploy and verify steps, and the two-project fallback. Update `CLAUDE.md` (Commands, Architecture, and the root files list) and add D10 to `assessment/TODO.md`. Verify the docs match the files.

## 5. Deploy and verify (needs the user's Vercel login)

- [x] 5.1 The user runs `vercel login`. Link the project from the repo root and add `HS_API_KEYS`, `BACKEND_API_KEY` (one new key from `make secret`) and `HS_DATABASE_READ_ONLY=true` for Production and Preview. Verify with `vercel env ls`.
- [x] 5.2 Make a preview deploy. Verify the build log shows the seed summary; `/` renders; `/api/cities` and `/api/listings?city=Vienna` return data; and `/v1/listings` and `/health` on the public URL do not return backend JSON. If the build hook did not run, apply the fallback from design Decision 2 and re-verify.
- [x] 5.3 Make the production deploy (`vercel deploy --prod`) and repeat the 5.2 checks on the production URL. Note the cold-start latency of the first `/api/listings` call against the 5 s proxy timeout.

Result (2026-12-16): the project's first `vercel deploy` was assigned to production by Vercel, at https://home-search-app-nu.vercel.app, and verified there.
- The build ran `build_db` with Python 3.14: 54 stored, 47 canonical.
- `/`, `/api/cities` and `/api/listings` return 200 with data, and invalid filters return 400 with the field.
- `/v1/cities`, `/health` and `/docs` return the frontend's 404.
- The CSP and `no-store` headers are present.
- `/api/listings` answered in about 0.3 s; a real cold start was not forced.
- Preview deployments are behind Vercel Authentication, so check them with `vercel curl`.

## Workflow follow-up

- Archive the change (`/opsx:archive`) after the deployment is verified and merged.
