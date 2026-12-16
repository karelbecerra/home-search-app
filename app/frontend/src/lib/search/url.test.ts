import { describe, expect, it } from "vitest";

import type { AppliedSearch } from "./types";
import { hasFilters, parseSearchParams, toHref, toSearchParams } from "./url";

const parse = (query: string) => parseSearchParams(new URLSearchParams(query));

describe("parseSearchParams", () => {
  it("defaults to an unfiltered first page by relevance", () => {
    expect(parse("")).toEqual({ filters: {}, sort: "relevance", page: 1 });
  });

  it("reads every field", () => {
    expect(
      parse("city=Vienna&minPrice=1&maxPrice=2&minBedrooms=3&keyword=pool&targetBudget=4&sort=price_asc&page=2"),
    ).toEqual({
      filters: { city: "Vienna", minPrice: 1, maxPrice: 2, minBedrooms: 3, keyword: "pool", targetBudget: 4 },
      sort: "price_asc",
      page: 2,
    });
  });

  it.each([
    "minPrice=abc",
    "minPrice=-1",
    "maxPrice=1.5",
    "minBedrooms=99",
    "targetBudget=0",
    "city=%20%20",
    `keyword=${"k".repeat(101)}`,
  ])("ignores an invalid value (%s)", (query) => {
    expect(parse(query).filters).toEqual({});
  });

  it.each(["sort=cheapest", "sort="])("falls back to relevance for %s", (query) => {
    expect(parse(query).sort).toBe("relevance");
  });

  it.each(["page=0", "page=-2", "page=abc", "page=1.5"])("falls back to page 1 for %s", (query) => {
    expect(parse(query).page).toBe(1);
  });

  it("keeps an inverted price range for the server to reject", () => {
    expect(parse("minPrice=600000&maxPrice=400000").filters).toEqual({ minPrice: 600000, maxPrice: 400000 });
  });

  it("ignores unknown parameters", () => {
    expect(parse("debug=1&utm_source=x")).toEqual(parse(""));
  });
});

describe("toSearchParams", () => {
  it("omits defaults and keeps a fixed order", () => {
    const search: AppliedSearch = {
      filters: { near: "22180", targetBudget: 500000, city: "Vienna", minBedrooms: 3 },
      sort: "relevance",
      page: 1,
    };
    expect(toSearchParams(search).toString()).toBe(
      "city=Vienna&minBedrooms=3&targetBudget=500000&near=22180",
    );
  });

  it("round-trips through parseSearchParams", () => {
    const search: AppliedSearch = {
      filters: {
        city: "Falls Church",
        minPrice: 0,
        maxPrice: 900000,
        keyword: "2-car garage & pool",
        near: "Vienna",
      },
      sort: "newest",
      page: 3,
    };
    expect(parseSearchParams(toSearchParams(search))).toEqual(search);
  });

  it("ignores a blank or too long location", () => {
    expect(parseSearchParams(new URLSearchParams("near=%20%20")).filters).toEqual({});
    expect(parseSearchParams(new URLSearchParams(`near=${"x".repeat(101)}`)).filters).toEqual({});
    expect(parseSearchParams(new URLSearchParams("near=%2022180%20")).filters).toEqual({ near: "22180" });
  });

  it("renders the default search as a bare '?'", () => {
    expect(toHref({ filters: {}, sort: "relevance", page: 1 })).toBe("?");
  });
});

describe("hasFilters", () => {
  it("is false only without any filter", () => {
    expect(hasFilters({})).toBe(false);
    expect(hasFilters({ minBedrooms: 0 })).toBe(true);
  });
});
