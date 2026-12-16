# listing-search Specification

## Purpose

Defines how clients search the canonical listings: filters, relevance scoring, sorting, pagination, the selectable city list, and how invalid search input is reported.

## Requirements

### Requirement: Search covers canonical listings only
The listing search SHALL return only canonical listing records (one per property). Records that are not canonical MUST NOT appear in results or counts. Listings of every status MUST be included, and each result MUST carry its status.

#### Scenario: Merged duplicate appears once
- **WHEN** a client searches with no filters, and "A5" (canonical) and "B11" (not canonical) share a property
- **THEN** "A5" appears in the results, "B11" does not, and the total counts the property once

#### Scenario: Pending listing is returned
- **WHEN** a client searches with no filters, and the canonical listing "A7" has status "pending"
- **THEN** "A7" appears in the results with status "pending"

### Requirement: Filter by city
The search SHALL accept an optional city and return only listings whose city equals it, ignoring letter case and surrounding whitespace.

#### Scenario: Case-insensitive city
- **WHEN** a client searches with city " vienna "
- **THEN** every result has city "Vienna" (ignoring case), and no listing from another city is returned

### Requirement: Unknown city is rejected
When the city does not match the city of any canonical listing, the search SHALL respond with status 400 and error code "unknown_city", instead of an empty result.

#### Scenario: City not in the data
- **WHEN** a client searches with city "Atlantis"
- **THEN** the response status is 400, the error code is "unknown_city" and the error field is "city"

#### Scenario: Known city with no matches after other filters
- **WHEN** a client searches with city "Manassas" and minBedrooms 5, and no Manassas listing has 5 or more bedrooms
- **THEN** the response status is 200 with an empty list, total 0 and totalPages 0

### Requirement: Filter by price range
The search SHALL accept optional whole-dollar minPrice and maxPrice and return only listings whose price is at least minPrice and at most maxPrice (both inclusive).

#### Scenario: Inclusive bounds
- **WHEN** a client searches with minPrice 450000 and maxPrice 470000
- **THEN** listings priced exactly 450000 and 470000 are included, and none outside the range are returned

### Requirement: Minimum price must not exceed maximum price
When both are given and minPrice is greater than maxPrice, the search SHALL respond with status 400 and error code "invalid_price_range".

#### Scenario: Inverted range
- **WHEN** a client searches with minPrice 600000 and maxPrice 400000
- **THEN** the response status is 400 and the error code is "invalid_price_range"

#### Scenario: Equal bounds are valid
- **WHEN** a client searches with minPrice 470000 and maxPrice 470000
- **THEN** the response status is 200, and only listings priced exactly 470000 are returned

### Requirement: Filter by minimum bedrooms
The search SHALL accept an optional minBedrooms and return only listings with at least that many bedrooms.

#### Scenario: Minimum bedrooms
- **WHEN** a client searches with minBedrooms 4
- **THEN** every result has 4 or more bedrooms

### Requirement: Filter by description keyword
The search SHALL accept an optional keyword and return only listings whose description contains it as a case-insensitive substring, after trimming surrounding whitespace. Wildcard characters in the keyword (such as "%" and "_") MUST match only themselves. A keyword that is empty after trimming MUST be treated as absent.

#### Scenario: Keyword match ignores case
- **WHEN** a client searches with keyword "metro"
- **THEN** listings whose description contains "Metro" are returned, and listings without it are not

#### Scenario: Wildcard characters are literal
- **WHEN** a client searches with keyword "%"
- **THEN** only listings whose description contains a literal "%" are returned

#### Scenario: Blank keyword is ignored
- **WHEN** a client searches with keyword "   "
- **THEN** the results are the same as a search without a keyword

### Requirement: Relevance score
Each result SHALL carry a score from 0 to 100, rounded to one decimal place and computed at request time, as 100 × the weighted sum of the signals that apply (see "Score weights"): recency always, budgetFit only with targetBudget, and proximity only with near. recency is 0.5^(ageDays/30), where ageDays is the current UTC date minus listedDate in days, with a minimum of 0. The score MUST be computed from unrounded signal values.

#### Scenario: Score with target budget
- **WHEN** today is 2026-12-16, a listing priced 450000 was listed on 2026-12-16, and the client searches with targetBudget 500000 and no near
- **THEN** that listing has budgetFit 0.877, budgetDelta -0.1, recency 1.0, proximity null and score 91.4

#### Scenario: Score without target budget
- **WHEN** today is 2026-12-16, a listing was listed on 2026-11-16, and neither targetBudget nor near is given
- **THEN** that listing has budgetFit null, budgetDelta null, proximity null, distanceMiles null, recency 0.5 and score 50.0

#### Scenario: Price far from the target
- **WHEN** a listing is priced 1000000 and the targetBudget is 500000
- **THEN** that listing's budgetFit is 0

#### Scenario: Future listed date
- **WHEN** a listing's listedDate is after the current UTC date
- **THEN** its recency is 1.0

### Requirement: Sorting
The search SHALL accept a sort of "relevance" (the default, by score descending), "price_asc", "price_desc" or "newest" (by listedDate descending). Results with equal sort values MUST be ordered by the remaining keys from this chain: score descending, listedDate descending, price ascending, then (source, id) ascending. That gives a fully deterministic order.

#### Scenario: Tied scores are ordered deterministically
- **WHEN** two results have the same score and the same listedDate, and are priced 500000 and 480000
- **THEN** with sort "relevance", the 480000 listing comes first, and repeated requests return the same order

#### Scenario: Price ascending
- **WHEN** a client searches with sort "price_asc"
- **THEN** results are ordered from lowest to highest price

#### Scenario: Newest first
- **WHEN** a client searches with sort "newest"
- **THEN** results are ordered from the most recent listedDate to the oldest

### Requirement: Pagination
The search SHALL accept page (default 1, minimum 1) and pageSize (default 6, from 1 to 50) and return the requested slice of the sorted results, together with page, pageSize, total and totalPages.

#### Scenario: Last partial page
- **WHEN** 14 listings match and a client requests page 3 with pageSize 6
- **THEN** 2 listings are returned, with total 14 and totalPages 3

#### Scenario: Page past the end
- **WHEN** 14 listings match and a client requests page 4 with pageSize 6
- **THEN** the response status is 400 and the error code is "page_out_of_range"

#### Scenario: First page of an empty result
- **WHEN** no listings match and a client requests page 1
- **THEN** the response status is 200 with an empty list, total 0 and totalPages 0

#### Scenario: Non-positive page size
- **WHEN** a client requests pageSize 0
- **THEN** the response status is 422, the error code is "invalid_parameter" and the error field is "pageSize"

### Requirement: Parameter validation
The search SHALL respond with status 422 and error code "invalid_parameter", naming the field, when a parameter has the wrong type or is out of range. The ranges are: prices 0 to 100000000, targetBudget 1 to 100000000, minBedrooms 0 to 20, city, keyword and near at most 100 characters, and sort one of the four values. An unrecognized parameter MUST be rejected with code "unknown_parameter".

#### Scenario: Non-numeric price
- **WHEN** a client searches with minPrice "abc"
- **THEN** the response status is 422, the error code is "invalid_parameter" and the field is "minPrice"

#### Scenario: Negative bedrooms
- **WHEN** a client searches with minBedrooms -1
- **THEN** the response status is 422 and the field is "minBedrooms"

#### Scenario: Misspelled parameter
- **WHEN** a client searches with "minprice=100000"
- **THEN** the response status is 422, the error code is "unknown_parameter" and the field is "minprice"

#### Scenario: Location text too long
- **WHEN** a client searches with a near value of 101 characters
- **THEN** the response status is 422, the error code is "invalid_parameter" and the field is "near"

### Requirement: Error response format
Every error response from the API SHALL be JSON of the form {"error": {"code", "message", "field", "details"}}. Here message is human-readable, field is the offending parameter or null, and details lists every field error when there are several.

#### Scenario: Several invalid parameters
- **WHEN** a client searches with minPrice "abc" and pageSize 0
- **THEN** the response status is 422, and details contains one entry for "minPrice" and one for "pageSize"

### Requirement: Result contents
Each search result SHALL include source, id, address, city, state, zip, price, bedrooms, bathrooms, sqft, listedDate, status, description, score, budgetFit, budgetDelta, recency, proximity, distanceMiles and alsoListedOn. alsoListedOn lists the other sources of the merged property, or is empty.

#### Scenario: Merged listing shows its other feed
- **WHEN** "A1" is returned, and "B7" from MLS_B shares its property
- **THEN** the result for "A1" has alsoListedOn ["MLS_B"]

#### Scenario: Score parts are always present
- **WHEN** a client searches without targetBudget and without near
- **THEN** every result contains the keys budgetFit, budgetDelta, proximity and distanceMiles, each with the value null

### Requirement: City list
The API SHALL provide the list of distinct cities of canonical listings, sorted alphabetically, with one entry per city regardless of letter case or surrounding whitespace.

#### Scenario: Cities from the sample data
- **WHEN** only the sample dataset is seeded and a client requests the city list
- **THEN** the response is ["Chantilly", "Fairfax", "Manassas", "Reston", "Springfield", "Vienna"]

### Requirement: Score weights
The score SHALL weight the active signals as follows. No targetBudget and no near: recency 1.0. targetBudget only: budgetFit 0.7, recency 0.3. near only: proximity 0.7, recency 0.3. Both targetBudget and near: budgetFit 0.5, proximity 0.3, recency 0.2.

#### Scenario: Location without target budget
- **WHEN** a listing has proximity 1.0 and recency 0.5, and the client searches with near but no targetBudget
- **THEN** that listing's score is 85.0

#### Scenario: Target budget and location together
- **WHEN** a listing has budgetFit 1.0, proximity 0.5 and recency 0.5, and the client searches with both targetBudget and near
- **THEN** that listing's score is 75.0

### Requirement: Budget fit
With targetBudget, budgetFit SHALL follow from the signed delta (price − targetBudget) / targetBudget. It is 1.0 when the delta is from −0.03 to 0, both inclusive. Above 0 it falls linearly to 0 at +0.30. Below −0.03 it falls linearly to 0 at −0.60. It MUST never be below 0. budgetFit and budgetDelta (the signed delta) MUST be rounded to three decimals, and both MUST be null without targetBudget.

#### Scenario: Slightly under target is a perfect fit
- **WHEN** the targetBudget is 500000 and a listing is priced 485000
- **THEN** that listing's budgetFit is 1.0 and its budgetDelta is -0.03

#### Scenario: Over target costs more than under
- **WHEN** the targetBudget is 500000, and two listings are priced 450000 and 550000
- **THEN** the 450000 listing has budgetFit 0.877 and budgetDelta -0.1, and the 550000 listing has budgetFit 0.667 and budgetDelta 0.1

#### Scenario: Far over target
- **WHEN** the targetBudget is 500000 and a listing is priced 650000
- **THEN** that listing's budgetFit is 0 and its budgetDelta is 0.3

#### Scenario: Far under target
- **WHEN** the targetBudget is 500000 and a listing is priced 200000
- **THEN** that listing's budgetFit is 0 and its budgetDelta is -0.6

### Requirement: Location anchor
The search SHALL accept an optional near, trimmed of surrounding whitespace. Five digits name a zip code; any other text names a city, matched ignoring letter case. The anchor point is the mean latitude and mean longitude of all canonical listings with that zip or city, whatever the other filters are. near MUST NOT exclude any listing, and a near that is empty after trimming MUST be treated as absent.

#### Scenario: Zip code anchor
- **WHEN** a client searches with near "22180"
- **THEN** the response status is 200, and each result's distanceMiles is measured from the mean coordinates of the canonical listings with zip 22180

#### Scenario: City anchor
- **WHEN** a client searches with near " vienna "
- **THEN** the response status is 200, and each result's distanceMiles is measured from the mean coordinates of the canonical listings in Vienna

#### Scenario: Location does not filter
- **WHEN** a client searches with near "Vienna" and no other filters
- **THEN** the total equals the total of a search without any parameters, and listings from other cities are included

#### Scenario: Location combined with a city filter
- **WHEN** a client searches with city "Fairfax" and near "22180"
- **THEN** only Fairfax listings are returned, each with its distance from the 22180 anchor

#### Scenario: Blank location is ignored
- **WHEN** a client searches with near "   "
- **THEN** the results are the same as a search without near, and proximity and distanceMiles are null

### Requirement: Unknown location is rejected
When near matches no zip and no city of any canonical listing, the search SHALL respond with status 400, error code "unknown_location" and error field "near", instead of a result.

#### Scenario: City not in the data
- **WHEN** a client searches with near "Atlantis"
- **THEN** the response status is 400, the error code is "unknown_location" and the error field is "near"

#### Scenario: Zip code not in the data
- **WHEN** a client searches with near "99999"
- **THEN** the response status is 400, the error code is "unknown_location" and the error field is "near"

### Requirement: Location proximity
With near, each result SHALL carry distanceMiles, the great-circle distance in miles from the listing's coordinates to the anchor, rounded to one decimal, and proximity = 0.5^(distanceMiles/5), rounded to three decimals and computed from the unrounded distance. Without near, both MUST be null.

#### Scenario: Listing at the anchor
- **WHEN** a listing's coordinates equal the anchor point
- **THEN** its distanceMiles is 0.0 and its proximity is 1.0

#### Scenario: Proximity halves every 5 miles
- **WHEN** a listing is 5.0 miles from the anchor
- **THEN** its proximity is 0.5

#### Scenario: Closer listing ranks higher
- **WHEN** two listings have the same price and listedDate, one is 1 mile and the other 8 miles from the anchor, and the client searches with near and sort "relevance"
- **THEN** the listing 1 mile away comes first

### Requirement: Target budget must lie within the price range
When targetBudget is given together with minPrice or maxPrice, and targetBudget is below minPrice or above maxPrice, the search SHALL respond with status 400, error code "target_budget_outside_range" and error field "targetBudget". The minPrice and maxPrice check ("invalid_price_range") MUST be applied first.

#### Scenario: Target above the maximum price
- **WHEN** a client searches with maxPrice 400000 and targetBudget 500000
- **THEN** the response status is 400, the error code is "target_budget_outside_range" and the error field is "targetBudget"

#### Scenario: Target below the minimum price
- **WHEN** a client searches with minPrice 600000 and targetBudget 500000
- **THEN** the response status is 400 and the error code is "target_budget_outside_range"

#### Scenario: Target on a bound is valid
- **WHEN** a client searches with minPrice 500000, maxPrice 600000 and targetBudget 500000
- **THEN** the response status is 200

#### Scenario: Inverted range is reported first
- **WHEN** a client searches with minPrice 600000, maxPrice 400000 and targetBudget 500000
- **THEN** the response status is 400 and the error code is "invalid_price_range"
