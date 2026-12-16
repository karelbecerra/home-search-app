Build a clean, responsive frontend prototype for a hybrid real estate home-search application.

## Objective

Create a visual demo of a home-search experience combining traditional filters and a future conversational Search Assistant.

The application will be developed in two distinct phases.

## Phase 1 — Traditional Search UI (Implement now)

Build the frontend view for traditional property search.

Include:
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
  - Results heading
  - Sort dropdown with Relevance, Price and Newest
  - Property card layout structure
  - Pagination controls
  - Empty state when no listing data is available

Use standard React state to manage filter inputs and reset actions.

The view should be ready for future API integration.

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
- Do not create assistant API endpoints.
- Do not add a toggle that enables the assistant.

The assistant exists exclusively as a visual preview of a future improvement.

## Strict Scope

This task is FRONTEND VIEW ONLY.

Do not create:
- Backend code
- API endpoints
- Databases
- Authentication
- Sample listing datasets
- Mock data
- Fake property cards
- Seed data
- AI integrations
- External service integrations

Do not import the sample listings JSON file.

The application should display an intentional empty state in the results area, such as:
"Property listings will appear here when search data is connected."

If useful, use a neutral skeleton illustration to communicate the future card layout without presenting fabricated listings.

## Technology

- React
- TypeScript
- CSS or existing project styling conventions
- Use the existing project setup if available.
- If no project exists, use Vite with React and TypeScript.

Keep dependencies minimal.

## Design

Aim for a modern, polished real estate search interface.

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
- Reset Filters clears the form.
- Apply Filters validates basic input, including minimum price <= maximum price.
- Applying filters updates the displayed filter summary locally.
- No network requests.
- Results remain in the empty state until real data is integrated.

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
  - Pagination
- Use TypeScript types for filter state.
- Use accessible form labels.
- Use semantic HTML.
- Avoid unnecessary abstractions.
- Do not implement future functionality.

## Acceptance Criteria

1. The application runs locally.
2. The traditional filter form is interactive.
3. Filter validation and reset work.
4. The results area displays a polished empty state.
5. The Search Assistant is visible and clearly marked as Phase 2.
6. The Search Assistant cannot be used.
7. There is no backend, mock data, API integration, or agent implementation.
8. The interface is responsive.
9. The project builds successfully.

## Deliverables

Implement the frontend files directly in the project.

Add a short README explaining:
- How to run the application
- What Phase 1 includes
- That Phase 2 is a disabled visual preview
- Where future API integration can be added

Run the available build and type checks and fix any errors.

Keep the implementation focused on the requested visual prototype.