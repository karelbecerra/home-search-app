# Spec Delta

## MODIFIED Requirements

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

### Requirement: Result contents
Each search result SHALL include source, id, address, city, state, zip, price, bedrooms, bathrooms, sqft, listedDate, status, description, score, budgetFit, budgetDelta, recency, proximity, distanceMiles and alsoListedOn. alsoListedOn lists the other sources of the merged property, or is empty.

#### Scenario: Merged listing shows its other feed
- **WHEN** "A1" is returned, and "B7" from MLS_B shares its property
- **THEN** the result for "A1" has alsoListedOn ["MLS_B"]

#### Scenario: Score parts are always present
- **WHEN** a client searches without targetBudget and without near
- **THEN** every result contains the keys budgetFit, budgetDelta, proximity and distanceMiles, each with the value null

## ADDED Requirements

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
