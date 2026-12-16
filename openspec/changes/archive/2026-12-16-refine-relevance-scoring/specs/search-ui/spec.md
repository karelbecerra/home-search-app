# Spec Delta

## MODIFIED Requirements

### Requirement: Filter form fields
The filter panel SHALL provide labelled, editable inputs for city (a list of available cities plus "All cities"), minimum price, maximum price, minimum bedrooms, description keyword, target budget, and near (free text for a city or zip code, with the available cities as suggestions), together with Apply Filters and Reset Filters buttons.

#### Scenario: City options come from the data
- **WHEN** the page loads
- **THEN** the city input offers "All cities" followed by the cities provided by the API

#### Scenario: Every field is labelled
- **WHEN** a screen reader user focuses any filter input
- **THEN** the input announces its visible label

#### Scenario: Near suggests cities and accepts a zip code
- **WHEN** the user focuses the near input
- **THEN** the cities provided by the API are offered as suggestions, and typing "22180" and applying runs a search with near "22180"

#### Scenario: Applied location is summarized
- **WHEN** the user applies near "22180"
- **THEN** the applied-filter summary shows "Near 22180", and the URL holds near=22180

### Requirement: Client-side validation on apply
When the user applies filters, the UI SHALL validate them before searching: prices and target budget MUST be whole non-negative numbers (target budget greater than 0), minimum bedrooms a whole number from 0 to 20, minimum price MUST NOT exceed maximum price, a target budget MUST lie within the given minimum and maximum price, and city, keyword and near MUST be at most 100 characters. Invalid input MUST show a message next to the field and MUST NOT trigger a search.

#### Scenario: Minimum price above maximum
- **WHEN** the user enters minimum price 600000 and maximum price 400000 and applies
- **THEN** a message explains that the minimum price must not exceed the maximum price, and no search request is sent

#### Scenario: Target budget outside the price range
- **WHEN** the user enters maximum price 400000 and target budget 500000 and applies
- **THEN** the target budget field shows a message that the target must lie within the price range, and no search request is sent

#### Scenario: Valid filters are applied
- **WHEN** the user enters city "Vienna" and minimum bedrooms 3 and applies
- **THEN** a search runs with those filters from page 1, and the applied-filter summary shows "Vienna" and "3+ beds"

### Requirement: Property card contents
Each result card SHALL show price, address with city, bedrooms, bathrooms, square footage, status, listed date, description, and the relevance score with a breakdown hint. The hint MUST always show recency as a percentage; with a target budget, budget fit as a percentage and how far over or under the target the price is; with a location, the distance in miles from it; and with neither, that the score is based on recency only.

#### Scenario: Card with target budget
- **WHEN** a result has score 69, budgetFit 0.94, budgetDelta -0.05 and recency 0.093
- **THEN** its card shows "Relevance 69" and a hint containing "Budget fit 94%", "5% under target" and "recency 9%"

#### Scenario: Card over target
- **WHEN** a result has budgetFit 0.6 and budgetDelta 0.12
- **THEN** its card's hint contains "12% over target"

#### Scenario: Card with location
- **WHEN** the applied near is "vienna", and a result has distanceMiles 2.4 and proximity 0.717
- **THEN** its card's hint contains "2.4 mi from Vienna", using the city's name as the API lists it

#### Scenario: Card without target budget
- **WHEN** a result has budgetFit null and distanceMiles null
- **THEN** its card's hint says the score is based on recency only and suggests adding a target budget
