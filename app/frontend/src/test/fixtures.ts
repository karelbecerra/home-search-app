import type { Listing, ListingsPage } from "@/lib/search/types";

/** Test-only listing records; never the seed or demo data. */
export function makeListing(overrides: Partial<Listing> = {}): Listing {
  return {
    source: "MLS_T",
    id: "T1",
    address: "1 Test Lane",
    city: "Testville",
    state: "VA",
    zip: "22000",
    price: 450000,
    bedrooms: 3,
    bathrooms: 2,
    sqft: 1400,
    listedDate: "2026-12-10",
    status: "active",
    description: "A fixture home near the park.",
    score: 88.5,
    budgetFit: 0.9,
    budgetDelta: -0.1,
    recency: 0.8,
    proximity: null,
    distanceMiles: null,
    alsoListedOn: [],
    ...overrides,
  };
}

export function makePage(items: Listing[], overrides: Partial<ListingsPage> = {}): ListingsPage {
  return {
    items,
    page: 1,
    pageSize: 6,
    total: items.length,
    totalPages: items.length === 0 ? 0 : 1,
    sort: "relevance",
    ...overrides,
  };
}
