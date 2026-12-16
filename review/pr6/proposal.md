# 📝 PR #6 Proposal

**Score:** 88/100

## Action: ✅ MERGE
Safe to merge. Address the improvements below in a follow-up if desired.

---

## 🔎 Findings

### 1. `make env` can leave the two apps with different API keys
**Finding:** The `env` target in the root `Makefile` treats a file that exists but has an empty key the same as a missing file. Take the case where `app/frontend/.env.local` exists with `BACKEND_API_KEY=` (for example, someone ran `cp .env.example .env.local`) and `app/backend/.env` is missing:
1. The frontend lookup returns `""`.
2. A new key is generated and written to `app/backend/.env`.
3. `.env.local` is left alone because it exists, so it still has no key.

The proxy then answers every request with 502 ("missing server setting(s): BACKEND_API_KEY"), even though `make env` reported success. The opposite case fails too: a backend `.env` with an empty `HS_API_KEYS` and no frontend file gives the frontend a new key while the backend refuses to start. When both files exist, the target exits early and never checks that the keys match.

**Proposal:** Fix

Treat "file exists, key empty" as an error. Never generate a key that only one side will get. Also strip a trailing `\r` so keys from files edited on Windows still compare correctly. Optionally, when both files exist, warn if `BACKEND_API_KEY` is not one of the `HS_API_KEYS`.

```make
env: ## Write app/backend/.env and app/frontend/.env.local with one shared key (only if missing)
	@set -e; umask 077; \
	bkey=""; fkey=""; \
	if [ -f $(BACKEND_ENV) ]; then \
		bkey=$$(sed -n 's/^HS_API_KEYS=//p' $(BACKEND_ENV) | cut -d, -f1 | tr -d '\r'); \
		[ -n "$$bkey" ] || { echo "$(BACKEND_ENV) exists but HS_API_KEYS is empty: set it or delete the file." >&2; exit 1; }; \
	fi; \
	if [ -f $(FRONTEND_ENV) ]; then \
		fkey=$$(sed -n 's/^BACKEND_API_KEY=//p' $(FRONTEND_ENV) | tr -d '\r'); \
		[ -n "$$fkey" ] || { echo "$(FRONTEND_ENV) exists but BACKEND_API_KEY is empty: set it or delete the file." >&2; exit 1; }; \
	fi; \
	if [ -n "$$bkey" ] && [ -n "$$fkey" ]; then \
		keys=$$(sed -n 's/^HS_API_KEYS=//p' $(BACKEND_ENV) | tr -d '\r'); \
		case ",$$keys," in *",$$fkey,"*) ;; *) echo "Warning: BACKEND_API_KEY is not in HS_API_KEYS." >&2;; esac; \
		echo "Both env files already exist; left unchanged."; exit 0; \
	fi; \
	key=$${bkey:-$$fkey}; \
	[ -n "$$key" ] || key=$$($(MAKE) -s --no-print-directory -C $(BACKEND) secret); \
	# ... write the missing file(s) as today ...
```

Add a short line to the README "Quick start" bullets explaining the new error.

---

### 2. The CSP still allows inline scripts (`'unsafe-inline'`)
**Finding:** In `app/frontend/next.config.ts`, `contentSecurityPolicy` sets `script-src 'self' 'unsafe-inline'`. That removes most of the CSP's protection against XSS: any HTML injection that gets through would run. The comment and the README already call this the next hardening step.

**Proposal:** Improvement

Move the CSP out of the static `headers()` config and into a per-request nonce policy in `src/proxy.ts` (the Next 16 name for middleware; check `node_modules/next/dist/docs/` first, as `AGENTS.md` requires). Keep the other security headers in `next.config.ts`.

```ts
// src/proxy.ts
import { NextResponse, type NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const isDev = process.env.NODE_ENV === "development";
  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "object-src 'none'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
  ].join("; ");

  const headers = new Headers(request.headers);
  headers.set("x-nonce", nonce);
  headers.set("Content-Security-Policy", csp);
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", csp);
  return response;
}

export const config = {
  matcher: [{ source: "/((?!api|_next/static|_next/image|favicon.ico).*)" }],
};
```

There is a trade-off: a nonce can't go into a prerendered page shell. With `cacheComponents` on, the page has to render per request (for example, read `headers()` in `layout.tsx`). That costs the static shell. If keeping the shell matters more, look at Next's hash/SRI-based CSP option instead. Either way:
- Add a test, or a step in `check:secrets`, that fails if the production `script-src` contains `'unsafe-inline'`.
- Update the README "Security headers" and "Trade-offs" sections.

---

### 3. Cancelling in the browser doesn't cancel the backend call
**Finding:** In `app/frontend/src/lib/server/backend.ts`, `forward()` passes only `AbortSignal.timeout(timeoutMs)` to `fetchImpl`. `useListings` aborts a request whenever a newer search replaces it, and quick filter, sort or page changes do this often. Each abort ends the browser request, but the Next.js server keeps waiting up to 5 s for FastAPI and then builds a response nobody receives. `isTimeout()` also counts `AbortError` as a timeout, so once a client abort is passed through it would be logged as "timed out" by mistake.

**Proposal:** Improvement

Combine the incoming request's signal with the timeout, and handle a client abort on its own path:

```ts
const signal = AbortSignal.any([request.signal, AbortSignal.timeout(timeoutMs)]);

try {
  upstream = await fetchImpl(url, { /* ... */ signal });
} catch (error) {
  if (request.signal.aborted) {
    logger.debug(`[proxy] ${PATHS[endpoint]} cancelled by the client`);
    return new Response(null, { status: 499, headers: NO_STORE }); // nobody is listening
  }
  if (isTimeout(error)) { /* 504 as today */ }
  // ...
}

function isTimeout(error: unknown): boolean {
  return error instanceof Error && error.name === "TimeoutError";
}
```

Do the same `request.signal.aborted` check around `upstream.json()`. `AbortSignal.any` needs Node 20.3+, which the documented minimum covers. Add a test in `backend.test.ts`: build a `Request` with an `AbortController` signal, abort it while `fetchImpl` is pending, and check that the backend fetch's signal is aborted and nothing "timed out" is logged.

---

### 4. Check the new `cn` package before relying on it
**Finding:** `package.json` adds `"cn": "^0.5.2"` in place of the usual shadcn `clsx` + `tailwind-merge` helper. Every file in `src/components/ui/*` imports `cn` from `"cn"` directly, and `src/lib/utils.ts` only re-exports it. Three things need checking:
- **Class merging:** components override shadcn's default sizes, for example `<Input className="h-10">` on top of a default `h-8`, and buttons with `h-9`/`h-10`. If `cn` doesn't resolve Tailwind conflicts, both classes are applied and CSS order decides which wins.
- **Node version:** the lockfile shows `cn@0.5.2` declares `engines: node >=22`, but the READMEs say Node 20.9+. `jsdom@31` and `vitest@5` also need Node 22+.
- **Ownership:** it's a small, recently added package that installs a binary (`hasBin`), so confirm who publishes it.

**Proposal:** Improvement

Add a unit test that pins the behaviour the components depend on:

```ts
// src/lib/utils.test.ts
import { cn } from "./utils";
it("lets later Tailwind classes win", () => {
  expect(cn("h-8 px-2.5", "h-10")).toBe("px-2.5 h-10");
  expect(cn("bg-transparent", false && "x", "bg-card")).toBe("bg-card");
});
```

- If the test fails, or the package can't be vouched for, go back to the standard helper (`clsx` + `tailwind-merge` in `src/lib/utils.ts`).
- Point the `ui/*` imports at `@/lib/utils`, which is what `components.json` already configures, so the helper can be swapped in one place.
- Either raise the documented minimum to Node 22 in both READMEs, or add `"engines": { "node": ">=22" }` to `package.json` so the mismatch fails at install time.

---

### 5. The `shadcn` CLI is installed as a runtime dependency
**Finding:** In `app/frontend/package.json`, `"shadcn": "^4.24.1"` is under `dependencies`. It is the code-generation CLI, and it pulls in a large tree the app never runs: `@modelcontextprotocol/server`, `@dotenvx/dotenvx`, `execa`, `ts-morph`, `undici`, `open`, `prompts` and more. That makes production installs bigger and adds packages to scan for vulnerabilities. The only thing the app takes from it is the CSS import `@import "shadcn/tailwind.css"` in `src/app/globals.css`, which is only needed at build time.

**Proposal:** Improvement

Move `shadcn` to `devDependencies`. `pnpm build` installs devDependencies, so the CSS import still resolves.

```json
"devDependencies": {
  "shadcn": "^4.24.1",
  ...
}
```

If production images run `pnpm install --prod` before building, copy the few rules used from `shadcn/tailwind.css` into `globals.css` and drop the import. Run `pnpm install` to update `pnpm-lock.yaml`, then `pnpm build` and `pnpm check:secrets` to confirm nothing changed in the output. Use `pnpm dlx shadcn@latest add …` to add components later.
