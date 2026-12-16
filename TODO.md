# TODO: open questions

Open questions from exploring the assessment (2026-12-16). Each one has a suggested default; a question stays open until it is confirmed. When one is answered, move it to **Decided** with the answer.

Sources: `TASK.md`, `APP.md`, `sample_listings.json`, `home-search-demo.html`.

## Open

### Data and identity
1. **Duplicate-handling follow-ups** (the main question is decided, see D1):
   - 1a. Tiebreak when duplicate records share the same `listedDate`. Suggested: `(source, id)` ascending.
   - 1b. Show an "Also listed on MLS_B" hint on cards that merge duplicates? Suggested: yes (cheap, because the group size is already known).
2. **Status.** The data has `active`, `pending` and `sold`, but no status filter is required. Should results include all statuses, active only, or active plus pending?
   - Suggested default: return every status and show a status badge on each card. A status filter stays out of scope unless requested.
3. **City normalization.** The brief says cities "may contain minor inconsistencies" (the sample data is clean). Should matching be case- and whitespace-insensitive?
   - Suggested default: yes. Trim the value and match case-insensitively. No fuzzy matching.

### Search semantics
4. **"City with no matches".** Should an unknown city be a 400 error or a 200 with an empty list?
   - Suggested default: a city not in the dataset returns 400 with a clear message. A known city whose other filters remove every result returns 200 with an empty list, and the UI shows the no-results state.
5. **Keyword matching.** Substring or whole word? For several words: an exact phrase, or all words in any order? Note that "pets" matches "no pets".
   - Suggested default: case-insensitive substring match of the trimmed phrase. The README notes the negation limitation.
6. **Page past the end** (`page > totalPages`): error, empty list, or clamp to the last page?
   - Suggested default: return 400 with a clear message. Page 1 of an empty result is valid and returns 200 with `totalPages = 0`.
7. **pageSize.** Fixed or user-selectable? What default and maximum?
   - Suggested default: default 6 (the grid fits it), maximum 50, and the API rejects values of 0 or less and values over 50. The UI uses a fixed size.
8. **Price sort direction.** Low to high only, or both directions?
   - Suggested default: two options, "Price: low to high" and "Price: high to low". Otherwise follow TASK.md strictly (Relevance / Price / Newest), with Price meaning low to high.

### Scoring
9. *(Decided, see D2.)*
10. *(Decided, see D3.)*
11. **Tiebreak order.**
    - Suggested default: score descending, then `listedDate` descending, then price ascending, then `(source, id)` ascending.

11b. *(Decided, see D3.)*

### Demo data (direction decided in D4, details open)
21. **Size and coverage.** How many demo listings, and which cities?
    - Suggested default: about 40 listings across the 6 sample cities (enough for several pages per city), prices about $300k–$900k, 1–5 bedrooms.
22. **Source label.** Should demo listings use their own source (e.g. `DEMO`), or look like the real feeds (`MLS_A` / `MLS_B`)?
    - Suggested default: `MLS_A` / `MLS_B`, so cross-feed duplicates can be demonstrated, plus an `is_demo` marker (a column or a separate file) so the data can be told apart and removed. Alternative: a `DEMO` source, which is more honest but can't show cross-feed merging.
23. **Built in or optional.** Should the seed load demo data by default or only behind a flag?
    - Suggested default: loaded by default for a nice local demo; `--no-demo` (or `--sample-only`) loads only the official `sample_listings.json`. Tests never depend on demo data.
24. **Static or generated.** Hand-written JSON, or a generator script with a fixed random seed?
    - Suggested default: hand-written JSON with `listedDaysAgo` (easy to review, with realistic descriptions). A generator can come later.
25. **Edge cases to include deliberately.** Suggested: 2–3 cross-feed duplicate pairs (including a unit/apartment pair at the same coordinates), pending and sold listings, an exact score tie, a listing listed today (age 0), and keywords such as Metro, garage, pool and yard.

### API and validation
12. **Error response shape.** Keep FastAPI's default 422 body, or use a custom envelope?
    - Suggested default: one consistent body, `{ "error": { "code", "message", "field" } }`, with status 400 for domain errors and 422 for type errors also mapped to that body, so the UI can show field-level messages.
13. **City options in the UI.** A free-text input, or a dropdown fed by a `GET /cities` endpoint?
    - Suggested default: a dropdown from `GET /cities` for better UX. The API still validates the city.

### Frontend
14. **URL state.** Should filters, sort and page live in the query string, so searches can be shared and the back button works?
    - Suggested default: yes, kept in the URL. Inputs stay as local React state until Apply.
15. **Data fetching.** Client-side fetch, or Next.js server components?
    - Suggested default: client-side fetch through one typed API client, which makes the loading and error states explicit and simple.
16. **Card imagery.** The data has no photos. Use the demo's neutral SVG house illustration, or no image?
    - Suggested default: a decorative neutral illustration, marked `aria-hidden`.
17. **Frontend tests.** Required, or are backend tests enough for the assessment?
    - Suggested default: backend pytest is required. On the frontend, a few Vitest tests for the validation helper only.

### Delivery
18. **Timebox or deadline** for the assessment? This decides how much polish goes in beyond the requirements.
19. **One-command run.** Is a root `Makefile` (or `docker compose`) expected, or are separate frontend and backend instructions enough?
    - Suggested default: a root `Makefile` with `setup`, `seed`, `dev`, `test` and `build` targets, and no Docker.
20. **How the work is split.** Four changes (listing-data, listing-search, search-ui, assistant-preview with README), or combine data and search into one backend slice?
    - Suggested default: four small changes, one pull request each.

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

### D4. Add recent demo listing data (2026-12-16), details open (questions 21–25)
- **Decision:** add more recent dummy listings so the app feels real, with recency (D2) and pagination visibly working.
- **Conflict resolved:** TASK.md and CLAUDE.md now allow a clearly separated demo dataset, seeded alongside `sample_listings.json`. The ban on any other mock data or hard-coded listings stays.
- **Design direction:**
  - `sample_listings.json` stays unchanged (the official assessment data).
  - Demo data lives in a separate file (e.g. `data/demo_listings.json`).
  - Demo records store `listedDaysAgo` instead of a fixed date. The seed converts it to `listedDate = today - listedDaysAgo`, so the data stays recent after every reseed (otherwise D2 makes it go stale within weeks).
  - Demo data reaches the app only through the backend seed, the same rule as the sample data. The frontend never imports it.
  - Tests use their own small fixtures, never the demo file.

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
