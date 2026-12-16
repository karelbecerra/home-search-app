The relevance rules come from `TODO.md` decisions D2 (recency) and D9 (budget fit, location, weights; D9 replaces the budget part of D3). They're implemented in [core.py](../app/backend/home_search_api/search/core.py) and explained in the [backend README](../app/backend/README.md#relevance-scoring). The code matches the decisions.

## What the brief asks for
Results are ranked using `targetBudget` together with how recently each home was listed. The formula is ours to design; it only needs to be sensible and explained in the README ([APP.md:29](APP.md#L29), [TASK.md:25](TASK.md#L25)). Location is an extra signal on top of that.

## The formula
**Recency** (D2): `recency = 0.5 ^ (ageDays / 30)`
- `ageDays` is today (UTC) minus `listedDate`, so the value halves every 30 days.
- A listing dated in the future counts as listed today, so its recency is 1.0.

**Budget fit** (D9): based on `budgetDelta = (price − target) / target`
- 1.0 from 3% under the target up to the target itself (the band).
- Over the target it drops in a straight line to 0 at 30% over.
- Under the band it drops in a straight line to 0 at 60% under.
- So going over the budget costs twice as much as going under it.

| Price (target $500,000) | budgetDelta | budgetFit |
|---|---|---|
| $485,000 – $500,000 | −0.03 – 0 | 1.0 |
| $450,000 | −0.1 | 0.877 |
| $400,000 | −0.2 | 0.702 |
| $200,000 or less | −0.6 or less | 0 |
| $550,000 | 0.1 | 0.667 |
| $600,000 | 0.2 | 0.333 |
| $650,000 or more | 0.3 or more | 0 |

**Location** (D9): optional `near`, a city name or a 5-digit zip
- The anchor is the average latitude and longitude of all our listings in that city or zip. No outside geo data is used.
- `proximity = 0.5 ^ (distanceMiles / 5)`, so the value halves every 5 miles.
- `near` only ranks; it never hides a listing. Use `city` to restrict results to one city.
- A city or zip with no listings returns 400 `unknown_location`.

**Score, from 0 to 100:** `100 ×` the weighted sum of the signals that apply.
| Signals | Budget fit | Proximity | Recency |
|---|---|---|---|
| none | – | – | 1.0 |
| `targetBudget` | 0.7 | – | 0.3 |
| `near` | – | 0.7 | 0.3 |
| both | 0.5 | 0.3 | 0.2 |

- The band, the tolerances, the 5-mile half distance, the weights and `HALF_LIFE_DAYS` are named constants at the top of `core.py`.
- The score is computed from the unrounded parts, rounded to 1 decimal place, and sorting uses that rounded value. `budgetFit`, `budgetDelta`, `proximity` and `recency` are rounded to 3 decimals, `distanceMiles` to 1.
- Filters (city, price range, bedrooms, keyword) only decide which listings are included. They don't change the score.
- A `targetBudget` outside the given `minPrice`–`maxPrice` returns 400 `target_budget_outside_range`.

**Examples** (today 2026-12-16):
- Target $500,000, price $450,000, listed today: budgetFit 0.877 and recency 1.0, so the score is 100 × (0.614 + 0.3) = **91.4**.
- Same target, price $550,000, listed today: budgetFit 0.667, score **76.7**. Being 10% over costs 14.7 points more than being 10% under.
- `near` only, a home at the anchor listed 30 days ago: proximity 1.0 and recency 0.5, so the score is 100 × (0.7 + 0.15) = **85.0**.
- Target and `near`, price on target, 5 miles away, listed 30 days ago: 100 × (0.5 + 0.15 + 0.1) = **75.0**.

## Deterministic tiebreak for "Relevance"
Listings are ordered by:
1. Higher score
2. Newer `listedDate`
3. Lower price
4. `source`, then `id` (together, the listing's unique identity)

The other sort options (price ↑ or ↓, newest) fall back to the same chain after their own main key. Proximity only affects the order through the score.

## Transparency
- The API returns `score`, `budgetFit`, `budgetDelta`, `recency`, `proximity` and `distanceMiles`. The budget fields are `null` without a target, and the location fields are `null` without `near`.
- Each card shows the score with a short explanation of the parts that apply, for example "Budget fit 88% (10% under target) · 2.4 mi from Vienna · recency 9%". Without a target or a location it says: "Based on recency only. Add a target budget or a location to rank by price fit or distance."
- The tooltip on each card states the weights in use.

## Trade-offs to keep in mind
- **Scores change every day.** They're calculated at search time from today's date and never stored. With recency alone the order stays the same, because every listing ages at the same rate. With a target or a location, the balance with recency shifts over time.
- **Everything beyond a tolerance ties at budget fit 0.** A home 35% over and one 80% over both get 0, so recency and proximity decide between them, then the tiebreak chain.
- **The anchor comes from our own listings.**
  - A zip with only one listing puts the anchor on that home, so it shows 0.0 mi.
  - The anchor moves slightly when the data is reseeded.
  - A place with no listings can't be used as an anchor. A zip-centroid table would fix this if it ever matters.
- **The official sample data is old.** Those listings are from August–September 2026, so their recency is only about 0.04–0.09.
  - We deliberately didn't raise the recency weight to make up for this (D3).
  - The 42 demo listings are always recent, so recency visibly affects the ranking.
- **The constants are starting values.** The band, tolerances and half distance are easy to tune. Changing them changes the numbers above, not the approach.
