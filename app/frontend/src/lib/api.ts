import { type AppliedSearch, type ApiErrorBody, type ApiErrorDetail, type CitiesResponse, type ListingsPage, PAGE_SIZE } from "./search/types";
import { toSearchParams } from "./search/url";

/**
 * The only module that calls `fetch` from the browser. It talks to the same-origin proxy
 * (/api/*), never to the backend directly.
 */

export class ApiRequestError extends Error {
  constructor(
    readonly status: number, // 0 for network failures
    readonly code: string,
    message: string,
    readonly field: string | null = null,
    readonly details: ApiErrorDetail[] = [],
  ) {
    super(message);
    this.name = "ApiRequestError";
  }

  /** 400/422: the request itself was rejected; show the message next to the field. */
  get isValidation(): boolean {
    return this.status === 400 || this.status === 422;
  }
}

const GENERIC_MESSAGE = "We couldn't load listings right now.";

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
}

function isErrorBody(body: unknown): body is ApiErrorBody {
  const error = (body as ApiErrorBody | null)?.error;
  return typeof error?.code === "string" && typeof error?.message === "string";
}

async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { signal, headers: { Accept: "application/json" }, cache: "no-store" });
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new ApiRequestError(0, "network_error", GENERIC_MESSAGE);
  }

  let body: unknown = null;
  try {
    body = await response.json();
  } catch (error) {
    if (isAbort(error)) throw error;
  }

  if (response.ok && body !== null) return body as T;
  if (isErrorBody(body)) {
    const { code, message, field, details } = body.error;
    return Promise.reject(new ApiRequestError(response.status, code, message, field, details ?? []));
  }
  throw new ApiRequestError(response.status, "unexpected_response", GENERIC_MESSAGE);
}

/** Same-origin URL for a search; the page size is fixed by the UI. */
export function listingsUrl(search: AppliedSearch): string {
  const params = toSearchParams(search);
  params.set("pageSize", String(PAGE_SIZE));
  if (!params.has("page")) params.set("page", "1");
  return `/api/listings?${params.toString()}`;
}

export function fetchListings(url: string, signal?: AbortSignal): Promise<ListingsPage> {
  return getJson<ListingsPage>(url, signal);
}

export function fetchCities(signal?: AbortSignal): Promise<CitiesResponse> {
  return getJson<CitiesResponse>("/api/cities", signal);
}

export function toApiError(error: unknown): ApiRequestError {
  return error instanceof ApiRequestError
    ? error
    : new ApiRequestError(0, "unexpected_error", GENERIC_MESSAGE);
}
