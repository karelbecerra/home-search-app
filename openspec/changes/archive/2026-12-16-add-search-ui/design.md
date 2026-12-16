# Design: add-search-ui

## Context

This builds on `add-listing-search-api`: FastAPI on `127.0.0.1:8000` with `/v1/listings` and `/v1/cities`, which need `X-API-Key`, return camelCase JSON and use the error envelope `{ error: { code, message, field, details } }`. The decisions it implements are D1 ("Also listed on"), D3 (score breakdown), D5 (server-held key) and the accepted defaults 13–17 and 19 from `TODO.md`. The visual reference is `home-search-demo.html`, whose palette and shapes are listed in `CLAUDE.md`. The environment has Node 26 and pnpm 12.

```
+------------------------- browser -------------------------+
| page.tsx (server component: shell, header, Phase 2 panel) |
|   SearchExperience ("use client")                         |
|     URL searchParams <--> applied state                   |
|     FilterPanel (draft state) -- apply --> router.push    |
|     ResultsView <-- useListings(applied) -- fetch ------+ |
+---------------------------------------------------------|-+
                                                          | same origin
+----------------------- Next.js server ------------------v-+
| app/api/listings/route.ts  app/api/cities/route.ts        |
|   lib/server/backend.ts ("server-only")                   |
|     allowlist params -> fixed path -> X-API-Key -> timeout|
|     map: 400/422 pass through | 401/403/5xx/down -> 502   |
|          timeout -> 504       | Cache-Control: no-store   |
+---------------------------------------------------------|-+
                                                          v
                                             FastAPI /v1/* (step 2)
```

## Goals / Non-Goals

**Goals:**
- A polished, fast, accessible search UI that clearly feels like the main product (Phase 1).
- One fixed, server-side path for all data access, so the API key is not exposed to the browser.
- Small components and one typed client, so components never call `fetch` directly.

**Non-Goals:**
- Server-side rendering of the first results page (a later performance improvement; see Risks).
- Favorites, maps, listing detail pages, and the status filter from the demo HTML.
- Any Search Assistant behavior beyond static markup.

## Decisions

### D-1. Project setup
- Create the app with `pnpm create next-app app/frontend` (TypeScript, App Router, Tailwind, ESLint, `src/` directory, import alias `@/*`).
- Initialize shadcn/ui and add only the components used: button, input, label, select, card, badge, skeleton, alert, separator and tooltip.
- Use `next/font` for one system-like sans font. No other UI libraries.

### D-2. Theme tokens
Map the demo palette into shadcn CSS variables in `globals.css`. Components use tokens (`bg-background`, `text-primary`, and so on), never hex values.

| token | value | source |
| --- | --- | --- |
| background | `#f5f4ef` | page |
| foreground | `#20342f` | text |
| primary / primary-foreground | `#205b48` / white | buttons, accents |
| header | `#183d34` | header bar (custom token) |
| muted-foreground | `#61736b` | secondary text |
| secondary | `#e9f1e9` | secondary buttons, chips |
| border / input | `#dce3db` / `#cbd6cd` | panels / inputs |
| destructive | `#a23525` | errors |
| ring | `#86ad8a` | focus |

- Radius is 16px for panels and 9px for inputs, with the shadow `0 3px 12px #183d3408`.
- An `Eyebrow` style (uppercase, 11px, letter-spaced) is a CSS utility class, not a separate component.
- Layout: a container with `max-w-[1180px]`, and a grid `lg:grid-cols-[300px_minmax(0,1fr)]` that stacks below `lg`. `min-w-0` everywhere prevents horizontal overflow.

### D-3. Proxy (`src/lib/server/backend.ts`, `src/app/api/*/route.ts`)
- `import "server-only"` makes the build fail if client code imports the module. `BACKEND_API_URL` and `BACKEND_API_KEY` are read from `process.env` at request time. If either is missing, the server logs which name is missing and returns a 502 `upstream_error`.
- Parameters are allowlisted (`ALLOWED_LISTING_PARAMS`). Only those parameters are copied into a new `URLSearchParams`, and the URL is built as `new URL("/v1/listings", BACKEND_API_URL)`. The path is a constant, so incoming input can't change the path or host.
- `fetch` uses `AbortSignal.timeout(5000)` and `cache: "no-store"`.
- Response mapping:

| backend response | proxy response |
| --- | --- |
| 200 | pass through |
| 400 or 422 | pass the body through |
| 401, 403, 5xx, network error | 502 `upstream_error`, logged without headers |
| timeout | 504 `upstream_timeout` |

- Every proxy response sets `Cache-Control: no-store`. The route handlers use `export const dynamic = "force-dynamic"`.
- The proxy logic is a pure function, `forward(request, env, fetchImpl)`, with an injected `fetch`, so it's unit-tested without a server.

**Alternatives considered:**
- *Next.js rewrites to the backend:* they can't add a secret header conditionally per request, and they forward every parameter.
- *Server actions:* they suit mutations, and plain GET endpoints are easier to test and cache-control.
- *A public token in the browser:* rejected under D5.

### D-4. Security headers
Set in `next.config.ts` `headers()` for all routes:

- `Content-Security-Policy`: `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `poweredByHeader: false`

In development, `'unsafe-eval'` is added to `script-src` (Next.js dev requires it). `'unsafe-inline'` for scripts is a pragmatic allowance for Next.js's inline bootstrap; a nonce-based CSP through middleware is listed as hardening for later.

### D-5. State model
- **Applied state** is derived from the URL (`useSearchParams`) and parsed by `parseSearchParams(params) -> AppliedSearch`, which ignores invalid values and falls back to defaults.
- **Draft state** is one `useState<FilterDraft>` in `FilterPanel` (string fields, matching the inputs), initialized from the applied state and re-synced when the URL changes (the back button).
- **Apply:**
  1. `validateDraft(draft) -> { ok, values } | { ok: false, errors }`
  2. `toSearchParams(values)`, with page reset to 1
  3. `router.push`
- **Sort** and **page** changes push the URL too, so the history works.
- **Reset** sets `router.push("?")` and clears the draft.
- **Fetching:** `useListings(applied)` is a small hook with `useEffect` and `AbortController` that cancels the previous request on change (the requirement that a newer search wins). It returns `{status: "loading" | "success" | "error", data, error, retry}`. No data-fetching library; this is the only fetch pattern in the app.
- All pure helpers (`validateDraft`, `parseSearchParams`, `toSearchParams`, formatters) live in `src/lib/search/` and are unit-tested.

### D-6. Components
Each component lives in its own file in `src/components/`:

- `Header`
- `SearchAssistantPreview` (server component; see D-7)
- `SearchExperience` (client boundary)
- `FilterPanel`
- `AppliedFiltersSummary`
- `ResultsView`, which switches between loading, error, empty and results
- `ResultsToolbar` (count and sort)
- `PropertyCard`
- `ScoreHint`
- `PropertyIllustration` (decorative SVG, `aria-hidden`, colour varied by index)
- `Pagination`

Cards show:
- price formatted with `Intl.NumberFormat` in USD, with no cents
- "Listed N days ago" (relative, based on the browser's date), with the ISO date in a `<time>` element
- a status badge
- "Also listed on MLS_B" when applicable

Accessibility details:
- The result count sits in an `aria-live="polite"` region, and loading sets `aria-busy` on the results region.
- After Apply, focus moves to the results heading.
- Pagination is a `<nav aria-label="Pagination">` with Previous and Next buttons and "Page X of Y" text.

### D-7. Search Assistant preview (Phase 2)
- It's a **server component**: no `"use client"`, no hooks, no handlers. It contains a `<section aria-labelledby>` with a heading, a badge "Coming in Phase 2", a description, and the example in a `<blockquote>`.
- The controls sit inside `<fieldset disabled aria-describedby="assistant-status">`, with a visually hidden `<legend>`. Inside the fieldset are a disabled `Input` (placeholder "Describe your ideal home…") and a disabled `Button` "Send".
- There is deliberately **no** `<form>` element, so pressing Enter can't submit anything.
- It's styled muted: dashed border, reduced opacity on the controls, and placed above the main grid with less visual weight than the filters.
- No props, env or flags affect it.

A Vitest test renders it and checks:
- the badge text
- the input and button are disabled
- there is no `form` element and no `onClick`
- a grep-style test over `src/app/api` confirms there is no route except `listings` and `cities`

### D-8. Tooling, DX and split readiness
- `app/frontend/` follows the split rules in `add-listing-data` design D-0. It's a self-contained pnpm project with its own `package.json` scripts (`dev`, `build`, `start`, `lint`, `typecheck`, `test`, `check:secrets`), `pnpm-lock.yaml`, `.gitignore`, `.env.example` and `README.md`. It never imports from `app/backend/`: API types live in `src/lib/search/types.ts` as a hand-maintained mirror of the backend's documented contract. It runs on its own with `cd app/frontend && pnpm dev`, given a reachable backend URL and key.
- Root `Makefile` additions (delegation only, through `pnpm --dir app/frontend …` and `$(MAKE) -C app/backend …`):
  - `setup` also runs `pnpm --dir app/frontend install`
  - `env` generates one key with `make secret` and writes `app/backend/.env` (`HS_API_KEYS`) and `app/frontend/.env.local` (`BACKEND_API_URL=http://127.0.0.1:8000`, `BACKEND_API_KEY`), but only if the files are missing, so existing keys are never overwritten
  - `dev` runs both servers, using a shell `trap` so Ctrl-C stops both
  - `dev-frontend`, `build`, `test` (backend and frontend) and `lint` (ruff, mypy, eslint, `tsc --noEmit`)
- `app/frontend/.env.example` is committed.
- Vitest with jsdom and Testing Library; tests sit next to their code as `*.test.ts(x)`.

## Risks / Trade-offs

- [Client-side fetching shows a loading state on first paint] → Skeleton cards keep the layout stable. Server-rendering the first page from `searchParams` (the server already holds the key) is the follow-up for speed.
- [CSP needs `'unsafe-inline'` for scripts with the plain Next.js setup] → Documented. Nonce-based CSP through middleware is the hardening step; the other directives still block framing, foreign connections and plugins.
- [Duplicate validation logic in the client and server] → The client mirrors a few simple rules for fast feedback, the server stays authoritative, and the UI always shows server errors.
- [The browser's local date versus the server's UTC date in "Listed N days ago"] → At most a one-day difference around midnight. Acceptable for a label; the score itself comes from the server.
- [Dropping unknown parameters in the proxy hides typos from the UI's own code] → The proxy logs dropped parameter names at debug level, and the typed client makes typos unlikely.

## Migration Plan

Greenfield frontend. `make setup env migrate seed dev` brings up the whole stack. Rollback: revert the change. The backend is unaffected.

## Open Questions

- Exact copy text for the page title and description, the empty state and the error state. This can be refined during review without changing specs or tasks.
