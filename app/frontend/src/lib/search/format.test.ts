import { describe, expect, it } from "vitest";

import {
  daysSince,
  formatBudgetDelta,
  formatMiles,
  locationLabel,
  formatDate,
  formatFacts,
  formatListed,
  formatPercent,
  formatPrice,
  formatScore,
} from "./format";

const TODAY = new Date(2026, 11, 16); // local Dec 16, 2026

describe("formatters", () => {
  it("formats prices in USD without cents", () => {
    expect(formatPrice(450000)).toBe("$450,000");
    expect(formatPrice(1_250_000)).toBe("$1,250,000");
  });

  it("formats fractions as whole percentages", () => {
    expect(formatPercent(0.94)).toBe("94%");
    expect(formatPercent(0.093)).toBe("9%");
    expect(formatPercent(1)).toBe("100%");
    expect(formatPercent(0)).toBe("0%");
  });

  it("shows whole scores without a decimal", () => {
    expect(formatScore(69)).toBe("69");
    expect(formatScore(68.6)).toBe("68.6");
    expect(formatScore(100)).toBe("100");
  });

  it("formats listing facts with singular and plural", () => {
    expect(formatFacts(3, 2.5, 1400)).toBe("3 beds · 2.5 baths · 1,400 sqft");
    expect(formatFacts(1, 1, 720)).toBe("1 bed · 1 bath · 720 sqft");
  });

  it("counts calendar days since the listing date", () => {
    expect(daysSince("2026-12-16", TODAY)).toBe(0);
    expect(daysSince("2026-12-10", TODAY)).toBe(6);
    expect(daysSince("2026-09-04", TODAY)).toBe(103);
    expect(daysSince("2026-03-01", new Date(2026, 3, 1))).toBe(31); // across a DST change
  });

  it.each([
    ["2026-12-16", "Listed today"],
    ["2026-12-20", "Listed today"],
    ["2026-12-15", "Listed yesterday"],
    ["2026-12-04", "Listed 12 days ago"],
    ["2025-12-16", "Listed 365 days ago"],
  ])("relative listed date for %s", (iso, text) => {
    expect(formatListed(iso, TODAY)).toBe(text);
  });

  it("formats an ISO date for display", () => {
    expect(formatDate("2026-09-04")).toBe("Sep 4, 2026");
  });
});

describe("formatBudgetDelta", () => {
  it.each([
    [-0.05, "5% under target"],
    [0.12, "12% over target"],
    [-0.03, "3% under target"],
    [0, "on target"],
    [0.004, "on target"],
    [-0.004, "on target"],
    [0.005, "1% over target"],
    [-0.6, "60% under target"],
  ])("%s -> %s", (delta, text) => {
    expect(formatBudgetDelta(delta)).toBe(text);
  });
});

describe("formatMiles", () => {
  it("always shows one decimal", () => {
    expect(formatMiles(2.4)).toBe("2.4 mi");
    expect(formatMiles(0)).toBe("0.0 mi");
    expect(formatMiles(12)).toBe("12.0 mi");
  });
});

describe("locationLabel", () => {
  const cities = ["Reston", "Vienna"];
  it("uses the city's own spelling when it matches ignoring case", () => {
    expect(locationLabel(" vIENNA ", cities)).toBe("Vienna");
  });
  it("keeps a zip or an unknown place as applied", () => {
    expect(locationLabel("22180", cities)).toBe("22180");
    expect(locationLabel("Herndon", cities)).toBe("Herndon");
  });
});
