# Home Search

A real-estate home search app, built for an assessment in two phases:

- **Phase 1: traditional search, end to end.** A FastAPI backend loads two MLS listing feeds into SQLite, merges cross-feed duplicates and serves search with filters, relevance scoring, sorting and pagination. A Next.js UI searches it through a server-side proxy.
- **Phase 2: Search Assistant.** Shown only as a disabled visual preview. No assistant logic exists.

The brief is in [`TASK.md`](assessment/TASK.md) and [`APP.md`](assessment/APP.md). Decisions and open questions are in [`TODO.md`](assessment/TODO.md). The plan was built as three OpenSpec changes, `add-listing-data`, `add-listing-search-api` and `add-search-ui`, followed by `refine-relevance-scoring` (relevance v2 with location; see [`RELEVANCE.md`](assessment/RELEVANCE.md)), all archived under [`openspec/changes/archive/`](openspec/changes/archive/). The resulting requirements are the main specs in [`openspec/specs/`](openspec/specs/).

## Quick start

Prerequisites: [uv](https://docs.astral.sh/uv/), Node.js 20.9+ with [pnpm](https://pnpm.io/), and `make`.

```bash
make setup env migrate seed   # install both apps, write matching API keys, create and seed the database
make dev                      # backend on 127.0.0.1:8000, app on http://localhost:3000 (Ctrl-C stops both)
```

- `make setup` runs `uv sync` in `app/backend` and `pnpm install` in `app/frontend`.
- `make env` generates one API key and writes `app/backend/.env` (`HS_API_KEYS`) and `app/frontend/.env.local` (`BACKEND_API_URL`, `BACKEND_API_KEY`). It never overwrites an existing file; if only one exists, the other reuses its key. Both files are gitignored.
- `make seed` loads `data/sample_listings.json` plus the demo listings in `data/demo_listings.json`; `make seed-sample` loads the official sample only.

Each app also runs on its own from its folder: `cd app/backend && make dev`, and `cd app/frontend && pnpm dev`. See [`app/backend/README.md`](app/backend/README.md) and [`app/frontend/README.md`](app/frontend/README.md).

## Tests and checks

```bash
make test             # backend pytest + frontend Vitest
make lint             # ruff, ruff format --check, mypy (strict), eslint, tsc --noEmit
make build            # production build of the frontend
make check-secrets    # after a build: the API key and backend URL must not appear in the client bundle
```

| Root target | Delegates to |
| --- | --- |
| `setup` | `app/backend` `setup`, then `pnpm install` in `app/frontend` |
| `migrate`, `seed`, `seed-sample`, `secret` | `app/backend` targets with the same names |
| `dev-backend`, `test-backend`, `lint-backend` | `app/backend` `dev`, `test`, `lint` |
| `dev-frontend`, `test-frontend`, `lint-frontend`, `build`, `check-secrets` | `pnpm dev`, `test`, `lint` + `typecheck`, `build`, `check:secrets` in `app/frontend` |
| `env`, `dev`, `test`, `lint` | cross-component: both apps |

What the tests cover, among other things:
- **Backend:** no matches, tied scores with the deterministic tiebreak, the budget-fit curve and location proximity, every invalid filter (inverted price range, a target budget outside it, negatives, `pageSize <= 0`, `page < 1`, unknown city or location, page past the end), pagination boundaries, duplicate merging, the seed, and the API-key checks.
- **Frontend:** URL parsing and validation rules, the proxy (allowlist, status mapping, timeouts, no key in logs), and the components: client and server field errors, Apply and Reset, every results state, sort, pagination boundaries, and the assistant preview being inert.

## What Phase 1 includes

- **Search:** filter by city (case-insensitive), minimum and maximum price, minimum bedrooms and a description keyword; an optional target budget and an optional location ("near" a city or zip code), which rank but never filter; sort by relevance, price (both directions) or newest; pages of 6.
- **Relevance:** `score = 100 *` a weighted sum of budget fit, proximity and recency, using only the signals that apply (with a target budget alone: `0.7 * budgetFit + 0.3 * recency`; without a target or a location: `recency`). Budget fit is perfect up to 3% under the target and falls faster over it than under it (0 at 30% over, 60% under); proximity halves every 5 miles from the location; recency halves every 30 days since listing. Cards show the score and its parts, for example "Budget fit 88% (10% under target) · 2.4 mi from Vienna · recency 9%". The formula, worked examples and the tiebreak chain are in the [backend README](app/backend/README.md#relevance-scoring).
- **Duplicates:** the same home listed by both feeds is shown once (the newest record wins) with an "Also listed on" hint. See [Duplicate merging](app/backend/README.md#duplicate-merging).
- **Validation:** the server rejects invalid input with a clear error on the field it concerns and never returns a silent empty or wrong result. The UI checks the same rules before sending, and shows server errors for searches that skip the form (a typed or shared URL).
- **UI:** a filter sidebar with Apply and Reset, a result count, sort, property cards, pagination, and loading, no-results and error states (with "Try again"). The search lives in the URL, so back, reload and shared links work. It's responsive (one column below `lg`, no horizontal scroll at 375px) and keyboard accessible with visible focus.

## Phase 2: Search Assistant (preview only)

The page shows a "Search Assistant" panel with a **Coming in Phase 2** badge, a short explanation, an example prompt ("Find me a 3-bedroom home in Vienna under $500,000 near Metro.") and a **disabled** input and Send button. It's a static server component: no state, no handlers, no form, no API route, no backend code, tables or data, and no feature flag.

A real assistant would be a separate, future proposal (see `assessment/TODO.md`, "Future proposals"). The natural integration points are:
- a new backend capability under the key-protected `/v1` router (for example, one that turns a prompt into the existing search filters), so the LLM and its credentials stay server-side;
- a new same-origin proxy route in the frontend (`src/app/api/…`) next to `listings` and `cities`;
- the existing `SearchExperience` applying the returned filters by pushing a URL, so results, sorting and pagination keep working unchanged.

## Architecture

```
 Browser                          Next.js server (app/frontend)              FastAPI (app/backend)          SQLite
┌─────────────────────┐  same    ┌──────────────────────────────┐  X-API-Key ┌──────────────────────────┐  ┌──────────┐
│ Search page         │  origin  │ /api/listings   /api/cities  │ ─────────▶ │ /v1/listings  /v1/cities │─▶│ listings │
│  FilterPanel        │ ───────▶ │  allowlist params, fixed     │            │  validate → filter →     │  │ (raw +   │
│  ResultsView        │ ◀─────── │  paths, 5 s timeout, no-store│ ◀───────── │  score → sort → paginate │  │ canonical│
│  (URL = search)     │   JSON   │  key from server-only env    │    JSON    │  (pure core functions)   │  │  flags)  │
└─────────────────────┘          └──────────────────────────────┘            └──────────────────────────┘  └──────────┘
                                                                                         ▲
                                                  seed: data/sample_listings.json + data/demo_listings.json
```

### Repository layout

```
./                 README, CLAUDE.md, root Makefile, vercel.json + .vercelignore (deployment)
  assessment/                brief (TASK.md, APP.md), TODO.md, PRINCIPLES.md, RELEVANCE.md, visual reference
  data/sample_listings.json  official sample feed (never edited)
  data/demo_listings.json    42 recent demo listings (dates relative to the seed day)
  openspec/                  specs and change proposals
app/
  backend/         FastAPI service, Python package home_search_api  (future repo: home-search-api)
  frontend/        Next.js app                                      (future repo: home-search-web)
```

The repository is a monorepo that's ready to be split. Each component under `app/` is self-contained, with its own manifest and lockfile, Makefile or scripts, README, `.env.example`, `.gitignore` and tests, and runs from its own folder. Components never import from each other; they talk only over HTTP, and the frontend keeps its own TypeScript mirror of the API types. The root `Makefile` only delegates, plus the cross-component `env` and `dev` targets.

There's one temporary exception: the backend seed reads the root `data/` files (`sample_listings.json`, `demo_listings.json`) through `HS_SAMPLE_PATH` and `HS_DEMO_PATH` (`assessment/TODO.md` D8).

### Listing data

Listings reach the app only through the backend seed, from exactly two sources: the unchanged `sample_listings.json` and the demo dataset. Demo records store `listedDaysAgo`, which the seed turns into a date, so recency stays meaningful whenever you seed. The frontend never imports either file, and tests use their own fixtures.

## Security model

There are no user accounts. The API key authenticates the **frontend server**, not people (`assessment/TODO.md` D5).

- **The key never reaches the browser.** Only the Next.js server holds it, in server-only env vars (no `NEXT_PUBLIC_`). The browser calls same-origin `/api/*` routes; `make check-secrets` scans the build output for the key and URL.
- **Backend:** every `/v1` route requires `X-API-Key` (constant-time compare, several keys for rotation). The app refuses to start without a strong key or with a `*` CORS origin. No CORS by default, GET only, docs off unless enabled, generic errors, no headers or query values in logs, binds to `127.0.0.1` in dev.
- **Proxy:** fixed backend paths, a query-parameter allowlist, redirects refused, a timeout, `no-store`, and backend failures mapped to a generic 502/504 so internals don't leak.
- **Pages:** a Content Security Policy (`connect-src 'self'`, `frame-ancestors 'none'`, …), `nosniff`, a strict referrer policy, `X-Frame-Options: DENY`.

Details: [backend security](app/backend/README.md#security) and [frontend proxy](app/frontend/README.md#how-it-works).

## Deploy (Vercel)

Live: **https://home-search-app-nu.vercel.app**

The whole app deploys as **one self-contained Vercel project** with [Vercel Services](https://vercel.com/docs/services) (beta), configured in the root [`vercel.json`](vercel.json). There's no external database (change `add-vercel-deployment`, `assessment/TODO.md` D10).

```
 Browser ──▶ web  (app/frontend, Next.js, public at /)
               │  /api/listings, /api/cities: X-API-Key, BACKEND_API_URL from a service binding
               ▼
             api  (app/backend, FastAPI, internal only: no public route)
               │
             home_search.db  (built at deploy time, bundled, opened read-only)
```

- **Only the frontend is public.** The single rewrite routes every path to `web`. `api` has no public URL; Next.js reaches it through a service binding that Vercel injects as `BACKEND_API_URL`. The proxy resolves its fixed paths under that URL. The API key is still required: a binding hides the backend, it doesn't authenticate.
- **The database is built at deploy time.** The backend's build script (`[tool.vercel.scripts] build` in `app/backend/pyproject.toml`) runs `python -m home_search_api.ingest.build_db`: migrations, then the full seed. The resulting SQLite file ships with the function, and `HS_DATABASE_READ_ONLY=true` opens it read-only and immutable (function filesystems are read-only). Demo dates are relative to the deploy date; redeploy to refresh them. An invalid dataset fails the build, and the previous deployment stays live.
- **Nothing local is uploaded by mistake.** The root `.vercelignore` excludes `.env*` files (except `.env.example`), `*.db`, dependencies, build output and the planning folders.

### Environment variables (Vercel project, Production and Preview)

| Variable | Value |
| --- | --- |
| `HS_API_KEYS` | a new key from `make secret` (not your local one), stored as sensitive |
| `BACKEND_API_KEY` | the same key |
| `HS_DATABASE_READ_ONLY` | `true` |

`BACKEND_API_URL` is not set by hand; the binding provides it.

### Deploy

```bash
vercel login
vercel link                                   # from the repository root, once
KEY=$(make -s secret)
for t in production preview; do
  printf %s "$KEY" | vercel env add HS_API_KEYS $t --sensitive
  printf %s "$KEY" | vercel env add BACKEND_API_KEY $t --sensitive
  printf true      | vercel env add HS_DATABASE_READ_ONLY $t
done
vercel deploy                                 # preview; then check it (below)
vercel deploy --prod
```

`vercel link` also connects the GitHub repository, so pushes deploy automatically: `main` goes to production and other branches get previews. Preview deployments are behind Vercel Authentication; check them with `vercel curl`.

Check a deployment (`URL` is its address): `curl $URL/api/cities` lists cities, `curl "$URL/api/listings?city=Vienna"` returns listings, and `curl $URL/v1/cities` and `curl $URL/health` are answered by the frontend (404 page), not by the API.

**Fallback without Services:** create two Vercel projects from this repo, with Root Directory `app/backend` and `app/frontend`. Give the backend the `HS_*` variables, and the frontend `BACKEND_API_KEY` plus `BACKEND_API_URL` set to the backend project's URL. No code changes; the backend is then public but key-protected, as in local dev.

## Trade-offs

- **Filtering in memory.** Each search loads the canonical rows and runs pure Python filter, score, sort and paginate functions. That keeps one readable, well-tested implementation, and it's fast for thousands of listings. The scaling path is SQL `WHERE` clauses for the filters (indexes exist), scoring only the reduced set.
- **Location from our own listings.** The `near` anchor is the average position of the listings in that city or zip, so no outside geo data is needed; a place without listings can't be an anchor, and a single-listing zip puts the anchor on that home. See [RELEVANCE.md](assessment/RELEVANCE.md).
- **Recency from today.** Scores reflect real freshness and change day to day. The official sample listings (August and September 2026) therefore rank low on recency; the demo data keeps the ranking visibly alive.
- **Merging duplicates by a simple key.** Normalized address plus city match the known overlaps; fuzzier matching is listed in `assessment/TODO.md` "Ideas for later".
- **Client-side fetching.** Results load in the browser after the page shell, with skeleton cards keeping the layout stable. Server-rendering the first page from the URL is the next speed step.
- **Validation in two places.** The client mirrors a few simple rules for instant feedback; the server is the source of truth and its errors are always shown.
- **A shared static key.** Simple and enough for one trusted frontend. Per-client keys, rate limiting and user auth are out of scope for Phase 1.
- **CSP with `'unsafe-inline'` scripts.** Needed by the plain Next.js setup; a nonce-based policy is the hardening step.
