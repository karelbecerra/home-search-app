# Proposal

## Why

The app only runs locally (`make dev`). Reviewers need a public URL. The deployment must be self-contained: one Vercel project, no external database or services. The listing data is read-only, so the SQLite database can ship inside the deployment.

## What Changes

- Add a root `vercel.json` that deploys both components as one Vercel project with Vercel Services (beta):
  - `web` (`app/frontend`, Next.js) is the only public service, mounted at `/`.
  - `api` (`app/backend`, FastAPI) is internal. Next.js reaches it through a service binding injected as `BACKEND_API_URL`.
- Build the SQLite database at deploy time with a new one-step backend command (migrate, then seed). It runs as the backend's Vercel build script. The database is bundled with the API function, so demo listing dates are relative to the deploy date.
- Add a read-only serving mode (`HS_DATABASE_READ_ONLY`). The API opens the bundled database read-only and immutable, because Vercel functions have a read-only filesystem, and it refuses to start if the database file is missing.
- The proxy keeps the path prefix of the backend base URL. It joins the fixed backend paths relative to the base URL, so a binding URL with a path still works. A bare origin, as in local dev, behaves exactly as before.
- Add a root `.vercelignore` so deployments never upload `.env` files, local `*.db` files, `node_modules`, virtualenvs, or planning and review folders.
- Pin the backend Python version (`.python-version`) to the version the tests run on.
- Document the deployment: the required Vercel env vars (`HS_API_KEYS`, `BACKEND_API_KEY`, `HS_DATABASE_READ_ONLY`), and the deploy and verify commands.
- API key protection stays in place. The binding makes `api` private but does not authenticate calls, so the backend still requires `X-API-Key`.

## Capabilities

### New Capabilities
- `hosting`: how the app is packaged and served in production. It covers a single deployment with one public origin, an internal backend, a database built at deploy time and served read-only, secrets supplied only through platform env vars, and local secrets and databases never uploaded.

### Modified Capabilities
- `search-api-proxy`: the "fixed backend paths" rule now resolves the paths under the configured backend base URL, keeping its path prefix, instead of against its origin only.

## Impact

- New root files: `vercel.json`, `.vercelignore`. Root orchestration, like the root `Makefile`; no cross-component imports.
- Backend: `config.py` (`database_read_only`), `db.py` (read-only engine), `main.py` (startup check), new `ingest/build_db.py`, `pyproject.toml` (`[tool.vercel.scripts] build`), `.python-version`, `Makefile` (`build-db`), tests.
- Frontend: `lib/server/backend.ts` (`backendUrl`) and its tests.
- Docs: root `README.md` (Deploy section), `CLAUDE.md` (Commands, Architecture), `assessment/TODO.md` (new decision D10).
- External: a Vercel account and project. Services is a beta feature; a two-project fallback is described in the design.
