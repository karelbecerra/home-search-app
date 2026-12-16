# Proposal: add-search-ui

Step 3 of 3 for Phase 1 (traditional search, end to end). It depends on `add-listing-search-api`.

1. `add-listing-data`: data model, ingest, duplicate merging, seed.
2. `add-listing-search-api`: search, scoring, validation, API-key security.
3. **add-search-ui** (this change): Next.js UI, server-side API proxy, Phase 2 Search Assistant preview, final README.

## Why

Users need a polished, responsive interface to search listings. That's the visible half of Phase 1, and the main quality bar ("looks and UX matter"). The backend from step 2 requires an API key that must never reach the browser (D5), so the frontend needs a server-side proxy. `TASK.md` also requires a clearly visible but completely disabled Search Assistant preview, which we agreed to build in this step.

## What Changes

- New self-contained `app/frontend/` Next.js (App Router, TypeScript) project with shadcn/ui and Tailwind. It has its own scripts, lockfile, README, `.env.example` and `.gitignore`, never imports backend code, and talks to the backend only over HTTP, so it can become its own repository later. The `home-search-demo.html` palette and shapes become theme tokens.
- **Server-side API proxy:** route handlers `/api/listings` and `/api/cities`.
  - They forward to FastAPI with the `X-API-Key` header from server-only env vars (`BACKEND_API_URL`, `BACKEND_API_KEY`). The key never reaches the client bundle.
  - Only allowlisted query parameters are forwarded, and backend paths are fixed.
  - Requests time out. Backend validation errors pass through; backend authentication or server failures become a generic 502 or 504.
- **Security headers** on every page: Content-Security-Policy, `frame-ancestors 'none'`, `nosniff`, Referrer-Policy and Permissions-Policy. The `X-Powered-By` header is removed.
- **Search page (Phase 1):**
  - Header "Home Search", title and description.
  - Filter sidebar: city dropdown, minimum and maximum price, minimum bedrooms, keyword, target budget, Apply and Reset.
  - Client-side validation that mirrors the server rules.
  - An applied-filter summary.
  - Results: count heading, sort dropdown (Relevance, Price low to high, Price high to low, Newest), property cards, pagination.
  - Loading, no-results and error states.
  - Filters, sort and page live in the URL, so searches can be shared and the back button works.
- **Property cards:**
  - Price, address, beds, baths and sqft, and a status badge.
  - Listed date and description.
  - Relevance score with a breakdown hint (D3).
  - "Also listed on …" for merged duplicates (D1).
  - A decorative neutral illustration.
- **Search Assistant preview (Phase 2):**
  - A static panel with a "Coming in Phase 2" badge, a description and an example prompt.
  - A disabled input and Send button.
  - No state, handlers, routes or requests.
- Frontend tests (Vitest): validation, URL mapping, the proxy's parameter allowlist and error mapping, and the disabled assistant preview.
- The root `Makefile` gains frontend targets that delegate to `app/frontend/` scripts: `make env` writes matching keys to both env files, and `make dev` runs both apps.
- `app/frontend/README.md` is added and the root README is completed: how to run, what Phase 1 includes, that Phase 2 is a disabled preview, where future integration hooks go, and the architecture. `CLAUDE.md` is finalized.

## Capabilities

### New Capabilities
- `search-ui`: the traditional search page: filter form, validation, URL state, results, cards, sorting, pagination, UI states and responsive layout.
- `search-api-proxy`: the server-side boundary between the browser and the backend: holding credentials, allowlisting parameters, mapping errors, timeouts and security headers.
- `search-assistant-preview`: the Phase 2 Search Assistant shown as a permanently disabled, static preview.

### Modified Capabilities
<!-- none: backend capabilities are consumed, not changed -->

## Impact

- New code: `app/frontend/` (app routes, components, `lib/`, tests), additions to the root `Makefile`, and updates to `README.md` and `CLAUDE.md`.
- New dependencies:
  - frontend runtime: next, react, react-dom, tailwindcss, shadcn/ui primitives (Radix), `server-only`, lucide-react (icons)
  - dev: vitest, @testing-library/react, jsdom, eslint (Next config)
- Env: `app/frontend/.env.local` with `BACKEND_API_URL` and `BACKEND_API_KEY`; `app/frontend/.env.example` committed.
- Backend: no changes.
- Phase 2 remains preview-only. Real assistant work is a future proposal (listed in `TODO.md`).
- Accepted defaults from `TODO.md` that this change relies on: 1b, 13–17, 19. See design.md.
