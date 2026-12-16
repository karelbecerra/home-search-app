/**
 * Hand-maintained mirror of the backend API contract (the home-search-api README, section "API").
 * The frontend never imports backend code; update this file when the contract changes.
 */

export const SORT_KEYS = ["relevance", "price_asc", "price_desc", "newest"] as const;
export type SortKey = (typeof SORT_KEYS)[number];

export const SORT_LABELS: Record<SortKey, string> = {
  relevance: "Relevance",
  price_asc: "Price: low to high",
  price_desc: "Price: high to low",
  newest: "Newest",
};

export type ListingStatus = "active" | "pending" | "sold";

export interface Listing {
  source: string;
  id: string;
  address: string;
  city: string;
  state: string;
  zip: string;
  price: number;
  bedrooms: number;
  bathrooms: number;
  sqft: number;
  listedDate: string; // ISO date, YYYY-MM-DD
  status: ListingStatus;
  description: string;
  score: number; // 0-100, one decimal
  budgetFit: number | null; // 0-1; null without a target budget
  budgetDelta: number | null; // (price - target) / target, e.g. -0.1 = 10% under; null without one
  recency: number; // 0-1
  proximity: number | null; // 0-1; null without a location (near)
  distanceMiles: number | null; // miles from the near anchor, one decimal; null without one
  alsoListedOn: string[];
}

export interface ListingsPage {
  items: Listing[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
  sort: SortKey;
}

export interface CitiesResponse {
  items: string[];
}

export interface ApiErrorDetail {
  field: string | null;
  code: string;
  message: string;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    field: string | null;
    details: ApiErrorDetail[];
  };
}

/** Applied, validated filter values. Absent means "no filter". */
export interface SearchFilters {
  city?: string;
  minPrice?: number;
  maxPrice?: number;
  minBedrooms?: number;
  keyword?: string;
  targetBudget?: number;
  /** A city or 5-digit zip that ranks closer homes higher; never filters. */
  near?: string;
}

/** The search that is in the URL and being shown. */
export interface AppliedSearch {
  filters: SearchFilters;
  sort: SortKey;
  page: number;
}

/** What the user is typing: one string per input, applied only on "Apply Filters". */
export interface FilterDraft {
  city: string;
  minPrice: string;
  maxPrice: string;
  minBedrooms: string;
  keyword: string;
  targetBudget: string;
  near: string;
}

export type FilterField = keyof FilterDraft;
export type FieldErrors = Partial<Record<FilterField, string>>;

export const FILTER_FIELDS: readonly FilterField[] = [
  "city",
  "minPrice",
  "maxPrice",
  "minBedrooms",
  "keyword",
  "targetBudget",
  "near",
];

export const PAGE_SIZE = 6;
