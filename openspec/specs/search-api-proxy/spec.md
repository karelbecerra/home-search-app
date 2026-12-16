# search-api-proxy Specification

## Purpose

Defines the server-side boundary between the browser and the backend API. Backend credentials never reach the browser, only intended requests are forwarded, and failures are reported safely and consistently.

## Requirements

### Requirement: Browser talks only to the frontend origin
The browser SHALL fetch listing and city data only from same-origin frontend endpoints. The browser MUST NOT send requests directly to the backend API.

#### Scenario: Search from the page
- **WHEN** the user applies filters
- **THEN** the browser's network requests go only to the frontend origin, and none go to the backend address

### Requirement: Backend credentials stay on the server
The frontend server SHALL attach the backend API key to the requests it forwards. The key and the backend address MUST NOT appear in any response, page, or JavaScript bundle sent to the browser.

#### Scenario: Key absent from client assets
- **WHEN** the production build is inspected
- **THEN** no client-side JavaScript file or HTML page contains the API key value or the backend address

#### Scenario: Key attached server-side
- **WHEN** the frontend server forwards a search
- **THEN** the backend receives the configured key in the `X-API-Key` header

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

### Requirement: Backend validation errors pass through
When the backend responds with status 400 or 422, the frontend endpoint SHALL return the same status and error body, so the UI can show field-level messages.

#### Scenario: Invalid price range
- **WHEN** the backend responds 400 with code "invalid_price_range"
- **THEN** the frontend endpoint responds 400 with the same error body

### Requirement: Upstream failures are reported generically
When the backend is unreachable, answers 401 or 403, or answers with a 5xx status, the frontend endpoint SHALL respond 502 with error code "upstream_error". When the backend does not answer within the configured timeout, it SHALL respond 504 with code "upstream_timeout". Neither response may include backend details. The cause MUST be logged on the server without the key.

#### Scenario: Wrong key configured on the frontend server
- **WHEN** the backend answers the proxy with 401
- **THEN** the browser receives 502 with code "upstream_error", and the response does not mention authentication or the key

#### Scenario: Backend down
- **WHEN** the backend address refuses connections
- **THEN** the browser receives 502 with code "upstream_error"

#### Scenario: Backend too slow
- **WHEN** the backend does not respond within the timeout
- **THEN** the browser receives 504 with code "upstream_timeout"

### Requirement: Missing server configuration fails safely
When the backend address or key is not configured on the frontend server, the data endpoints SHALL respond 502 with code "upstream_error", and the server MUST log which setting is missing, without any secret values.

#### Scenario: Key not configured
- **WHEN** the frontend server runs without a backend API key and the browser requests listings
- **THEN** the response is 502 with code "upstream_error", and the server log names the missing setting

### Requirement: Data responses are not cached
Frontend data endpoints SHALL mark their responses as not cacheable.

#### Scenario: Cache header
- **WHEN** the browser receives a listing response
- **THEN** the response has `Cache-Control: no-store`

### Requirement: Security headers on pages
Every page response SHALL include a Content-Security-Policy that restricts scripts, styles, images and connections to the frontend origin (with only the minimum framework allowances), forbids framing, and sets `X-Content-Type-Options: nosniff`, a strict Referrer-Policy and a Permissions-Policy that disables camera, microphone and geolocation. The `X-Powered-By` header MUST NOT be sent.

#### Scenario: Page headers
- **WHEN** the search page is requested from the production server
- **THEN** the response includes Content-Security-Policy with `frame-ancestors 'none'` and `connect-src 'self'`, `X-Content-Type-Options: nosniff`, Referrer-Policy and Permissions-Policy headers, and no `X-Powered-By` header
