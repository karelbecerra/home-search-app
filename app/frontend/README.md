# Home Search Web (frontend)

The Next.js search UI for Home Search: filters, relevance-ranked results, sorting and pagination, plus a static preview of the Phase 2 Search Assistant. It's self-contained: it talks to the backend only over HTTP, so this folder can become its own repository (`home-search-web`).

Stack: Next.js 16 (App Router, Cache Components), React 19, TypeScript, Tailwind CSS 4 and shadcn/ui (Radix), Vitest with Testing Library.

## Prerequisites

- Node.js 20.9 or newer (Next.js's minimum; developed on Node 26) and pnpm
- A running backend (`app/backend`, or any deployment of the same API) and one of its API keys

## Quick start

```bash
pnpm install
cp .env.example .env.local   # then set BACKEND_API_KEY (and BACKEND_API_URL if needed)
pnpm dev                     # http://localhost:3000
```

From the repository root, `make env` writes `.env.local` together with the backend's `.env`, using one shared key, and `make dev` runs both apps.

## Configuration

Both settings are **server-only**. They're read by the Next.js server at request time and never reach the browser. Never prefix them with `NEXT_PUBLIC_`.

| Variable | Example | Purpose |
| --- | --- | --- |
| `BACKEND_API_URL` | `http://127.0.0.1:8000` | Base URL of the FastAPI service |
| `BACKEND_API_KEY` | 43 random characters | One of the backend's `HS_API_KEYS`, sent as `X-API-Key` |

If either is missing, the proxy answers `502` and logs which setting is missing, never its value.

## Scripts

| Script | What it does |
| --- | --- |
| `pnpm dev` | Dev server on port 3000 |
| `pnpm build` / `pnpm start` | Production build and server |
| `pnpm lint` | ESLint (Next.js config) |
| `pnpm typecheck` | `next typegen` then `tsc --noEmit` (route types such as `LayoutProps` are generated) |
| `pnpm test` | All Vitest tests once; `pnpm test:watch` to watch |
| `pnpm test src/components/FilterPanel` | Tests in one file |
| `pnpm test -t "Reset clears"` | Tests whose name matches |
| `pnpm check:secrets` | After a build: fails if the API key or backend URL appears anywhere in `.next/static` or the prerendered pages |

## How it works

```
Browser ──same origin──▶ Next.js route handlers ──X-API-Key──▶ FastAPI /v1
         /api/listings    src/app/api/*/route.ts               /v1/listings
         /api/cities      src/lib/server/backend.ts            /v1/cities
```

### The proxy (`src/lib/server/backend.ts`)

The browser only ever calls same-origin `/api/listings` and `/api/cities`. The route handlers call `forward()`, which is `server-only`:

- **Fixed paths.** Each endpoint maps to one fixed backend path; the request can't choose the host or path.
- **Parameter allowlist.** Only the documented query parameters are forwarded. Anything else is dropped.
- **Status mapping.** `200`, `400` and `422` pass through with the backend's JSON body, so field errors reach the UI. Any other status (401, 404, 500, …), a network failure or non-JSON → `502 upstream_error`. A timeout (5 s) → `504 upstream_timeout`. The browser never sees backend details.
- **No caching, no redirects.** Every response is `Cache-Control: no-store`, and redirects from the backend are refused.
- **GET only.** Other methods get `405` from Next.js.

### Security headers (`next.config.ts`)

Every page and route sends a Content Security Policy (`default-src 'self'`, `connect-src 'self'`, `frame-ancestors 'none'`, `object-src 'none'`, …), `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, a restrictive `Permissions-Policy` and `X-Frame-Options: DENY`. `X-Powered-By` is off. Scripts still need `'unsafe-inline'` with the plain Next.js setup; a nonce-based CSP through middleware is the next hardening step.

### State and data flow

- **The URL is the applied search.** Filters, sort and page live in the query string (`?city=Vienna&minPrice=300000&sort=price_asc&page=2`). Apply, Reset, sort and page changes push a new URL, so the back button, reload and shared links all work. Default values (relevance, page 1) are left out of the URL.
- **The form holds a draft.** `FilterPanel` keeps what the user is typing in plain React state and only touches the URL on Apply. It remounts whenever the applied filters change, so it always starts from what's in the URL.
- **Validation mirrors the server, which stays authoritative.** The client checks whole numbers, limits, `minPrice <= maxPrice` and a target budget inside the price range for quick feedback. A URL that skips the form (typed or shared) is still sent, and the server's error is shown on the field it names (`unknown_city` on City, `invalid_price_range` on Min price, `target_budget_outside_range` on Target budget, `unknown_location` on Near), or as a "Go to first page" action for `page_out_of_range`.
- **Target budget and Near rank, they don't filter.** "Near (city or zip)" is a free-text input with the known cities as `<datalist>` suggestions; it sends `near`, which ranks closer homes higher. The summary chip and each card name the location with the city's own spelling when it matches one (`vienna` becomes "Vienna"), otherwise as typed (a zip).
- **Each card explains its score.** The hint lists the parts that apply, for example "Budget fit 88% (10% under target) · 2.4 mi from Vienna · recency 9%", and its tooltip states the weights in use. Without a target budget or a location it says the score is recency only.
- **One fetch per search.** `useListings` aborts superseded requests and ignores stale responses. It reports `loading`, `success` or `error`, and `retry()` repeats the same search.
- **One API module.** `src/lib/api.ts` is the only code that calls `fetch` in the browser. `src/lib/search/types.ts` mirrors the backend contract by hand.

### API contract

This app depends on the backend's documented API: `GET /v1/listings` (filters, `targetBudget`, `near`, `sort`, `page`, `pageSize`; returns `items` with `score`, `budgetFit`, `budgetDelta`, `recency`, `proximity` and `distanceMiles`, plus `page`, `pageSize`, `total`, `totalPages`, `sort`), `GET /v1/cities`, and the error envelope `{"error": {"code", "message", "field", "details"}}`. See [the backend README](../backend/README.md#api) for the full contract and the relevance formula. When the contract changes, update `src/lib/search/types.ts` and the allowlist in `src/lib/server/backend.ts`.

## Layout

```
src/
  app/
    page.tsx                  the search page (server component; static shell)
    layout.tsx, globals.css   fonts, metadata, theme tokens (palette of the reference design)
    api/listings, api/cities  same-origin proxy route handlers
  components/
    SearchExperience.tsx      client boundary: URL state, data hooks, wiring
    FilterPanel.tsx           filters form (draft, client validation, field errors)
    ResultsView.tsx           loading / error / no results / results
    ResultsToolbar.tsx        count (aria-live) and sort
    PropertyCard.tsx, ScoreHint.tsx, PropertyIllustration.tsx
    Pagination.tsx, AppliedFiltersSummary.tsx, Header.tsx, SearchSkeleton.tsx
    SearchAssistantPreview.tsx  Phase 2 preview (static, disabled)
    ui/                       shadcn/ui primitives
  lib/
    api.ts                    browser API client
    use-listings.ts, use-cities.ts
    search/                   types, URL parsing, validation, formatting (pure, unit-tested)
    server/backend.ts         the proxy (server-only)
  test/                       Vitest setup, test fixtures, next/navigation mock
scripts/check-secrets.mjs
```

Tests sit next to their code as `*.test.ts(x)`. Test data comes from `src/test/fixtures.ts`; the app never imports the seed or demo listing files.

## Search Assistant (Phase 2)

`SearchAssistantPreview` is a visual preview only: a server component with no state, no handlers and no `<form>`, whose input and Send button sit in a disabled `<fieldset>`. There is no assistant route, API call or hidden logic. Its tests check exactly that, including that `src/app/api` contains only `listings` and `cities`.
