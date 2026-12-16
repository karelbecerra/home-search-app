import { LIMITS, parseWholeNumber } from "./validate";
import { type AppliedSearch, SORT_KEYS, type SearchFilters, type SortKey } from "./types";

/**
 * The URL is the source of truth for the applied search (design D-5). Parsing is lenient:
 * a malformed value is ignored rather than breaking the page. Cross-field rules (such as
 * minPrice > maxPrice) are left to the server, so a shared URL shows the server's message.
 */

type Params = Pick<URLSearchParams, "get">;

function wholeNumber(params: Params, name: string, min: number, max: number): number | undefined {
  const raw = params.get(name);
  if (raw === null) return undefined;
  const value = parseWholeNumber(raw);
  return value !== null && value >= min && value <= max ? value : undefined;
}

function text(params: Params, name: string): string | undefined {
  const value = params.get(name)?.trim();
  return value && value.length <= LIMITS.maxTextLength ? value : undefined;
}

export function parseSearchParams(params: Params): AppliedSearch {
  const filters: SearchFilters = {};
  const city = text(params, "city");
  const keyword = text(params, "keyword");
  const minPrice = wholeNumber(params, "minPrice", 0, LIMITS.maxPrice);
  const maxPrice = wholeNumber(params, "maxPrice", 0, LIMITS.maxPrice);
  const minBedrooms = wholeNumber(params, "minBedrooms", 0, LIMITS.maxBedrooms);
  const targetBudget = wholeNumber(params, "targetBudget", 1, LIMITS.maxPrice);
  const near = text(params, "near");
  if (city !== undefined) filters.city = city;
  if (minPrice !== undefined) filters.minPrice = minPrice;
  if (maxPrice !== undefined) filters.maxPrice = maxPrice;
  if (minBedrooms !== undefined) filters.minBedrooms = minBedrooms;
  if (keyword !== undefined) filters.keyword = keyword;
  if (targetBudget !== undefined) filters.targetBudget = targetBudget;
  if (near !== undefined) filters.near = near;

  const rawSort = params.get("sort");
  const sort: SortKey = SORT_KEYS.includes(rawSort as SortKey) ? (rawSort as SortKey) : "relevance";
  const page = wholeNumber(params, "page", 1, Number.MAX_SAFE_INTEGER) ?? 1;
  return { filters, sort, page };
}

/** Canonical query string: fixed order, defaults (sort=relevance, page=1) omitted. */
export function toSearchParams(search: AppliedSearch): URLSearchParams {
  const params = new URLSearchParams();
  const { filters } = search;
  if (filters.city !== undefined) params.set("city", filters.city);
  if (filters.minPrice !== undefined) params.set("minPrice", String(filters.minPrice));
  if (filters.maxPrice !== undefined) params.set("maxPrice", String(filters.maxPrice));
  if (filters.minBedrooms !== undefined) params.set("minBedrooms", String(filters.minBedrooms));
  if (filters.keyword !== undefined) params.set("keyword", filters.keyword);
  if (filters.targetBudget !== undefined) params.set("targetBudget", String(filters.targetBudget));
  if (filters.near !== undefined) params.set("near", filters.near);
  if (search.sort !== "relevance") params.set("sort", search.sort);
  if (search.page !== 1) params.set("page", String(search.page));
  return params;
}

/** "?city=Vienna" or "?" for the default search (so router.push always changes the URL). */
export function toHref(search: AppliedSearch): string {
  return `?${toSearchParams(search).toString()}`;
}

export function hasFilters(filters: SearchFilters): boolean {
  return Object.values(filters).some((value) => value !== undefined);
}
