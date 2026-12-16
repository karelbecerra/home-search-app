# Tasks

## 1. Record the decision

- [x] 1.1 Add decision D9 "Relevance v2: asymmetric budget fit, tolerance band, location proximity" to `TODO.md` under Decided. Give the constants, the weights table and the `near` rule, and say that it replaces the budget-fit part of D3. Verify that D3 points to D9 and that no open question contradicts it.

## 2. Backend: asymmetric budget fit and the weights table

- [x] 2.1 In `search/core.py`, add `BUDGET_BAND`, `OVER_TOLERANCE` and `UNDER_TOLERANCE`. Rewrite `budget_fit_of` as the piecewise curve with an integer band check (design Decision 1), and add `budget_delta_of`. Verify with new `tests/test_core_score.py` cases: 485000 → 1.0 / −0.03, 450000 → 0.877 / −0.1, 550000 → 0.667 / 0.1, 650000 → 0, 200000 → 0, 1000000 → 0.
- [x] 2.2 Replace `BUDGET_WEIGHT` and `RECENCY_WEIGHT` with the `WEIGHTS` table keyed by (has target, has near). Give `Scored` the fields `budget_delta`, `proximity` and `distance_miles`. Change the signature to `score(record, target_budget, anchor, today)`; anchor is unused until group 3. Verify with tests that every row sums to 1 and that the "Score with target budget" scenario gives 91.4. Update the existing score tests to the new values.
- [x] 2.3 Add `budget_delta` to `ListingOut` (`budgetDelta`, always present) and map it in `service._listing_out`. Verify with a `tests/test_api_search.py` case that `targetBudget=500000` returns `budgetDelta`, and that a search without it returns `null`.
- [x] 2.4 Update the budget-fit and weights parts of `app/backend/README.md` "Relevance scoring" (formula block, worked example table, design-choices bullets) and its API section. Verify that the worked example values match the tests.

## 3. Backend: location anchor and proximity

- [x] 3.1 In `search/core.py`, add `Anchor`, the pure `resolve_anchor(records, near)` (zip if `^\d{5}$`, otherwise `norm_city`, mean of all canonical coordinates), `distance_miles` (haversine, R = 3958.8) and `PROXIMITY_HALF_DISTANCE_MILES = 5`. Verify with new unit tests: a zip anchor, a city anchor ignoring case and whitespace, no match → `None`, a known distance between two coordinates, 0 at the anchor, and proximity 0.5 at 5 miles.
- [x] 3.2 Wire proximity into `score()` with the near-only and both-signals weight rows. Verify with unit tests for the spec scenarios: 85.0 for near only and 75.0 for both, plus a test that the closer listing ranks first when everything else is equal.
- [x] 3.3 Add `near` (max 100 characters, blank treated as absent) to `ListingQuery`. In `service.py`, resolve the anchor after `unknown_city` and raise 400 `unknown_location` (field `near`) when there's no match. Add `proximity` and `distanceMiles` to `ListingOut`. Verify with API tests: near 22180 and " vienna " give 200, near does not change the total, near combined with city filters only by city, near "Atlantis" and near "99999" give 400 `unknown_location`, 101 characters gives 422, and a blank near gives null fields.
- [x] 3.4 Document `near`, the anchor rule, the proximity formula, the weights table and their trade-offs (a single-listing zip, the anchor moving on reseed) in `app/backend/README.md` (Relevance scoring and API sections). Run the manual check from CLAUDE.md with `&near=22180` and verify that the documented response fields appear.

## 4. Backend: target budget within the price range

- [x] 4.1 In `service.py`, add the `target_budget_outside_range` check (400, field `targetBudget`) right after `invalid_price_range`, before the data load. Verify with API tests: maxPrice 400000 with target 500000 → 400, minPrice 600000 with target 500000 → 400, a target on a bound → 200, and an inverted range plus a target → `invalid_price_range`.
- [x] 4.2 Add the new error code to the error list in `app/backend/README.md`, and update the domain-check order in the CLAUDE.md Architecture section. Verify that `make lint` and `make test` pass in `app/backend`.

## 5. Frontend: contract, proxy and validation

- [x] 5.1 Add `near` to `ALLOWED_LISTING_PARAMS` in `lib/server/backend.ts`. Verify with a `backend.test.ts` case that `near=22180` is forwarded and unknown parameters are still dropped.
- [x] 5.2 In `lib/search/types.ts`, add `budgetDelta`, `proximity` and `distanceMiles` to `Listing`, and `near` to `SearchFilters`, `FilterDraft` and `FILTER_FIELDS`. Update `src/test/fixtures.ts`. Verify with `pnpm typecheck`.
- [x] 5.3 In `lib/search/url.ts`, add `near` to the parse and serialize logic, in canonical order after `targetBudget`. Verify with `url.test.ts` round-trip and omission cases.
- [x] 5.4 In `lib/search/validate.ts`, add the 100-character limit for `near` and the target-within-price-range rule, with the error on `targetBudget`. Verify with `validate.test.ts` cases for the spec scenarios.
- [x] 5.5 In `lib/search/format.ts`, add `formatBudgetDelta` ("5% under target", "12% over target", "on target") and `formatMiles` ("2.4 mi"). Verify with `format.test.ts` cases, including a delta that rounds to 0%.

## 6. Frontend: filter panel, summary and card

- [x] 6.1 In `FilterPanel`, add the "Near (city or zip)" input with a `<datalist>` of the API cities. Reset clears it, and server `field: "near"` errors show on it. Verify with `FilterPanel.test.tsx`: the label, the suggestions, applying "22180", Reset, and a field error.
- [x] 6.2 Add the "Near <label>" chip to `AppliedFiltersSummary`. Resolve `nearLabel` in `SearchExperience` (the city's display name from the cities list when it matches, ignoring case; otherwise the value as applied). Verify with tests that "vienna" shows as "Vienna" and that "22180" stays "22180".
- [x] 6.3 Update `ScoreHint` and `PropertyCard`: budget fit with direction, distance from the label, recency, and the recency-only text when neither signal is active. Add a tooltip that states the active weights. Verify with `PropertyCard.test.tsx` cases for the four card scenarios in the search-ui spec delta.
- [x] 6.4 Document the Near input and the new card hint in `app/frontend/README.md`, if it describes the UI. Verify that `pnpm lint`, `pnpm typecheck` and `pnpm test` pass in `app/frontend`.

## 7. Project docs

- [x] 7.1 Rewrite `RELEVANCE.md`: the new budget-fit curve with a fit table for a $500k target, the location signal, the weights table, the updated example and trade-offs (ties at fit 0, single-listing zips, the remaining recency issue with sample data). Remove the "penalized equally" trade-off. Verify that every number in it matches a backend test.
- [x] 7.2 Update the root `README.md` Relevance and Search bullets, and the CLAUDE.md Domain notes ("budget fit plus recency" becomes "budget fit, proximity and recency"). Verify that the README link to the backend section still resolves.

## 8. Integration check

- [x] 8.1 Run `make lint test build check-secrets` from the root and verify that it passes. Record the new backend and frontend test counts in the TODO.md acceptance note if it lists counts.
- [x] 8.2 With `make dev`, open the UI and search with target 500000 and near 22180. Verify that the cards show direction and distance, that a $600k+ home no longer ranks near the top, that maxPrice 400000 with target 500000 shows the field error without a request, and that the URL round-trips `near`.

## Workflow follow-up

- Archive the change with `/opsx:archive` after review, so the main specs `listing-search`, `search-api-proxy` and `search-ui` pick up the deltas.
