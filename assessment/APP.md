# 3. The Problem: Listing Search Service

The company ingests property listings from multiple data feeds (MLS providers). Your task is to build a small full-stack search experience over a set of listings — one working application, end to end.

## Data model

Each listing is a JSON object with the fields below. A sample dataset (sample_listings.json, ~12 listings) is provided separately.

| Field | Type | Notes |
| --- | --- | --- |
| id | string | Unique per source (not necessarily unique across sources) |
| source | string | e.g. "MLS_A", "MLS_B" — the feed the listing came from |
| address | string | Free-text street address, not normalized |
| city / state / zip | string | May contain minor inconsistencies between sources |
| price | number | USD, list price |
| bedrooms | integer | |
| bathrooms | float | |
| sqft | integer | |
| latitude / longitude | float | |
| listedDate | string | ISO date — Date the listing went live |
| status | string | "active" \| "pending" \| "sold" |
| description | string | Free text, searchable |

## What to build

A user should be able to search listings through a real UI, backed by real logic you implement yourself. Specifically, your application should support:

- Filtering by minPrice, maxPrice, minBedrooms, city, and a free-text keyword matched against the description.
- A targetBudget value, used along with recency to rank results by relevance — you design the scoring; we're more interested in whether your approach is sensible and clearly explained than in one "correct" formula.
- Pagination through results, with the user able to see and move between pages.
- Real inputs for all of the above, ranked results displayed for the current page (at minimum: address, price, bedrooms, and relevance score), and reasonable loading, no-results, and error states.

Handle invalid input deliberately rather than incidentally — for example, minPrice greater than maxPrice, a pageSize of zero or less, or a city with no matches. A clear error response beats a crash, a silent empty result, or wrong data.

## Deliverables

- A working, runnable solution, wired together end to end.
- A test suite covering your core logic, including edge cases (no matches, tied scores, invalid filter values, pagination boundaries).
- A short README or comment block explaining your scoring approach and any trade-offs you made.
