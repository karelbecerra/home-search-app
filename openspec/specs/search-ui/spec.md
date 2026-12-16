# search-ui Specification

## Purpose

Defines the traditional home-search page users interact with: the filter form and its validation, shareable search state, ranked and paginated results, the loading, empty and error states, and the responsive layout.

## Requirements

### Requirement: Page structure
The search page SHALL show a header with the application name "Home Search", a page title with a short description, a filter panel, and a results area. On wide screens the filter panel MUST sit in a left sidebar beside the results. On narrow screens all sections MUST stack vertically, without horizontal scrolling.

#### Scenario: Desktop layout
- **WHEN** the page is viewed at a width of 1280px
- **THEN** the filter panel is a left sidebar and the results area is to its right

#### Scenario: Mobile layout
- **WHEN** the page is viewed at a width of 375px
- **THEN** the sections are stacked vertically and the page does not scroll horizontally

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

### Requirement: Server validation errors are shown
When the API rejects a search, the UI SHALL show the API's message. When the error names a field, the message MUST be shown next to that field.

#### Scenario: API rejects a parameter
- **WHEN** the API responds 400 with code "unknown_city" and field "city"
- **THEN** the city field shows the API's message, and the results area does not show stale results as current

### Requirement: Reset filters
Reset Filters SHALL clear every filter input and any validation messages, and show unfiltered results from page 1 with the default sort.

#### Scenario: Reset after filtering
- **WHEN** the user has applied city "Vienna" and then presses Reset Filters
- **THEN** all inputs are empty, the summary shows no filters, and the results are unfiltered

### Requirement: Search state lives in the URL
The applied filters, sort and page SHALL be stored in the page URL. Loading a URL MUST restore that search, and the browser back button MUST return to the previous search. Typing in the inputs MUST NOT change the URL until filters are applied.

#### Scenario: Shared link
- **WHEN** a user opens a URL with city=Vienna, sort=price_asc and page=2
- **THEN** the form shows Vienna, the sort shows "Price: low to high", and page 2 of those results is displayed

#### Scenario: Back button
- **WHEN** the user applies one search, then another, then presses back
- **THEN** the first search's filters and results are restored

### Requirement: Results heading and sorting
The results area SHALL show a heading with the total number of matching listings, and a sort control offering "Relevance", "Price: low to high", "Price: high to low" and "Newest". Changing the sort MUST rerun the search from page 1 with the same applied filters.

#### Scenario: Change sort
- **WHEN** the user is on page 2 and selects "Newest"
- **THEN** page 1 of the same filtered results is shown, newest first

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

### Requirement: Merged listing hint
A card for a listing that also appears in other feeds SHALL name those feeds.

#### Scenario: Also listed elsewhere
- **WHEN** a result has alsoListedOn ["MLS_B"]
- **THEN** its card shows "Also listed on MLS_B"

### Requirement: Pagination controls
The results area SHALL show pagination controls with the current page and total pages, and let the user move to the previous and next page. Previous MUST be disabled on the first page, Next MUST be disabled on the last page, and the controls MUST be hidden when there are no results.

#### Scenario: Move to next page
- **WHEN** the user is on page 1 of 3 and presses Next
- **THEN** page 2 is shown and the controls read "Page 2 of 3"

#### Scenario: Boundaries
- **WHEN** the user is on the last page
- **THEN** Next is disabled

### Requirement: Loading state
While a search is in progress, the results area SHALL show placeholder cards shaped like the result layout, and MUST tell assistive technology that results are loading. A newer search MUST supersede an older one still in progress, so stale results never replace newer ones.

#### Scenario: Slow response
- **WHEN** a search takes longer than the time it takes to render
- **THEN** placeholder cards are shown until the results arrive

#### Scenario: Superseded search
- **WHEN** the user applies search A and then search B before A completes
- **THEN** only search B's results are displayed

### Requirement: No-results state
When a search returns no listings, the results area SHALL show a clear message that nothing matched, and an action to reset the filters.

#### Scenario: Nothing matches
- **WHEN** a search returns total 0
- **THEN** a no-results message and a Reset Filters action are shown, and the pagination controls are hidden

### Requirement: Error state
When results cannot be loaded because of a network, timeout or server error, the results area SHALL show an error message and a retry action, without technical details.

#### Scenario: Backend unavailable
- **WHEN** the search request fails with status 502
- **THEN** an error message with a "Try again" action is shown, and retrying repeats the same search

### Requirement: Accessibility basics
The page SHALL use semantic landmarks (header, main, a search form region, a results region), give every interactive control a keyboard focus indicator, and announce changes to the result count to assistive technology.

#### Scenario: Keyboard only
- **WHEN** a keyboard-only user tabs through the page
- **THEN** every filter, sort and pagination control can be reached and shows a visible focus indicator
