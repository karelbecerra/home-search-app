# Tasks

Prerequisite: `add-listing-search-api` is applied (`/v1/listings` and `/v1/cities` with API-key authentication).

## 1. Frontend scaffold and theme

- [ ] 1.1 Create `app/frontend/` as a self-contained project with `pnpm create next-app` (TypeScript, App Router, Tailwind, ESLint, `src/`, alias `@/*`). Set `poweredByHeader: false`. Verify that `pnpm build` and `pnpm lint` pass on the scaffold.
- [ ] 1.2 Initialize shadcn/ui and add button, input, label, select, card, badge, skeleton, alert, separator and tooltip. Map the demo palette, radii and shadow into the theme tokens in `globals.css` (design D-2). Verify that `pnpm build` passes and a token smoke page renders in the demo colours (then remove the page).
- [ ] 1.3 Add Vitest (jsdom, Testing Library) and the `package.json` scripts `test`, `typecheck` (`tsc --noEmit`) and `check:secrets`, plus `app/frontend/.env.example` (`BACKEND_API_URL`, `BACKEND_API_KEY`). Confirm the scaffold's `.gitignore` covers `.env*.local` and `.next/`. Verify that `cd app/frontend && pnpm test && pnpm typecheck` runs, even with no tests yet.

## 2. Server-side API proxy

- [ ] 2.1 Implement `src/lib/server/backend.ts` (`server-only`) with a pure `forward(request, env, fetchImpl)` function: parameter allowlist, fixed paths, `X-API-Key`, a 5-second timeout, the response mapping from design D-3, `no-store`, and logging without secrets. Add unit tests:
  - an extra parameter is dropped
  - a path or host can't be injected
  - 400/422 pass through
  - 401, 5xx and network errors become 502 `upstream_error`
  - a timeout becomes 504
  - missing env becomes 502, and the log names the setting without its value
  Verify that `pnpm test src/lib/server` passes.
- [ ] 2.2 Add the route handlers `src/app/api/listings/route.ts` and `src/app/api/cities/route.ts` (dynamic, using `forward`). Verify with the backend running: `curl localhost:3000/api/listings?city=Vienna` returns results, and `curl localhost:3000/api/listings?minPrice=6&maxPrice=4` returns 400 with the backend's error body.
- [ ] 2.3 Add the security headers from design D-4 in `next.config.ts` (with dev-only `'unsafe-eval'`). Verify with `pnpm build && pnpm start`: `curl -I localhost:3000` shows CSP with `frame-ancestors 'none'` and `connect-src 'self'`, nosniff, Referrer-Policy and Permissions-Policy, and no `X-Powered-By`.
- [ ] 2.4 Verify the key is not exposed: after `pnpm build`, search `.next/static` and the HTML output for the key value and the backend URL and confirm there are no matches (script this as `pnpm check:secrets`).

## 3. Search state and data helpers

- [ ] 3.1 Implement `src/lib/search/` with the types (mirroring the backend schemas), `validateDraft`, `parseSearchParams`, `toSearchParams` and the formatters (USD, relative date, percentages). Add unit tests:
  - minimum above maximum
  - non-integer and negative values
  - bedrooms out of range
  - a target budget of 0
  - URL round-trip, ignoring invalid URL values
  - formatter outputs
  Verify that `pnpm test src/lib/search` passes.
- [ ] 3.2 Implement the typed client `src/lib/api.ts` (`fetchListings`, `fetchCities`, which call `/api/*` and parse the error envelope) and the `useListings` hook, which uses AbortController so a newer search cancels the older one. Add a test that a superseded request never resolves into state. Verify that `pnpm test src/lib` passes.

## 4. Search page UI (Phase 1)

- [ ] 4.1 Build `Header`, the page title and description, and the responsive layout shell in `src/app/page.tsx` (sidebar from `lg` up, stacked below). Verify visually at 1280px and 375px that there's no horizontal scroll.
- [ ] 4.2 Build `FilterPanel` (labelled inputs, a city select from `/api/cities` plus "All cities", Apply and Reset, field-level errors from both client validation and API errors) and `AppliedFiltersSummary`. Add component tests:
  - an invalid range shows a message and doesn't search
  - a valid apply pushes the URL with page 1
  - Reset clears inputs and the URL
  - an API field error appears on the right field
  Verify that `pnpm test src/components/FilterPanel` passes.
- [ ] 4.3 Build `ResultsView` (loading skeleton with `aria-busy`, no-results with Reset, error with "Try again", and results), `ResultsToolbar` (count with `aria-live` and the four-option sort), `PropertyCard`, `ScoreHint` (both hint variants), the "Also listed on" hint and `PropertyIllustration`. Add component tests for each state and both hint variants. Verify that `pnpm test src/components` passes.
- [ ] 4.4 Build `Pagination` (Previous and Next, "Page X of Y", disabled at the boundaries, hidden when there are no results, pushes to the URL). Wire focus to the results heading after Apply. Add tests for the boundaries and hiding. Verify that `pnpm test src/components/Pagination` passes.
- [ ] 4.5 Check end to end in the browser against the seeded backend:
  - apply, sort, paginate, back button and a shared URL
  - the inverted-price error and an unknown city through the URL
  - the no-results state
  - the error state with the backend stopped
  - keyboard-only navigation with visible focus
  Verify that each behaviour matches the search-ui spec scenarios.

## 5. Search Assistant preview (Phase 2, static only)

- [ ] 5.1 Build `SearchAssistantPreview` as a server component, as in design D-7: badge, description, example, and a `fieldset disabled` with the input and Send button, no form, no state, no handlers, muted styling. Place it above the main grid. Add a test: the badge and example render, the input and button are disabled, there's no `form` element, and `src/app/api` contains only `listings` and `cities`. Verify that `pnpm test src/components/SearchAssistantPreview` passes, and confirm in the browser that clicking, typing and pressing Enter do nothing and make no network request.

## 6. Tooling and documentation

- [ ] 6.1 Extend the root `Makefile` (delegating only, through `pnpm --dir app/frontend …` and `$(MAKE) -C app/backend …`) with `env` (one shared key written to `app/backend/.env` and `app/frontend/.env.local` only if missing), `dev` (both servers with a `trap`), `dev-frontend`, `build`, `test` and `lint` (ruff, mypy, eslint, `tsc --noEmit`). Verify that `make setup env migrate seed` works from a clean clone, and that `make dev` serves the app at localhost:3000 and stops both servers on Ctrl-C.
- [ ] 6.2 Add `app/frontend/README.md` (setup, env vars, scripts, the proxy and security model, and the API contract it depends on, linking to the backend README) and complete the root `README.md`:
  - quick start (`make setup env migrate seed dev`) and running each app on its own
  - tests
  - what Phase 1 includes
  - that Phase 2 is a disabled visual preview, and where future assistant integration would go (a new proposal: a backend capability plus a proxy route)
  - the architecture diagram, the security model and the trade-offs
  Verify that following the quick start on a clean clone gives a working search.
- [ ] 6.3 Finalize `CLAUDE.md` (the real frontend commands, directory layout notes and the test commands, including a single Vitest test). Verify that every listed command runs as written.

## 7. Integration check

- [ ] 7.1 Check split readiness: no file in `app/frontend/` imports or references `app/backend/` or the root (`grep -rn "\.\./\.\." app/frontend/src` finds nothing), and `cd app/frontend && pnpm install && pnpm build && pnpm test` works on its own. Then run `make lint test build` and confirm the backend and frontend lint, type check, tests and build all pass. Then run `pnpm check:secrets`. Finally walk through `TASK.md` acceptance criteria 1–10 and record any gaps in `TODO.md`.

## Workflow follow-up

- After all three Phase 1 changes are applied and reviewed, archive them in order: `add-listing-data`, `add-listing-search-api`, `add-search-ui`.
- A real Search Assistant is a separate future proposal; see `TODO.md` "Future proposals".
