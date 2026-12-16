# Design

## Context

See proposal.md (Why) for the motivation and specs/ for the required behavior. Below is the current state that shapes the approach.

- **Search pipeline.** `search/service.py` loads all canonical rows (`repo.load_canonical`). It then runs the pure core `filter_listings → score(record, target_budget, today) → sort_scored → paginate`. Domain checks run in a fixed order (`invalid_price_range`, `unknown_city`, `page_out_of_range`).
- **Scoring constants** (`HALF_LIFE_DAYS`, `BUDGET_WEIGHT`, `RECENCY_WEIGHT`) are module-level names in `search/core.py`. `Scored` carries `budget_fit`, `recency` and `score`. Sorting uses the rounded score.
- **Location data is already stored.** Every `ListingRecord` has `latitude`, `longitude` and `zip`, validated at ingest and stored in the `listings` table. No migration is needed.
- **Geography of the data.** Six cities in Northern Virginia. City centers are 4.6–16 miles apart, and every listing is within 3.3 miles of its city's center.
- **Frontend.** It mirrors the contract by hand in `lib/search/types.ts`. The proxy forwards only `ALLOWED_LISTING_PARAMS`. The applied search lives in the URL (`lib/search/url.ts`), and server field errors (`error.field`) are shown on the matching input.

## Goals / Non-Goals

**Goals:**
- Keep every new rule a pure function in `search/core.py`, tested without HTTP or a database.
- Make every constant (band, tolerances, half distance, weights) a named, documented value that is easy to tune.
- Keep the score explainable in one line on a card.

**Non-Goals:**
- No external geo data (zip centroid tables, geocoding services) and no new dependency.
- No distance filter ("within 10 miles"). `near` only ranks.
- No change to the sort options or the tiebreak chain. Proximity reaches the order only through the score.
- No asymmetric or location-aware recency.

## Decisions

### 1. Budget fit: piecewise linear, asymmetric, with a band under the target
Let `delta = (price − target) / target`. Then:
- `fit = 1` for −0.03 ≤ delta ≤ 0.
- Over the target: `fit = 1 − delta / 0.30`.
- Under the band: `fit = 1 − (|delta| − 0.03) / (0.60 − 0.03)`.
- Fit is clamped at 0.

Constants: `BUDGET_BAND = 0.03`, `OVER_TOLERANCE = 0.30`, `UNDER_TOLERANCE = 0.60`. The under-target slope starts at the edge of the band, so the curve has no jump.

The band check uses integers (`price ≤ target` and `100 × (target − price) ≤ 3 × target`). A price exactly 3% under the target, as in the spec scenario, then lands in the band whatever floating-point rounding does. `budget_delta` is returned alongside the fit, rounded to 3 decimals.

- *Alternative: an asymmetric Gaussian* `exp(−(delta/σ)²)`. It gives a smooth shoulder and never reaches 0, so prices far from the target keep an order among themselves. Rejected because it's harder to explain on a card and in the README. The linear curve keeps D3's "a straight line you can reason about" property.
- *Alternative: symmetric but narrower* (for example ±40%). Rejected because it doesn't capture "over budget hurts more".

### 2. One `near` parameter, city or zip
`near` is a single string field on `ListingQuery` (max 100 characters, blank treated as absent).
- `^\d{5}$` after trimming means a zip code.
- Anything else is a city, matched with the existing `norm_city`.

There's no ambiguity, because no city name is five digits.

- *Alternative: separate `nearCity` and `nearZip` parameters.* Rejected: two inputs and URL keys for one concept, plus a rule for when both are set.

### 3. Anchor = mean coordinates of canonical listings in that city or zip
`resolve_anchor(records, near) -> Anchor | None` is a pure function in `core.py` over the canonical records the service already loads. It returns `None` when nothing matches, and the service maps that to 400 `unknown_location`.
- The anchor uses **all** canonical listings, before filters, so it doesn't move when the user changes the price or bedroom filters.
- A plain arithmetic mean of latitude and longitude is accurate enough at this scale (a few miles, far from the antimeridian).
- *Alternative: a static zip or city centroid table.* Rejected: it would be a new data source to maintain, against the project's "data only through the seed" rule. It's only worth it once the app must handle places that have no listings.

### 4. Distance and proximity
- `distance_miles(a, b)` uses the haversine formula with an Earth radius of 3958.8 miles (the `math` module only).
- `proximity = 0.5 ^ (distance / PROXIMITY_HALF_DISTANCE_MILES)` with a half distance of 5 miles, the same half-life shape as recency, so the README explains both the same way.

With 5 miles, a home in the same city scores about 0.65–1.0, a neighboring city about 0.4–0.55, and the far side of the area about 0.1–0.2. Each band stays distinct without wiping out the others.

The result carries `proximity` (3 decimals) and `distance_miles` (1 decimal). The score uses the unrounded values.

### 5. Weights as an explicit table keyed by the active signals
`WEIGHTS: dict[tuple[bool, bool], Weights]`, keyed by (has target, has near), holds the four rows from the spec. Each row sums to 1, and a unit test asserts that. `score()` looks up its row instead of branching on formulas. This replaces `BUDGET_WEIGHT` and `RECENCY_WEIGHT`.
- *Alternative: one weight per signal, normalized over the active ones.* Rejected: any fixed set of weights that gives sensible "both" values would shift the established target-only split away from 0.7 / 0.3. The table states each case directly, which is also easier to document.

### 6. Core signature and result fields
- New signature: `score(record, target_budget, anchor, today) -> Scored`.
- `Scored` gains `budget_delta`, `proximity` and `distance_miles`, all `float | None`.
- `ListingOut` gains the camelCase fields `budgetDelta`, `proximity` and `distanceMiles`. They are always present, `null` when the signal doesn't apply.
- `sort_scored` and `paginate` are unchanged.

### 7. Domain check order
`invalid_price_range` → `target_budget_outside_range` → `unknown_city` → `unknown_location` → `page_out_of_range`.
- The two range checks need no data, so they run before the database load, as `invalid_price_range` already does.
- The target check compares against whichever bounds are given.

### 8. Frontend
- **Types and URL.** `near` joins `SearchFilters`, `FilterDraft` and `FILTER_FIELDS`, so the server's `field: "near"` errors land on the input. It's added to the URL's canonical order after `targetBudget`, and to `ALLOWED_LISTING_PARAMS`.
- **Input.** A native `<input list>` with a `<datalist>` of the cities from `/api/cities`, labelled "Near (city or zip)". It's accessible and free-text, and needs no new shadcn component.
- **Validation.** `validate.ts` adds the length limit for `near`, and the rule that the target budget lies in the price range, with the error shown on `targetBudget`.
- **Card hint.** `ScoreHint` gets `budgetDelta`, `distanceMiles` and a `nearLabel`. `SearchExperience` resolves the label: the city's display name from the cities list when the applied `near` matches one, ignoring case, otherwise the zip as typed.
- **Formatting.** `format.ts` gets `formatBudgetDelta` ("5% under target", "12% over target", or "on target" when it rounds to 0%) and `formatMiles` ("2.4 mi").
- **Hint text and tooltip.** The parts are joined with "·", for example "Budget fit 88% (10% under target) · 2.4 mi from Vienna · recency 9%". The tooltip states the active weights.
- **Summary.** `AppliedFiltersSummary` shows "Near <label>".

## Risks / Trade-offs

- [Scores for existing searches change, and shared links rank differently] → This is expected for a scoring change. TODO.md D9 and the README describe the new rule, and no stored data depends on scores.
- [Listings beyond a tolerance all get budget fit 0 and tie on that part] → Recency and proximity still order them, and the tiebreak chain stays deterministic. This is documented as a trade-off.
- [A zip with a single listing puts the anchor exactly on that home (0.0 mi)] → This is correct by definition and is documented. A centroid table can come later if it matters.
- [The anchor moves slightly when the data is reseeded] → This is acceptable for a demo. It's documented with the anchor rule.
- [Behavior break: a target outside the price range used to return results and now returns 400] → The only client (the frontend) checks the same rule first and shows the server error on the field if it slips through.
- [Floating point at the band edge] → The band check uses integers (Decision 1).
- [The stale official sample data still scores low on recency] → No change from D3. Location gives those listings a second non-budget signal, but recency is deliberately not reweighted.

## Migration Plan

- No database migration and no reseed is needed.
- Deploy the backend before the frontend:
  - An old frontend talks to the new backend without problems.
  - A new frontend sending `near` to an old backend would get `unknown_parameter`.
- Rollback: revert both components. Nothing is persisted.

## Open Questions

- Tuning the band, tolerances and half distance after people use the demo. They're named constants, so changing them alters only the values in the spec scenarios, not the approach.
