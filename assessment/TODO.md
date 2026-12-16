# TODO: open questions

Open questions, decisions and ideas from exploring the assessment (started 2026-12-16). A question stays open until it is confirmed. When one is answered, move it to **Decided** with the answer.

Sources: `TASK.md`, `APP.md`, `../data/sample_listings.json`, `home-search-demo.html`.

## Open

### Delivery
18. **Timebox or deadline** for the assessment? This decides how much polish goes in beyond the requirements.

### Copy
26. Exact copy text for the page title and description, the empty state and the error state (see `add-search-ui` design, Open Questions). Can be refined during review.

## Decided

### D1. Cross-feed duplicates: merge at ingest, newest wins (2026-12-16)
- **Decision:** merge duplicates (Option B). When several records describe the same property, the one with the newest `listedDate` wins.
- **When:** at ingest, before any filtering. Every raw record is kept (unique on `(source, id)`). Each record gets a `property_key`, and the winner of each group is flagged `is_canonical`. Search only reads canonical rows, so filter, score, sort and paginate stay unchanged.
- **Why at ingest:** if the merge ran after filtering, a filter could remove the winner and bring back an outdated record (e.g. maxPrice 467k would show B11 at $465k for 55 Elm Ct). That is the "wrong data" APP.md warns about.
- **Matching (kept simple for Phase 1):** `property_key = normalize(address) + "|" + lower(trim(city))`
  - normalize: lowercase, strip punctuation, collapse whitespace, suffix table (street→st, avenue→ave, court→ct, road→rd, lane→ln, drive→dr, boulevard→blvd), unit designators (apt/apartment/unit/suite/#) → `unit`.
  - Zip is deliberately left out (A2/B8 disagree: 22150 vs 22151).
  - Coordinates are not used in Phase 1 (see the ideas below).
- **Expected result on the sample:** A1, A2, A3 and A5 win over B7, B8, B9 and B11. That leaves 8 searchable properties out of 12 raw records.
- **README:** explain the matching rule, the newest-wins rule and the limitations listed below.

### D2. Recency is measured from the current date (2026-12-16)
- **Decision:** option A. `recency = 0.5 ^ (ageDays / 30)`, where `ageDays = today - listedDate` in UTC dates, with a 30-day half-life. A future-dated listing is clamped to an age of 0 (recency 1.0).
- **Why:** it matches a real production setting where feeds are live and recent data dominates. The alternatives (min-max over the dataset, or decay from the newest listing) were rejected as less realistic. (C was more stable on stale sample data.)
- **Consequences:**
  - The score is computed when a search runs and is never stored, because it depends on the date.
  - The scoring functions take `now` as a parameter: the API passes the current UTC date, and tests pass a fixed date so they are deterministic.
  - Scores drift day by day. For recency alone the order is stable (every listing ages at the same rate); the balance with budget fit shifts. Document this in the README.
  - On the sample data, recency values are small (about 0.04–0.09). See questions 10 and 11b.
- The half-life (30 days) is a named constant that can be tuned. The README explains it.

### D3. Score weights and breakdown hint (2026-12-16)
- **Decision:** `score = 100 * (0.7 * budgetFit + 0.3 * recency)` when `targetBudget` is given, where `budgetFit = max(0, 1 - |price - target| / target)`. Without a target, `score = 100 * recency`.
- The score is always shown on the card (APP.md requires it), together with a short breakdown hint:
  - with a target: "Budget fit 94%, recency 9%"
  - without a target: "Based on recency only. Add a target budget to rank by price fit."
- The API returns `score`, `budgetFit` and `recency` (the latter two are `null` when not applicable), so the UI can show the breakdown and the scoring is transparent.
- The weights were not raised to compensate for the stale sample data, because that would undo D2's production-realistic intent.
- **Superseded in part by D9:** the budget-fit curve and the single 0.7 / 0.3 rule are replaced. The breakdown hint gains the budget direction and the distance.

### D4. Add recent demo listing data (2026-12-16); details accepted in D7
- **Decision:** add more recent dummy listings so the app feels real, with recency (D2) and pagination visibly working.
- **Conflict resolved:** TASK.md and CLAUDE.md now allow a clearly separated demo dataset, seeded alongside `sample_listings.json`. The ban on any other mock data or hard-coded listings stays.
- **Design direction:**
  - `sample_listings.json` stays unchanged (the official assessment data).
  - Demo data lives in a separate file (e.g. `data/demo_listings.json`).
  - Demo records store `listedDaysAgo` instead of a fixed date. The seed converts it to `listedDate = today - listedDaysAgo`, so the data stays recent after every reseed (otherwise D2 makes it go stale within weeks).
  - Demo data reaches the app only through the backend seed, the same rule as the sample data. The frontend never imports it.
  - Tests use their own small fixtures, never the demo file.

### D5. Security model: server-held API key (2026-12-16)
- **Decision:** the FastAPI `/v1` endpoints require `X-API-Key`. Only the Next.js server holds the key (server-only env vars `BACKEND_API_URL` and `BACKEND_API_KEY`), and it proxies the browser's requests through `/api/listings` and `/api/cities`. The browser never calls FastAPI and never sees the key. Still no user login.
- **Hardening included:**
  - constant-time comparison, and multiple keys for rotation
  - the backend refuses to start without a key of 32 or more characters
  - public `/health` returns only `{"status": "ok"}`
  - docs off by default, no CORS by default (a wildcard is rejected)
  - generic 500 responses, keys never logged
  - the proxy allowlists parameters and uses fixed paths, a timeout and generic 502/504 errors
  - CSP and security headers on pages, `make secret` and `make env` for key generation
- Rejected: a public `NEXT_PUBLIC_` token (no real protection), JWT and user auth (out of scope).
- Specs: `api-access-control` (change `add-listing-search-api`), `search-api-proxy` (change `add-search-ui`).

### D6. Phase 1 split into three OpenSpec changes (2026-12-16)
1. `add-listing-data`: backend scaffold, schema, ingest and duplicate merging, seed with sample and demo data, `/health`.
2. `add-listing-search-api`: search core, scoring, validation and error envelope, API-key security, `/v1/listings`, `/v1/cities`.
3. `add-search-ui`: Next.js and shadcn/ui, server-side proxy, search page, the Phase 2 Search Assistant preview (static, disabled), final README.
- Apply and archive them in this order. Each change lands its own tests and docs.

### D7. Suggested defaults accepted for Phase 1 (2026-12-16)
The user accepted the suggested defaults for the remaining open questions. They are recorded in the three changes' designs and can still be changed during review.
- **1a** Duplicate tie on `listedDate`: the `(source, id)` that sorts first wins.
- **1b** Show "Also listed on MLS_B" on merged cards: yes.
- **2** Status: return every status, with a status badge on cards. No status filter.
- **3** City matching: trimmed and case-insensitive. No fuzzy matching.
- **4** Unknown city: 400 `unknown_city`. A known city with zero results: 200 with an empty list.
- **5** Keyword: trimmed, case-insensitive substring. Wildcards are literal. A blank keyword counts as absent. The "no pets" limitation is documented.
- **6** Page past the end: 400 `page_out_of_range`. Page 1 of an empty result: 200, `totalPages` 0.
- **7** pageSize: default 6, from 1 to 50. The UI uses a fixed size.
- **8** Sort options: `relevance`, `price_asc`, `price_desc`, `newest`.
- **11** Tiebreak chain: score descending, `listedDate` descending, price ascending, `(source, id)` ascending. Ranking uses the score rounded to one decimal.
- **12** Error body `{ error: { code, message, field, details } }`. 422 for malformed, out-of-range or unknown parameters; 400 for unsatisfiable requests.
- **13** City dropdown fed by `GET /v1/cities` (through the proxy).
- **14** Filters, sort and page in the URL. Inputs are local state until Apply.
- **15** Client-side fetching through one typed client and the same-origin proxy (per D5).
- **16** A decorative neutral SVG illustration on cards (`aria-hidden`).
- **17** Frontend tests with Vitest: validation, URL mapping, the proxy, and the assistant preview.
- **19** A root `Makefile` (`setup`, `env`, `migrate`, `seed`, `dev`, `test`, `lint`, `build`). No Docker.
- **21–25** Demo data: about 40 hand-written records with `listedDaysAgo`, MLS_A/MLS_B sources with `D`-prefixed ids plus an `is_demo` flag, loaded by default with `--no-demo` to skip, and the agreed edge cases included.

### D8. Split-ready monorepo layout under `app/` (2026-12-16)
- **Decision:** every main component lives in its own folder under `app/` (`app/backend/`, the future `home-search-api`; `app/frontend/`, the future `home-search-web`). The assessment files, planning (`openspec/`) and docs stay in the root.
- **Rules:**
  - no cross-component imports or relative paths; the components talk only over the HTTP API
  - each component is self-contained (manifest, lockfile, Makefile or scripts, README, `.env.example`, `.gitignore`, tests) and runnable from its own folder
  - the root `Makefile` only delegates
- The Python package is `home_search_api`, which avoids an `app/backend/app/` path.
- **Temporary exception (user decision):** seed data stays in the root `data/` folder (`data/sample_listings.json`, `data/demo_listings.json`), and the backend reads it through `HS_SAMPLE_PATH` and `HS_DEMO_PATH`. Refactor after the MVP (see "Post-MVP refactors").
- Captured in `add-listing-data` design D-0, the change 3 design D-8, the split-readiness checks in the tasks, and `CLAUDE.md`.

### D9. Relevance v2: asymmetric budget fit, tolerance band, location proximity (2026-12-16)
- **Decision:** change `refine-relevance-scoring`. It replaces the budget-fit curve and the weights of D3. Recency (D2) stays the same.
- **Budget fit:** `delta = (price - target) / target`.
  - `fit = 1` for -3% <= delta <= 0 (the band; checked with integers).
  - Over the target: falls linearly to 0 at +30%.
  - Under the band: falls linearly to 0 at -60%.
  - Constants: `BUDGET_BAND = 0.03`, `OVER_TOLERANCE = 0.30`, `UNDER_TOLERANCE = 0.60`.
  - The API returns `budgetDelta` (signed, 3 decimals) so the card can say "12% over target".
- **Location:** a new optional `near` parameter takes a 5-digit zip or a city name (case-insensitive). It ranks and never filters.
  - The anchor is the mean latitude and longitude of all canonical listings in that zip or city, whatever the other filters are. No outside geo data.
  - `proximity = 0.5 ^ (distanceMiles / 5)`, haversine distance. The API returns `proximity` and `distanceMiles`.
  - An unknown `near` returns 400 `unknown_location`.
- **Weights per active signal** (each row sums to 1):

  | Signals | budgetFit | proximity | recency |
  |---|---|---|---|
  | none | – | – | 1.0 |
  | targetBudget | 0.7 | – | 0.3 |
  | near | – | 0.7 | 0.3 |
  | both | 0.5 | 0.3 | 0.2 |

- **Validation:** a `targetBudget` outside the given `minPrice`–`maxPrice` returns 400 `target_budget_outside_range`. The check runs right after `invalid_price_range`. The client checks it too.
- **Trade-offs:**
  - Every listing beyond a tolerance ties at fit 0, and recency and proximity order them.
  - A zip with one listing puts the anchor on that home.
  - The anchor moves slightly when the data is reseeded.
  - The recency weight was still not raised for the stale sample data (D3).
- **Checked:** `make lint test build check-secrets` passes (280 backend and 170 frontend tests).

### D10. Deploy as one self-contained Vercel project (2026-12-16)
- **Decision:** change `add-vercel-deployment`. One Vercel project with Services (beta), root `vercel.json`: `web` (`app/frontend`) is the only public service; `api` (`app/backend`) is internal, and Next.js reaches it through a service binding injected as `BACKEND_API_URL`. The API key stays required (D5); the binding hides the backend but doesn't authenticate.
- **Database:** built at deploy time by `python -m home_search_api.ingest.build_db` (migrate + seed, the backend's `[tool.vercel.scripts] build`), bundled with the function, opened read-only and immutable (`HS_DATABASE_READ_ONLY=true`). Demo dates follow the deploy date (D4). Not committed to git.
- **Proxy:** fixed paths resolve under the base URL, keeping its path prefix.
- **Uploads:** root `.vercelignore` excludes `.env*` and `*.db`. Production uses a new key, stored only in Vercel env vars.
- Rejected: two projects (public backend, two deploys; kept as the documented fallback), a committed prebuilt database (stale dates, drift), a hosted database (not needed for read-only data).

## Phase 1 acceptance check (2026-12-16)

Walked through `TASK.md` acceptance criteria 1–10 at the end of `add-search-ui`: all met, with no blocking gaps.
1. Runs locally: `make setup env migrate seed dev`, checked on a clean copy of the tree.
2. Seed loads sample plus demo data; `make seed-sample` skips the demo data.
3. Interactive filters return ranked, paginated results (browser check: apply, sort, paginate, back/forward, shared URL).
4. Client validation (inverted range, non-numbers) and server errors shown on their field (inverted range and unknown city through the URL, page out of range).
5. Reset clears the inputs and the URL, also from the no-results state.
6. Loading skeletons, a no-results state with Reset, and an error state with "Try again" (checked with the backend stopped and restarted).
7. The Search Assistant panel is visible, badged "Coming in Phase 2", and inert: no typing, no submit, no request.
8. No assistant code, route, table or data exists (only `/api/listings` and `/api/cities`, asserted by a test).
9. Responsive: sidebar from `lg`, stacked below, no horizontal scroll at 375px.
10. `make lint test build check-secrets` passes (226 backend and 141 frontend tests).

Not gaps, but worth doing next:
- Commit the browser check as an automated end-to-end suite (e.g. Playwright against a seeded backend); today it's a manual run.
- Copy text (open question 26) is written and can be refined in review.

## Ideas for later

### Duplicate matching (beyond the simple Phase 1 key)
- Coordinate check: only merge when the two coordinates are within about 50 m (haversine). This guards against identical street addresses that are far apart.
- Coordinates as a candidate filter: group by rounded lat/long first, then compare addresses. This also catches spelling variants the suffix table misses.
- Unit awareness: never merge records whose unit numbers differ, even when the coordinates match (same building, different flats).
- Attribute agreement as a confidence signal: compare bedrooms, bathrooms and sqft (e.g. merge only if they agree, or flag for review when they don't).
- Confidence score instead of a yes/no match: auto-merge above a threshold, flag for manual review in a middle band.
- Real address parsing and standardization: `usaddress` or libpostal instead of hand-written suffix and unit tables. USPS/CASS-style normalization for zip+4.
- Fuzzy string similarity (e.g. token-set ratio) on normalized addresses to catch typos.
- Source priority: a configurable trust order per feed, as an alternative or a tiebreaker to newest-wins.
- Field-level merge ("golden record"): take each field from the most trusted or freshest source instead of the whole winning record.
- Price-change history: keep the losing records' prices as a "price history" or "listed elsewhere at $X" detail.
- Re-merge on every ingest: recompute the canonical record for affected groups when new feed data arrives, and record that the merge happened.

### Security hardening (beyond Phase 1)
- Rate limiting on the proxy and the backend (per IP or per key).
- Nonce-based CSP through Next.js middleware, removing `'unsafe-inline'` for scripts.
- Per-client keys with scopes, and key expiry or audit logging.
- Real user authentication, if accounts or saved searches are ever added.

### Performance and scale
- Server-render the first results page from `searchParams` (the server already holds the key).
- Push filters into SQL `WHERE` and keep scoring in Python on the reduced set. Add indexes on price and bedrooms.
- Recompute canonical flags only for affected groups at ingest.

### Post-MVP refactors
- **Move seed data into the backend:** relocate `data/demo_listings.json` and `data/sample_listings.json` into `app/backend/data/`, point the `HS_SAMPLE_PATH` and `HS_DEMO_PATH` defaults there, and decide whether the root keeps a copy of the sample file as a reference. This removes the last cross-component reference before a repo split.
- **Generated API types:** export the backend OpenAPI schema (`app/backend/openapi.json`) and generate the frontend's TypeScript types from it, instead of mirroring them by hand. This keeps the contract in sync across separate repos.
- **Per-component CI and CLAUDE.md:** a CI workflow and a short `CLAUDE.md` per component, so each one carries its own guidance after the split.

## Future proposals
- **Phase 2: Search Assistant.** Natural-language search that maps text to the existing search filters. It needs its own exploration and proposal (scope, model or provider choice, safety, cost, evaluation). Until then, the preview stays static and disabled (spec `search-assistant-preview`).
