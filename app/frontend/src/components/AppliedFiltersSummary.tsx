import { formatPrice } from "@/lib/search/format";
import type { SearchFilters } from "@/lib/search/types";

function chips(filters: SearchFilters): string[] {
  const out: string[] = [];
  if (filters.city) out.push(filters.city);
  const { minPrice: min, maxPrice: max } = filters;
  if (min !== undefined && max !== undefined) out.push(`${formatPrice(min)} – ${formatPrice(max)}`);
  else if (min !== undefined) out.push(`From ${formatPrice(min)}`);
  else if (max !== undefined) out.push(`Up to ${formatPrice(max)}`);
  if (filters.minBedrooms !== undefined) out.push(`${filters.minBedrooms}+ beds`);
  if (filters.keyword) out.push(`“${filters.keyword}”`);
  if (filters.targetBudget !== undefined) out.push(`Budget ${formatPrice(filters.targetBudget)}`);
  return out;
}

export function AppliedFiltersSummary({ filters }: { filters: SearchFilters }) {
  const items = chips(filters);
  if (items.length === 0) {
    return <p className="text-xs text-muted-foreground">No filters applied: showing all listings.</p>;
  }
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="text-xs text-muted-foreground">Filters:</span>
      <ul className="contents">
        {items.map((label) => (
          <li
            key={label}
            className="rounded-full bg-secondary px-2.5 py-1 text-xs text-secondary-foreground"
          >
            {label}
          </li>
        ))}
      </ul>
    </div>
  );
}
