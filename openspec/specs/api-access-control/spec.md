# api-access-control Specification

## Purpose

Defines how clients authenticate to the backend API with server-held API keys, which endpoints are public, and the hardening rules that keep the API from exposing data or internals to unauthenticated callers.

## Requirements

### Requirement: API key required for data endpoints
Every versioned API endpoint (under `/v1`) SHALL require an `X-API-Key` request header whose value equals one of the configured API keys. A request with a missing or non-matching key MUST receive status 401 with error code "unauthorized". The response MUST NOT say whether the key was missing or wrong.

#### Scenario: Missing key
- **WHEN** a client requests `/v1/listings` without an `X-API-Key` header
- **THEN** the response status is 401, the error code is "unauthorized", and no listing data is returned

#### Scenario: Wrong key
- **WHEN** a client requests `/v1/cities` with an `X-API-Key` that is not configured
- **THEN** the response status is 401 with the same error body as a missing key

#### Scenario: Valid key
- **WHEN** a client requests `/v1/listings` with a configured `X-API-Key`
- **THEN** the request is processed normally

### Requirement: Multiple keys for rotation
The backend SHALL accept a list of valid API keys, so a new key can be introduced before an old one is removed.

#### Scenario: Old and new key both valid during rotation
- **WHEN** two keys are configured and a client uses either of them
- **THEN** both requests are authenticated

### Requirement: Strong key configuration is enforced
The backend MUST refuse to start when no API key is configured or when any configured key is shorter than 32 characters, and report the configuration problem without printing key values.

#### Scenario: No key configured
- **WHEN** the backend starts with no API key configured
- **THEN** startup fails with a message naming the missing setting

#### Scenario: Weak key configured
- **WHEN** the backend starts with a 10-character API key
- **THEN** startup fails, and the message does not contain the key value

### Requirement: Public health endpoint reveals nothing sensitive
The health endpoint SHALL remain accessible without an API key, and its response MUST contain only the service status. It MUST NOT include versions, configuration, paths or data counts.

#### Scenario: Health without key
- **WHEN** a client requests the health endpoint without an `X-API-Key` header
- **THEN** the response status is 200 and the body is exactly {"status": "ok"}

### Requirement: API documentation is disabled by default
The interactive API documentation and the OpenAPI schema SHALL be unavailable unless they are explicitly enabled in configuration.

#### Scenario: Docs disabled
- **WHEN** the backend runs with default configuration and a client requests the docs or the OpenAPI schema
- **THEN** the response status is 404

#### Scenario: Docs enabled for development
- **WHEN** documentation is enabled in configuration
- **THEN** the docs and the OpenAPI schema are served

### Requirement: No cross-origin browser access by default
The backend SHALL NOT send CORS headers that allow browser access from other origins unless allowed origins are explicitly configured. A wildcard origin MUST NOT be accepted.

#### Scenario: Cross-origin request with default configuration
- **WHEN** a browser sends a request with header `Origin: http://evil.example`, and no allowed origins are configured
- **THEN** the response has no `Access-Control-Allow-Origin` header

#### Scenario: Wildcard origin rejected
- **WHEN** allowed origins are configured as "*"
- **THEN** the backend refuses to start with a configuration error

### Requirement: Internal errors are not disclosed
An unexpected server error SHALL produce status 500 with error code "internal_error" and a generic message. Stack traces, SQL, file paths and exception messages MUST NOT appear in the response.

#### Scenario: Unexpected failure
- **WHEN** an unexpected exception occurs while handling a search
- **THEN** the response status is 500, the error code is "internal_error", and the body contains no exception text

### Requirement: API keys are never logged or echoed
The backend MUST NOT write API key values to logs or include them in any response.

#### Scenario: Failed authentication is logged without the key
- **WHEN** a request with a wrong key is rejected
- **THEN** the log entry records the rejection, and the key value does not appear in any log output or response

### Requirement: Read-only API surface
The versioned API SHALL expose only read operations. Requests with methods other than GET (and HEAD) to `/v1` endpoints MUST be rejected with status 405.

#### Scenario: Write attempt
- **WHEN** a client sends POST `/v1/listings` with a valid API key
- **THEN** the response status is 405
