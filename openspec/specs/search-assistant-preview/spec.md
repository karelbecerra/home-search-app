# search-assistant-preview Specification

## Purpose

Shows the future conversational Search Assistant (Phase 2) as a clearly labelled, permanently disabled visual preview. It sets user expectations without providing or preparing any assistant functionality.

## Requirements

### Requirement: Visible preview panel
The search page SHALL show a "Search Assistant" panel near the top of the page, above the filters and results on wide screens. It MUST contain a "Coming in Phase 2" badge, a short description saying that users will be able to describe their ideal home in natural language, and the example "Find me a 3-bedroom home in Vienna under $500,000 near Metro."

#### Scenario: Preview content
- **WHEN** the search page loads
- **THEN** the Search Assistant panel is visible with the "Coming in Phase 2" badge, the description and the example prompt

### Requirement: Preview looks intentionally unavailable and secondary
The preview SHALL be visually secondary to the traditional search, and MUST look unavailable (for example muted styling and disabled controls), so it is not mistaken for a working feature.

#### Scenario: Visual hierarchy
- **WHEN** a user views the page
- **THEN** the filters and results are visually the main content, and the assistant panel appears muted and labelled as coming later

### Requirement: Controls are permanently disabled
The preview SHALL show a message input and a Send button that are disabled, and assistive technology MUST announce them as disabled. No interaction (clicking, typing, pressing Enter, keyboard focus or changing the URL) MUST enable them or send anything.

#### Scenario: Attempt to type
- **WHEN** a user clicks the message input and types
- **THEN** no text is entered and nothing is sent

#### Scenario: Attempt to send
- **WHEN** a user clicks the Send button or presses Enter in the panel
- **THEN** nothing happens and no network request is made

#### Scenario: Screen reader
- **WHEN** a screen reader user reaches the input and the button
- **THEN** both are announced as disabled, together with the "Coming in Phase 2" status

### Requirement: No assistant functionality exists
The system MUST NOT contain assistant chat behavior, natural-language parsing, AI or LLM integrations, agent behavior, assistant API endpoints, backend services, data or tables, hidden or dormant assistant logic, or any setting or toggle that could enable the assistant. The preview MUST be static markup with no state and no event handlers.

#### Scenario: No assistant endpoints
- **WHEN** the frontend and backend routes are listed
- **THEN** no route relates to the assistant

#### Scenario: No enabling switch
- **WHEN** the configuration and environment variables are reviewed
- **THEN** no setting exists that enables or alters the assistant preview
