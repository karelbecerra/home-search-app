const usd = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});
const plain = new Intl.NumberFormat("en-US");

export const formatPrice = (value: number): string => usd.format(value);

export const formatNumber = (value: number): string => plain.format(value);

/** 0.94 -> "94%". */
export const formatPercent = (fraction: number): string => `${Math.round(fraction * 100)}%`;

/** -0.05 -> "5% under target", 0.12 -> "12% over target", anything under 0.5% -> "on target". */
export function formatBudgetDelta(delta: number): string {
  const percent = Math.round(Math.abs(delta) * 100);
  if (percent === 0) return "on target";
  return `${percent}% ${delta > 0 ? "over" : "under"} target`;
}

/**
 * How to name the applied location: the city's name as the API lists it when it matches
 * ignoring case ("vienna" -> "Vienna"), otherwise the value as applied (a zip such as "22180").
 */
export function locationLabel(near: string, cities: readonly string[]): string {
  const key = near.trim().toLowerCase();
  return cities.find((city) => city.toLowerCase() === key) ?? near.trim();
}

/** 2.4 -> "2.4 mi", 0 -> "0.0 mi". */
export const formatMiles = (miles: number): string => `${miles.toFixed(1)} mi`;

/** 69 -> "69", 68.6 -> "68.6". */
export const formatScore = (score: number): string =>
  Number.isInteger(score) ? String(score) : score.toFixed(1);

const plural = (n: number, one: string, many: string) => `${formatNumber(n)} ${n === 1 ? one : many}`;

/** "3 beds · 2.5 baths · 1,400 sqft". */
export function formatFacts(bedrooms: number, bathrooms: number, sqft: number): string {
  return [
    plural(bedrooms, "bed", "beds"),
    plural(bathrooms, "bath", "baths"),
    `${formatNumber(sqft)} sqft`,
  ].join(" · ");
}

/** Whole days from an ISO date (YYYY-MM-DD) to `today`, both as local calendar dates. */
export function daysSince(isoDate: string, today: Date): number {
  const [year, month, day] = isoDate.split("-").map(Number);
  const listed = Date.UTC(year, month - 1, day);
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((now - listed) / 86_400_000);
}

/** "Listed today", "Listed yesterday", "Listed 12 days ago". Future dates count as today. */
export function formatListed(isoDate: string, today: Date = new Date()): string {
  const days = daysSince(isoDate, today);
  if (days <= 0) return "Listed today";
  if (days === 1) return "Listed yesterday";
  return `Listed ${formatNumber(days)} days ago`;
}

/** "Mar 4, 2026" for the <time> title. */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
}
