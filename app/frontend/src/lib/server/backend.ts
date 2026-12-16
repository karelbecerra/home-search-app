import "server-only";

/**
 * The only path from this app to the FastAPI backend (design D-3, TODO.md D5).
 *
 * - The API key and backend URL come from server-only env vars and never reach the browser.
 * - Only allowlisted query parameters are copied; backend paths are constants, so request input
 *   can't change the path or host.
 * - 400/422 pass through (field-level errors for the UI); everything else that isn't a 200
 *   becomes a generic 502 `upstream_error`, a timeout becomes 504 `upstream_timeout`.
 * - Every response is `Cache-Control: no-store`. Logs never include the key or headers.
 */

export type Endpoint = "listings" | "cities";

export interface BackendEnv {
  BACKEND_API_URL?: string;
  BACKEND_API_KEY?: string;
}

/** Read at request time. These names are never NEXT_PUBLIC_, so Next.js never inlines them. */
export function backendEnv(): BackendEnv {
  return {
    BACKEND_API_URL: process.env.BACKEND_API_URL,
    BACKEND_API_KEY: process.env.BACKEND_API_KEY,
  };
}

export type FetchImpl = (input: URL, init: RequestInit) => Promise<Response>;

export interface Logger {
  error: (message: string) => void;
  debug: (message: string) => void;
}

export const BACKEND_TIMEOUT_MS = 5000;

const PATHS: Record<Endpoint, string> = {
  listings: "/v1/listings",
  cities: "/v1/cities",
};

export const ALLOWED_LISTING_PARAMS = [
  "city",
  "minPrice",
  "maxPrice",
  "minBedrooms",
  "keyword",
  "targetBudget",
  "near",
  "sort",
  "page",
  "pageSize",
] as const;

const ALLOWED_PARAMS: Record<Endpoint, readonly string[]> = {
  listings: ALLOWED_LISTING_PARAMS,
  cities: [],
};

const NO_STORE = { "Cache-Control": "no-store" };

function errorResponse(status: 502 | 504, code: string, message: string): Response {
  return Response.json(
    { error: { code, message, field: null, details: [] } },
    { status, headers: NO_STORE },
  );
}

const upstreamError = () =>
  errorResponse(502, "upstream_error", "The search service is unavailable. Please try again.");
const upstreamTimeout = () =>
  errorResponse(504, "upstream_timeout", "The search service took too long to respond.");

/** Copy only allowlisted parameters (first value of each) into a fresh query string. */
export function allowlistedParams(endpoint: Endpoint, incoming: URLSearchParams): URLSearchParams {
  const allowed = ALLOWED_PARAMS[endpoint];
  const out = new URLSearchParams();
  for (const name of allowed) {
    const value = incoming.get(name);
    if (value !== null) out.set(name, value);
  }
  return out;
}

function backendUrl(endpoint: Endpoint, base: string, params: URLSearchParams): URL | null {
  let origin: URL;
  try {
    origin = new URL(base);
  } catch {
    return null;
  }
  if (origin.protocol !== "http:" && origin.protocol !== "https:") return null;
  // Resolve the fixed path under the base URL, keeping its path prefix (a Vercel service
  // binding URL may have one): `https://h/svc` → `https://h/svc/v1/listings`.
  origin.search = "";
  origin.hash = "";
  if (!origin.pathname.endsWith("/")) origin.pathname += "/";
  const url = new URL(PATHS[endpoint].slice(1), origin);
  url.search = params.toString();
  return url;
}

function isTimeout(error: unknown): boolean {
  return error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError");
}

export async function forward(
  endpoint: Endpoint,
  request: Request,
  env: BackendEnv,
  fetchImpl: FetchImpl = fetch,
  logger: Logger = console,
  timeoutMs: number = BACKEND_TIMEOUT_MS,
): Promise<Response> {
  const missing = (["BACKEND_API_URL", "BACKEND_API_KEY"] as const).filter((name) => !env[name]);
  if (missing.length > 0) {
    logger.error(`[proxy] missing server setting(s): ${missing.join(", ")}`);
    return upstreamError();
  }

  const incoming = new URL(request.url).searchParams;
  const params = allowlistedParams(endpoint, incoming);
  const dropped = [...new Set(incoming.keys())].filter((name) => !params.has(name));
  if (dropped.length > 0) logger.debug(`[proxy] dropped parameters: ${dropped.join(", ")}`);

  const url = backendUrl(endpoint, env.BACKEND_API_URL!, params);
  if (url === null) {
    logger.error("[proxy] BACKEND_API_URL is not a valid http(s) URL");
    return upstreamError();
  }

  let upstream: Response;
  try {
    upstream = await fetchImpl(url, {
      method: "GET",
      headers: { "X-API-Key": env.BACKEND_API_KEY!, Accept: "application/json" },
      cache: "no-store",
      redirect: "error", // never re-send the key to wherever a redirect points
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch (error) {
    if (isTimeout(error)) {
      logger.error(`[proxy] ${PATHS[endpoint]} timed out after ${timeoutMs}ms`);
      return upstreamTimeout();
    }
    const reason = error instanceof Error ? error.name : "unknown";
    logger.error(`[proxy] ${PATHS[endpoint]} request failed (${reason})`);
    return upstreamError();
  }

  if (upstream.status === 200 || upstream.status === 400 || upstream.status === 422) {
    let body: unknown;
    try {
      body = await upstream.json();
    } catch (error) {
      if (isTimeout(error)) {
        logger.error(`[proxy] ${PATHS[endpoint]} timed out reading the body`);
        return upstreamTimeout();
      }
      logger.error(`[proxy] ${PATHS[endpoint]} returned ${upstream.status} with a non-JSON body`);
      return upstreamError();
    }
    return Response.json(body, { status: upstream.status, headers: NO_STORE });
  }

  logger.error(`[proxy] ${PATHS[endpoint]} returned ${upstream.status}`);
  return upstreamError();
}
