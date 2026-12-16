# hosting Specification

## Purpose

Defines how the app is packaged and served in production: one self-contained deployment, a single public origin, a private backend, and a read-only database built and bundled at deploy time.

## Requirements

### Requirement: Single self-contained deployment
The frontend and the backend SHALL deploy together as one deployment that needs no external database or service. Listing data MUST reach the deployment only through the backend seed of the two approved datasets.

#### Scenario: Fresh deployment answers searches
- **WHEN** a new deployment finishes and the search page is opened on its URL
- **THEN** the page shows results from the seeded sample and demo listings, without any database provisioned outside the deployment

### Requirement: Only the frontend is publicly routed
The deployment SHALL expose only the frontend at its public origin. The backend API MUST NOT be reachable through any public URL of the deployment; only the frontend server can call it.

#### Scenario: Backend path requested publicly
- **WHEN** a client requests `/v1/listings` or `/health` on the deployment's public URL
- **THEN** the request is handled by the frontend (for example a 404 page), and no backend response is returned

#### Scenario: Frontend data endpoint works
- **WHEN** a client requests `/api/listings?city=Vienna` on the public URL
- **THEN** the frontend forwards it to the internal backend and returns the backend's search results

### Requirement: API key still required between frontend and backend
The backend SHALL keep requiring a valid API key in production, even though it is not publicly routed. The key MUST be supplied only through the hosting platform's environment variables, never through files in the repository or the uploaded source.

#### Scenario: Key configured in the platform
- **WHEN** the deployment runs with the same key configured for the backend and the frontend server
- **THEN** searches succeed, and the key does not appear in the repository, the uploaded files, or any client asset

### Requirement: Database built at deploy time
The deployment build SHALL create the database by applying the schema migrations and then running the seed of the sample and demo datasets, in one command. Demo listing dates MUST be relative to the build date. If the seed fails validation, the build MUST fail.

#### Scenario: Demo recency follows the deploy date
- **WHEN** the app is deployed on a given day
- **THEN** a demo listing with `listedDaysAgo` 3 has a `listedDate` three days before that day

#### Scenario: Invalid dataset stops the deployment
- **WHEN** a dataset record is invalid at build time
- **THEN** the build fails, and the previous deployment stays live

### Requirement: Database served read-only
When read-only serving is configured, the backend SHALL open the bundled database in read-only mode and MUST NOT create, modify, or lock any file. If the database file is missing, the backend MUST refuse to start and report which setting or file is missing, without secret values.

#### Scenario: Read-only filesystem
- **WHEN** the backend serves searches from a database on a read-only filesystem with read-only serving configured
- **THEN** searches and the health check succeed

#### Scenario: Database file missing
- **WHEN** read-only serving is configured and the database file does not exist
- **THEN** the backend does not start, and the error names the missing database file

### Requirement: Local secrets and data are never uploaded
Deploying from a developer machine MUST NOT upload environment files (except `.env.example` templates) or local database files.

#### Scenario: Deploy from a configured checkout
- **WHEN** a developer with local `.env`, `.env.local` and `home_search.db` files deploys from the repository root
- **THEN** none of those files is part of the uploaded source
