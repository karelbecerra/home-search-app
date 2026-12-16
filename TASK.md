Build a clean, responsive, end-to-end hybrid real estate home-search application.

## Objective

Create a working home-search experience that combines traditional filters, backed by a real API and database, with a future conversational Search Assistant.

The application will be developed in two distinct phases. `APP.md` defines the product problem, the data model and the search requirements that Phase 1 must satisfy.

## Phase 1 — Traditional Search (Implement now, end to end)

Phase 1 is a complete full-stack slice: UI → API → database.

### Backend

- A FastAPI service backed by SQLite (SQLAlchemy 2.0 models, Alembic migrations).
- A seed command that loads `sample_listings.json` and the demo dataset (see below) into the database. It must be idempotent: running it twice must not duplicate rows.
- A separate demo dataset of recent listings, so recency scoring and pagination are visible in a realistic way:
  - It lives in its own file, apart from `sample_listings.json`, which stays unchanged.
  - Records store `listedDaysAgo` instead of a fixed date. The seed converts it to `listedDate` when it runs, so the data stays recent after every reseed.
  - The seed can skip it with an option, to load only the official sample data.
  - Tests do not depend on it; they use their own fixtures.
- Listing identity is `(source, id)`, because `id` is only unique per source.
- A search endpoint that supports:
  - Filters: `city`, `minPrice`, `maxPrice`, `minBedrooms`, and `keyword` (matched against the description).
  - `targetBudget`, used together with listing recency to compute a relevance score. The scoring formula is your design: keep it sensible and explain it in the README.
  - Sorting: Relevance (score), Price and Newest (`listedDate`). Ties must be broken deterministically.
  - Pagination: `page` and `pageSize`. The response includes total count and total pages.
- Deliberate validation with clear error responses (not crashes, silent empty results or wrong data), for example:
  - `minPrice` greater than `maxPrice`
  - negative prices or bedrooms
  - `pageSize` of zero or less, or `page` below 1
  - a city with no matches
- Keep the filtering and scoring logic in plain functions that can be tested without HTTP or the database.
- A test suite for the core logic and the API, covering: no matches, tied scores, invalid filter values and pagination boundaries.

### Frontend

- Header with application name, "Home Search".
- Search page title and short description.
- Filter panel with:
  - City
  - Minimum price
  - Maximum price
  - Minimum bedrooms
  - Description keyword
  - Target budget
- Apply Filters button.
- Reset Filters button.
- Results section with:
  - Results heading with result count
  - Sort dropdown with Relevance, Price and Newest
  - Property cards for the current page, showing at minimum address, price, bedrooms and relevance score
  - Pagination controls showing the current page, with the ability to move between pages
  - Loading state, no-results state and error state (including validation errors returned by the API)
- Filter inputs and reset actions use standard React state.
- Client-side validation mirrors the server rules (e.g. minimum price <= maximum price) for fast feedback. The server remains the source of truth.
- All listing data comes from the API. The frontend must not import `sample_listings.json` or the demo dataset, and must not hard-code listings.

## Phase 2 — Search Assistant (Visual preview only)

Include a clearly visible "Search Assistant" panel to demonstrate the future experience.

MANDATORY:
- Display a "Coming in Phase 2" badge.
- Show a short description explaining that users will eventually be able to describe their ideal home in natural language.
- Include an illustrative example such as:
  "Find me a 3-bedroom home in Vienna under $500,000 near Metro."
- Show a disabled message input and disabled Send button.
- The Search Assistant must be completely disabled.
- Do not implement chat functionality.
- Do not implement natural-language parsing.
- Do not implement AI or LLM integrations.
- Do not implement agent behavior.
- Do not implement hidden or dormant assistant logic.
- Do not create assistant API endpoints, backend services, database tables or data.
- Do not add a toggle that enables the assistant.

The assistant exists exclusively as a visual preview of a future improvement.

## Strict Scope

In scope: everything listed under Phase 1, frontend and backend, plus the Phase 2 visual preview.

Do not create:
- Anything that implements or prepares the Search Assistant beyond its static preview (see Phase 2)
- AI, LLM or NLP integrations
- External service integrations
- Mock data, fake property cards or fabricated listings outside the two seeded datasets. `sample_listings.json` and the separate demo dataset, both loaded into the database through the seed command, are the only listing data.

## Technology

- Frontend: Next.js (App Router), React, TypeScript, shadcn/ui (Tailwind CSS)
- Backend: Python, FastAPI, SQLite, SQLAlchemy 2.0, Alembic
- Python environment and dependencies managed with uv

Keep dependencies minimal.

## Design

Aim for a modern, polished real estate search interface. `home-search-demo.html` is the visual reference.

- Light background
- Deep green or navy accent color
- White panels
- Subtle borders and shadows
- Rounded corners
- Clear typography
- Generous spacing

Desktop layout:
- Header across the top
- Search Assistant preview near the top of the page
- Traditional filters in a left sidebar
- Results area on the right

Mobile layout:
- Stack sections vertically
- Keep inputs readable and accessible
- Avoid horizontal scrolling

Make Phase 1 visually primary.

The Search Assistant should look intentionally unavailable, with a clear "Coming in Phase 2" label.

## Interaction Requirements

Phase 1:
- Users can edit all filter fields.
- Reset Filters clears the form and reloads the unfiltered results.
- Apply Filters validates the input (including minimum price <= maximum price) and queries the API.
- Changing sort or page queries the API and keeps the applied filters.
- The UI shows loading, no-results and error states appropriately.

Phase 2:
- All assistant controls remain disabled.
- No interaction can activate the assistant.

## Code Quality

- Use small, readable React components.
- Suggested components:
  - Header
  - SearchAssistantPreview
  - FilterPanel
  - ResultsView
  - PropertyCard
  - Pagination
- Use TypeScript types for filter state and API responses.
- Keep API access in one small client module in the frontend.
- Use accessible form labels.
- Use semantic HTML.
- Avoid unnecessary abstractions.
- Do not implement Phase 2 functionality.

## Acceptance Criteria

1. The application (frontend and backend) runs locally.
2. The sample listings and the demo dataset are loaded into SQLite through the seed command, and the demo dataset can be skipped.
3. The filter form is interactive and returns ranked, paginated results from the API.
4. Validation works on both client and server, and invalid input produces clear error messages.
5. Reset works.
6. Loading, no-results and error states are polished.
7. The Search Assistant is visible, clearly marked as Phase 2, and cannot be used.
8. There is no Search Assistant backend, data or agent implementation.
9. The interface is responsive.
10. The test suite passes, and the frontend and backend both build and type-check.

## Deliverables

Implement the frontend and backend directly in the project.

Add a short README explaining:
- How to set up, seed and run the backend and the frontend
- How to run the tests
- What Phase 1 includes
- The relevance scoring approach and the trade-offs made
- That Phase 2 is a disabled visual preview

Run the available builds, type checks, linters and tests, and fix any errors.

Keep the implementation focused on Phase 1 end to end plus the Phase 2 visual preview.
