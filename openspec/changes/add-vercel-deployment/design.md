# Design

## Context

- Two components, `app/frontend` (Next.js 16) and `app/backend` (FastAPI, Python 3.14 locally). They talk only over HTTP `/v1`. The Next.js server holds the API key and proxies `/api/listings` and `/api/cities` (D5).
- The backend reads SQLite through `HS_DATABASE_URL`. A relative path resolves against `app/backend/`. Migrations are Alembic; the seed is `python -m home_search_api.ingest.seed` and reads `../../data/*.json` (the D-0 exception).
- Vercel facts this design relies on (Vercel docs, Dec 2026):
  - Services (beta) deploy several apps from one `vercel.json`. A service is internal unless a top-level rewrite routes to it.
  - A `service` binding injects an absolute base URL into another service's env. Its exact shape, including any path prefix, is not documented.
  - FastAPI is detected from `pyproject.toml`. `[tool.vercel.scripts] build` runs after dependencies are installed. Python 3.12 to 3.15 are supported; `.python-version` selects one.
  - Python functions bundle all project files; there is no tree-shaking. Function filesystems are read-only except `/tmp`.
  - The build can read files outside a service root.

## Goals / Non-Goals

**Goals:** one `vercel deploy` from the repo root produces a working app; no infrastructure outside Vercel; the D5 security model unchanged; local dev unchanged.

**Non-Goals:** writable data in production, custom domains, CI deploy pipelines (Git integration works later without code changes), preview-environment protection settings, and moving `data/` into the backend (post-MVP refactor).

## Decisions

### 1. One project with Vercel Services, backend private through a binding
`vercel.json` at the root defines `web` (root `app/frontend/`, framework `nextjs`) and `api` (root `app/backend/`, entrypoint `home_search_api.main:app`). A single rewrite `/(.*)` → `web` makes only the frontend public. `web` gets a binding to `api` with env name `BACKEND_API_URL`, the variable the proxy already reads, so no frontend config changes.
- Why: one URL, one deploy, and the backend is unreachable from the internet. This is stronger than D5 needed and matches its intent.
- Alternative: two Vercel projects, each with its own Root Directory. This is the documented fallback if Services fails. The backend would then be public but key-protected, `BACKEND_API_URL` would be the API project's URL, and code changes are not needed. Rejected as primary because it needs two deploys and has a public backend.
- The root `vercel.json` is orchestration, like the root `Makefile`. After a repo split, each component deploys as its own Vercel project with the fallback layout.

### 2. Database built at deploy time, not committed
New module `home_search_api.ingest.build_db`: runs `alembic upgrade head` programmatically (using `alembic.ini` next to the package), then calls the seed's `main([])` and exits non-zero on failure. It is idempotent, so it is safe locally too (`make build-db`). `pyproject.toml` gets `[tool.vercel.scripts] build = "python -m home_search_api.ingest.build_db"`. The output is `app/backend/home_search.db` (the default URL), which the function bundles.
- Why: no binary in git; demo dates are relative to the deploy date (D4); the seed's validation gates the deploy.
- Alternative: commit a prebuilt `.db` or upload one from the CLI. Rejected because dates go stale and the database can drift from the datasets. This stays the fallback if the build hook does not run in Services mode; the first deploy verifies it (task 5).

### 3. Read-only, immutable SQLite at runtime
New setting `database_read_only` (`HS_DATABASE_READ_ONLY`, default `false`). When it is true and the URL is a SQLite file:
- `make_engine` connects with `sqlite:///file:<abs-path>?mode=ro&immutable=1&uri=true`. `immutable=1` skips locking and journal files, which a read-only filesystem cannot create.
- `create_app` raises `ConfigError` if the file does not exist. Without this, SQLite in `mode=ro` fails only on the first query.
- The seed and migrations ignore the flag, so the build can still write, even though Vercel exposes project env vars at build time too.
- Alternative: copy the database to `/tmp` at cold start. Rejected because it is slower and pointless for read-only data.

### 4. Proxy joins paths relative to the base URL
`backendUrl` normalizes the base to end with `/`, then resolves `PATHS[endpoint]` without its leading slash, e.g. `new URL("v1/listings", base)`. Paths stay constants, so the host and path still cannot be steered (spec unchanged in that respect). The logs keep printing `/v1/...`.
- Why: the binding URL may carry a path prefix. `new URL("/v1/…", base)` would drop it. Vercel's own example joins relatively.

### 5. Upload hygiene with `.vercelignore`
The root `.vercelignore` excludes `**/.env`, `**/.env.*` (re-including `.env.example`), `**/*.db`, `**/node_modules`, `**/.venv`, `**/.next`, caches, `.git`, `.claude/`, `review/`, `assessment/`, `openspec/`, and the backend tests. `data/` must stay, because the build reads it.
- Why: the Vercel CLI's default ignores do not reliably cover `.env`. The local `.env` holds the dev key, and a stray local `.db` would shadow the fresh build.

### 6. Secrets and settings as Vercel env vars
`HS_API_KEYS` and `BACKEND_API_KEY` are set to the same new key, generated with `make secret`, never the local one, and stored as sensitive variables. `HS_DATABASE_READ_ONLY=true` is also set. All three apply to Production and Preview. The binding provides `BACKEND_API_URL`. Docs and CORS stay off (the defaults).

### 7. Python version
`app/backend/.python-version` = `3.14`, the version the test suite runs on, within `requires-python >=3.13`. uv also honors this file locally, so local behavior does not change.

## Risks / Trade-offs

- [Services is beta; config could change] → It is pinned to the documented `services` and `bindings` shape. The two-project fallback (Decision 1) needs no code changes.
- [The build hook may not run, or may not see the dependencies, in Services mode] → The first deploy is verified by calling `/api/cities` on the deployment. Fallback: the service `buildCommand`, or a prebuilt database (Decision 2).
- [The binding URL shape is unknown] → The relative join handles both a bare origin and a prefixed base. The tests cover both.
- [A Python cold start may exceed the proxy's 5 s timeout] → The first request after idle could return 504. Measure on the deployed app. If needed, make the timeout configurable in a follow-up.
- [The bundle includes everything under `app/backend/`] → Size is small (about a 45 KB database plus dependencies). Tests are excluded by `.vercelignore`.
- [Demo dates freeze at deploy time] → Accepted; redeploying refreshes them, as reseeding does locally.

## Migration Plan

1. `vercel login`, then `vercel link` from the repo root (creates the project).
2. `vercel env add` for the three variables (Production and Preview).
3. `vercel deploy` (preview) → verify `/`, `/api/cities`, `/api/listings?city=Vienna`, and that `/v1/listings` is not served by the backend → `vercel deploy --prod`.
4. Rollback: `vercel rollback` or promote the previous deployment. Local dev is unaffected.
