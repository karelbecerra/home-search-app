# Spec Delta

## MODIFIED Requirements

### Requirement: Only allowlisted parameters are forwarded
The listing endpoint SHALL forward only city, minPrice, maxPrice, minBedrooms, keyword, targetBudget, near, sort, page and pageSize, and MUST drop every other query parameter. Requests MUST go only to the fixed backend listing and city paths, whatever the incoming request contains. The fixed paths SHALL resolve under the configured backend base URL, keeping any path prefix it has.

#### Scenario: Extra parameter dropped
- **WHEN** the browser requests the listing endpoint with city=Vienna and debug=true
- **THEN** the backend receives city=Vienna and no debug parameter

#### Scenario: Location parameter forwarded
- **WHEN** the browser requests the listing endpoint with near=22180
- **THEN** the backend receives near=22180

#### Scenario: Path cannot be redirected
- **WHEN** a request tries to point the proxy at another backend path or host through its parameters
- **THEN** the proxy still calls only the fixed listing path on the configured backend

#### Scenario: Base URL with a path prefix
- **WHEN** the configured backend base URL is `https://internal.example/svc/api` (with or without a trailing slash)
- **THEN** the proxy calls `https://internal.example/svc/api/v1/listings` for a listing search

#### Scenario: Base URL without a path
- **WHEN** the configured backend base URL is `http://127.0.0.1:8000`
- **THEN** the proxy calls `http://127.0.0.1:8000/v1/listings` for a listing search
