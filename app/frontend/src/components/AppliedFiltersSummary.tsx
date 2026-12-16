import { formatPrice } from "@/lib/search/format";
import type { SearchFilters } from "@/lib/search/types";

function chips(filters: SearchFilters, nearLabel?: string): string[] {
  const out: string[] = [];
  if (filters.city) out.push(filters.city);
  const { minPrice: min, maxPrice: max } = filters;
  if (min !== undefined && max !== undefined) out.push(`${formatPrice(min)} – ${formatPrice(max)}`);
  else if (min !== undefined) out.push(`From ${formatPrice(min)}`);
  else if (max !== undefined) out.push(`Up to ${formatPrice(max)}`);
  if (filters.minBedrooms !== undefined) out.push(`${filters.minBedrooms}+ beds`);
  if (filters.keyword) out.push(`“${filters.keyword}”`);
  if (filters.targetBudget !== undefined) out.push(`Budget ${formatPrice(filters.targetBudget)}`);
  if (filters.near) out.push(`Near ${nearLabel ?? filters.near}`);
  return out;
}

interface AppliedFiltersSummaryProps {
  filters: SearchFilters;
  /** How the applied location is named (see `locationLabel`); defaults to the value itself. */
  nearLabel?: string;
}

export function AppliedFiltersSummary({ filters, nearLabel }: AppliedFiltersSummaryProps) {
  const items = chips(filters, nearLabel);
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
