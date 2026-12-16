import type { FieldErrors, FilterDraft, SearchFilters } from "./types";

/**
 * Client-side mirror of the backend's parameter rules, for fast feedback. The server stays
 * authoritative and its errors are always shown too.
 */

export const LIMITS = {
  maxPrice: 100_000_000,
  maxBedrooms: 20,
  maxTextLength: 100,
} as const;

export const EMPTY_DRAFT: FilterDraft = {
  city: "",
  minPrice: "",
  maxPrice: "",
  minBedrooms: "",
  keyword: "",
  targetBudget: "",
  near: "",
};

/** Digits, optionally grouped with commas ("500,000"). Returns null when not a whole number. */
export function parseWholeNumber(raw: string): number | null {
  const text = raw.trim();
  if (!/^(\d+|\d{1,3}(,\d{3})+)$/.test(text)) return null;
  const value = Number(text.replaceAll(",", ""));
  return Number.isSafeInteger(value) ? value : null;
}

type NumberRule = { min: number; max: number; message: string };

function checkNumber(raw: string, rule: NumberRule): { value?: number; error?: string } {
  if (raw.trim() === "") return {};
  const value = parseWholeNumber(raw);
  if (value === null || value < rule.min || value > rule.max) return { error: rule.message };
  return { value };
}

const PRICE_RULE: NumberRule = {
  min: 0,
  max: LIMITS.maxPrice,
  message: "Enter a whole dollar amount, like 450000.",
};
const BUDGET_RULE: NumberRule = {
  min: 1,
  max: LIMITS.maxPrice,
  message: "Enter a whole dollar amount greater than 0.",
};
const BEDROOMS_RULE: NumberRule = {
  min: 0,
  max: LIMITS.maxBedrooms,
  message: `Enter a whole number from 0 to ${LIMITS.maxBedrooms}.`,
};

export type ValidationResult =
  | { ok: true; values: SearchFilters }
  | { ok: false; errors: FieldErrors };

export function validateDraft(draft: FilterDraft): ValidationResult {
  const errors: FieldErrors = {};
  const values: SearchFilters = {};

  const city = draft.city.trim();
  if (city.length > LIMITS.maxTextLength) errors.city = "City is too long.";
  else if (city) values.city = city;

  const keyword = draft.keyword.trim();
  if (keyword.length > LIMITS.maxTextLength)
    errors.keyword = `Use at most ${LIMITS.maxTextLength} characters.`;
  else if (keyword) values.keyword = keyword;

  const near = draft.near.trim();
  if (near.length > LIMITS.maxTextLength) errors.near = "Location is too long.";
  else if (near) values.near = near;

  const numeric = [
    ["minPrice", PRICE_RULE],
    ["maxPrice", PRICE_RULE],
    ["minBedrooms", BEDROOMS_RULE],
    ["targetBudget", BUDGET_RULE],
  ] as const;
  for (const [field, rule] of numeric) {
    const { value, error } = checkNumber(draft[field], rule);
    if (error) errors[field] = error;
    else if (value !== undefined) values[field] = value;
  }

  if (
    values.minPrice !== undefined &&
    values.maxPrice !== undefined &&
    values.minPrice > values.maxPrice
  ) {
    errors.minPrice = "Minimum price must not exceed the maximum price.";
  } else if (
    values.targetBudget !== undefined &&
    ((values.minPrice !== undefined && values.targetBudget < values.minPrice) ||
      (values.maxPrice !== undefined && values.targetBudget > values.maxPrice))
  ) {
    errors.targetBudget = "Target budget must lie within the price range.";
  }

  return Object.keys(errors).length > 0 ? { ok: false, errors } : { ok: true, values };
}

/** Pre-fill the form from an applied search (for example after Back or a shared link). */
export function draftFromFilters(filters: SearchFilters): FilterDraft {
  const text = (value: number | string | undefined) => (value === undefined ? "" : String(value));
  return {
    city: text(filters.city),
    minPrice: text(filters.minPrice),
    maxPrice: text(filters.maxPrice),
    minBedrooms: text(filters.minBedrooms),
    keyword: text(filters.keyword),
    targetBudget: text(filters.targetBudget),
    near: text(filters.near),
  };
}
