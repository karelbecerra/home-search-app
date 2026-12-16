# Spec Delta

## MODIFIED Requirements

### Requirement: Only allowlisted parameters are forwarded
The listing endpoint SHALL forward only city, minPrice, maxPrice, minBedrooms, keyword, targetBudget, near, sort, page and pageSize, and MUST drop every other query parameter. Requests MUST go only to the fixed backend listing and city paths, whatever the incoming request contains.

#### Scenario: Extra parameter dropped
- **WHEN** the browser requests the listing endpoint with city=Vienna and debug=true
- **THEN** the backend receives city=Vienna and no debug parameter

#### Scenario: Location parameter forwarded
- **WHEN** the browser requests the listing endpoint with near=22180
- **THEN** the backend receives near=22180

#### Scenario: Path cannot be redirected
- **WHEN** a request tries to point the proxy at another backend path or host through its parameters
- **THEN** the proxy still calls only the fixed listing path on the configured backend
