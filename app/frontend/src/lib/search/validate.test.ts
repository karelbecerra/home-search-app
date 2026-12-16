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
        near: " 22180 ",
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
        near: "22180",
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

  it("rejects a target budget above the maximum price", () => {
    const result = validateDraft(draft({ maxPrice: "400000", targetBudget: "500000" }));
    expect(result).toEqual({
      ok: false,
      errors: { targetBudget: "Target budget must lie within the price range." },
    });
  });

  it("rejects a target budget below the minimum price", () => {
    const result = validateDraft(draft({ minPrice: "600000", targetBudget: "500000" }));
    expect(result.ok).toBe(false);
    if (!result.ok) expect(Object.keys(result.errors)).toEqual(["targetBudget"]);
  });

  it("accepts a target budget on a bound", () => {
    expect(validateDraft(draft({ minPrice: "500000", targetBudget: "500000" })).ok).toBe(true);
    expect(validateDraft(draft({ maxPrice: "500000", targetBudget: "500000" })).ok).toBe(true);
  });

  it("reports only the inverted range when the range itself is wrong", () => {
    const result = validateDraft(draft({ minPrice: "600000", maxPrice: "400000", targetBudget: "500000" }));
    expect(result.ok).toBe(false);
    if (!result.ok) expect(Object.keys(result.errors)).toEqual(["minPrice"]);
  });

  it("rejects a location over 100 characters", () => {
    const result = validateDraft(draft({ near: "x".repeat(101) }));
    expect(result).toEqual({ ok: false, errors: { near: "Location is too long." } });
    expect(validateDraft(draft({ near: "x".repeat(100) })).ok).toBe(true);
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
    expect(validateDraft(draft({ city: "  ", keyword: "   ", near: " " }))).toEqual({ ok: true, values: {} });
  });
});

describe("draftFromFilters", () => {
  it("round-trips through validateDraft", () => {
    const filters = {
      city: "Vienna",
      minPrice: 1,
      maxPrice: 5,
      minBedrooms: 3,
      keyword: "pool",
      targetBudget: 4,
      near: "22180",
    };
    const result = validateDraft(draftFromFilters(filters));
    expect(result).toEqual({ ok: true, values: filters });
    expect(draftFromFilters({})).toEqual(EMPTY_DRAFT);
  });
});
