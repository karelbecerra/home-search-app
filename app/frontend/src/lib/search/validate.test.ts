import { describe, expect, it } from "vitest";

import { EMPTY_DRAFT, draftFromFilters, parseWholeNumber, validateDraft } from "./validate";
import type { FilterDraft } from "./types";

const draft = (overrides: Partial<FilterDraft>): FilterDraft => ({ ...EMPTY_DRAFT, ...overrides });

describe("parseWholeNumber", () => {
  it.each([
    ["450000", 450000],
    [" 450000 ", 450000],
    ["450,000", 450000],
    ["0", 0],
  ])("accepts %j", (raw, value) => expect(parseWholeNumber(raw)).toBe(value));

  it.each(["", "abc", "-1", "1.5", "1e6", "45,00", "4,50,000", "12 000", "+5"])(
    "rejects %j",
    (raw) => expect(parseWholeNumber(raw)).toBeNull(),
  );
});

describe("validateDraft", () => {
  it("accepts an empty form as no filters", () => {
    expect(validateDraft(EMPTY_DRAFT)).toEqual({ ok: true, values: {} });
  });

  it("returns trimmed, typed values", () => {
    const result = validateDraft(
      draft({
        city: " Vienna ",
        minPrice: "400,000",
        maxPrice: "500000",
        minBedrooms: "3",
        keyword: "  metro ",
        targetBudget: "450000",
      }),
    );
    expect(result).toEqual({
      ok: true,
      values: {
        city: "Vienna",
        minPrice: 400000,
        maxPrice: 500000,
        minBedrooms: 3,
        keyword: "metro",
        targetBudget: 450000,
      },
    });
  });

  it("rejects a minimum price above the maximum", () => {
    const result = validateDraft(draft({ minPrice: "600000", maxPrice: "400000" }));
    expect(result).toEqual({
      ok: false,
      errors: { minPrice: "Minimum price must not exceed the maximum price." },
    });
  });

  it("accepts equal bounds", () => {
    expect(validateDraft(draft({ minPrice: "470000", maxPrice: "470000" })).ok).toBe(true);
  });

  it.each([
    ["minPrice", "-5"],
    ["minPrice", "12.5"],
    ["maxPrice", "abc"],
    ["maxPrice", "100000001"],
    ["targetBudget", "0"],
    ["targetBudget", "-1"],
    ["minBedrooms", "21"],
    ["minBedrooms", "2.5"],
    ["minBedrooms", "-1"],
  ] as const)("rejects %s = %j", (field, value) => {
    const result = validateDraft(draft({ [field]: value }));
    expect(result.ok).toBe(false);
    if (!result.ok) expect(Object.keys(result.errors)).toEqual([field]);
  });

  it("accepts the range boundaries", () => {
    expect(validateDraft(draft({ minBedrooms: "0", targetBudget: "1" })).ok).toBe(true);
    expect(validateDraft(draft({ minBedrooms: "20", maxPrice: "100000000" })).ok).toBe(true);
  });

  it("reports every invalid field at once", () => {
    const result = validateDraft(draft({ minPrice: "x", minBedrooms: "99", keyword: "k".repeat(101) }));
    expect(result.ok).toBe(false);
    if (!result.ok) expect(Object.keys(result.errors).sort()).toEqual(["keyword", "minBedrooms", "minPrice"]);
  });

  it("treats whitespace-only text as empty", () => {
    expect(validateDraft(draft({ city: "  ", keyword: "   " }))).toEqual({ ok: true, values: {} });
  });
});

describe("draftFromFilters", () => {
  it("round-trips through validateDraft", () => {
    const filters = { city: "Vienna", minPrice: 1, maxPrice: 2, minBedrooms: 3, keyword: "pool", targetBudget: 4 };
    const result = validateDraft(draftFromFilters(filters));
    expect(result).toEqual({ ok: true, values: filters });
    expect(draftFromFilters({})).toEqual(EMPTY_DRAFT);
  });
});
