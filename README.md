# Home Search

A real-estate home search app, built for an assessment in two phases:

- **Phase 1: traditional search, end to end.** A backend that loads MLS listing feeds into SQLite, merges cross-feed duplicates and serves search with filters, relevance scoring, sorting and pagination, plus a Next.js search UI.
- **Phase 2: Search Assistant.** Shown only as a disabled visual preview. No assistant logic exists.

The brief is in [`TASK.md`](TASK.md) and [`APP.md`](APP.md). Decisions and open questions are in [`TODO.md`](TODO.md). The plan is split into OpenSpec changes under [`openspec/changes/`](openspec/changes/).

> **Status:** step 1 of 3 is in place: the backend foundation, data model, ingest with duplicate merging, and seed. Step 2 (search API) and step 3 (UI) follow.

## Repository layout

```
./                 assessment brief, planning docs, seed data, root Makefile
  sample_listings.json       official sample feed (read only)
  data/demo_listings.json    recent demo listings
  openspec/                  specs and change proposals
app/
  backend/         FastAPI service, Python package home_search_api  (future repo: home-search-api)
  frontend/        Next.js app (step 3)                             (future repo: home-search-web)
```

The repository is a monorepo that's ready to be split later. Each component under `app/` is self-contained: it has its own manifest and lockfile, Makefile or scripts, README, `.env.example`, `.gitignore` and tests, and it runs from its own folder.

Components never import from each other; they talk only over HTTP. The root `Makefile` only delegates to the components.

There's one temporary exception: the backend seed reads the root data files through `HS_SAMPLE_PATH` and `HS_DEMO_PATH`. See `TODO.md` D8.

## Quick start

Prerequisites: [uv](https://docs.astral.sh/uv/) and `make`.

```bash
make setup migrate seed   # install, create the SQLite schema, load sample + demo listings
make dev-backend          # http://127.0.0.1:8000/health
make test-backend lint-backend
```

| Root target | Delegates to |
| --- | --- |
| `setup`, `migrate`, `seed`, `seed-sample` | `app/backend` targets with the same names |
| `dev-backend`, `test-backend`, `lint-backend` | `app/backend` `dev`, `test`, `lint` |

Component details, including configuration, the seed, the demo dataset and the duplicate-merging rule, are in [`app/backend/README.md`](app/backend/README.md).
