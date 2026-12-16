# Proposal

## Why

The Phase 1 relevance score (D2, D3) treats a home 20% over the target budget the same as one 20% under it, and its budget-fit curve only reaches 0 at ±100% of the target. That curve is so flat that a $610k home still ranks in the top 10 for a $500k target. Buyers also care about where a home is, and every listing already carries latitude and longitude that the score ignores. This change makes the ranking closer to how a buyer thinks while keeping it simple to explain on a card and in the README.

## What Changes

- **Asymmetric budget fit.** Going over the target costs twice as much as going under it. Fit reaches 0 at 30% over or 60% under the target, instead of ±100%.
- **Tolerance band.** A price from 0 to 3% under the target counts as a perfect fit (1.0).
- **Signed budget delta.** Each result gets `budgetDelta`, the signed share of the target the price is off by (for example −0.08 or 0.12; `null` without a target). The card says "12% over your target" or "8% under your target" next to the fit.
- **New location signal.** A new optional `near` search parameter takes a city name or a 5-digit zip code. It ranks closer homes higher and excludes none.
  - The anchor point is the average coordinates of the canonical listings in that city or zip, so no outside geo data is needed.
  - `proximity = 0.5 ^ (distanceMiles / 5)`, so the value halves every 5 miles.
  - Each result gets `proximity` and `distanceMiles` (`null` without `near`). The card shows for example "2.4 mi from Vienna".
  - **Unknown `near`.** A `near` value that matches no canonical city or zip returns 400 `unknown_location`.
- **Score weights per active signal.** These replace the single 0.7 / 0.3 rule:

  | Active signals | Budget | Proximity | Recency |
  |---|---|---|---|
  | none | – | – | 1.0 |
  | targetBudget | 0.7 | – | 0.3 |
  | near | – | 0.7 | 0.3 |
  | targetBudget + near | 0.5 | 0.3 | 0.2 |

- **BREAKING (behavior): target budget must lie in the price range.** A `targetBudget` below `minPrice` or above `maxPrice` now returns 400 `target_budget_outside_range` instead of a result. The client checks this before searching.
- **UI changes.**
  - The filter panel gains a "Near (city or zip)" input, with the known cities as suggestions.
  - The applied-filter summary, the URL state and the proxy allowlist all include `near`.
  - The card hint and its tooltip explain the new parts of the score.
- **Scores change for existing searches.** The response gains fields but loses none, and the sort options and tiebreak chain stay the same.
- **Docs.** README, RELEVANCE.md, TODO.md (new decision D9, which replaces the budget part of D3) and CLAUDE.md domain notes describe the new formula and its trade-offs.

The brief's requirement is unchanged and still met: results are ranked using `targetBudget` together with recency. Location is an addition on top of it.

## Capabilities

### New Capabilities

None. The location signal is part of how listing search ranks results, so it belongs in `listing-search`.

### Modified Capabilities

- `listing-search`: these requirements change or are added:
  - Relevance score: asymmetric budget fit, tolerance band, proximity, and the weights table.
  - New: the `near` location anchor and the `unknown_location` error.
  - New: the target budget must lie in the price range.
  - Parameter validation: `near` length limit.
  - Result contents: `budgetDelta`, `proximity`, `distanceMiles`.
- `search-api-proxy`: the allowlist of forwarded parameters adds `near`.
- `search-ui`:
  - The filter form gains a Near input.
  - Client validation adds the target-in-range rule and the `near` length rule.
  - The card shows the budget direction and the distance.

## Impact

- **Backend** (`app/backend/home_search_api`):
  - `search/core.py`: budget fit, proximity, weights, `Scored` fields.
  - `search/service.py`: new domain checks and anchor resolution.
  - `search/repo.py`: canonical zips per anchor.
  - `api/schemas.py`: the `near` query field and the new response fields.
  - Tests for all of the above.
- **Database and data:** no schema or migration change. Latitude, longitude and zip are already stored.
- **Frontend** (`app/frontend/src`):
  - `lib/search/` (`types.ts`, `url.ts`, `validate.ts`, `format.ts`)
  - `lib/server/backend.ts` (allowlist)
  - `FilterPanel`, `AppliedFiltersSummary`, `ScoreHint`, `PropertyCard`
  - Tests for all of the above.
- **API contract:**
  - Additive: one parameter and three response fields.
  - One newly rejected combination: a target budget outside the price range.
- **Docs:** `README.md`, `app/backend/README.md` (section "Relevance scoring"), `RELEVANCE.md`, `TODO.md`, `CLAUDE.md`.
- **Dependencies:** none. The distance calculation is a few lines of standard-library math.
