import { Info } from "lucide-react";

import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { formatBudgetDelta, formatMiles, formatPercent, formatScore } from "@/lib/search/format";

interface ScoreHintProps {
  score: number;
  budgetFit: number | null;
  budgetDelta?: number | null;
  recency: number;
  distanceMiles?: number | null;
  /** How the applied location is named, e.g. "Vienna" or "22180". */
  nearLabel?: string;
}

/** Mirrors the backend's weights table (TODO.md D9), for the tooltip only. */
function formulaText(hasBudget: boolean, hasLocation: boolean): string {
  const recency = "Recency halves every 30 days since listing.";
  const budget =
    "Budget fit is 100% up to 3% under your target and falls faster above it (0 at 30% over, 60% under).";
  const location = "Proximity halves every 5 miles from the location.";
  if (hasBudget && hasLocation)
    return `50% budget fit, 30% proximity and 20% recency. ${budget} ${location} ${recency}`;
  if (hasBudget) return `70% budget fit plus 30% recency. ${budget} ${recency}`;
  if (hasLocation) return `70% proximity plus 30% recency. ${location} ${recency}`;
  return `Recency only. ${recency} A target budget or a location adds price fit or distance.`;
}

/** Relevance score plus why: budget fit with its direction, distance, and recency. */
export function ScoreHint({
  score,
  budgetFit,
  budgetDelta = null,
  recency,
  distanceMiles = null,
  nearLabel,
}: ScoreHintProps) {
  const parts: string[] = [];
  if (budgetFit !== null) {
    const direction = budgetDelta === null ? "" : ` (${formatBudgetDelta(budgetDelta)})`;
    parts.push(`Budget fit ${formatPercent(budgetFit)}${direction}`);
  }
  if (distanceMiles !== null) {
    parts.push(`${formatMiles(distanceMiles)} from ${nearLabel ?? "your location"}`);
  }
  parts.push(`recency ${formatPercent(recency)}`);

  return (
    <div className="mt-3 rounded-lg bg-muted px-3 py-2 text-xs">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">Relevance {formatScore(score)}</span>
        <Tooltip>
          <TooltipTrigger asChild>
            <button
              type="button"
              className="rounded-full text-muted-foreground hover:text-foreground"
              aria-label="How relevance is calculated"
            >
              <Info aria-hidden="true" className="size-3.5" />
            </button>
          </TooltipTrigger>
          <TooltipContent className="max-w-64">
            {formulaText(budgetFit !== null, distanceMiles !== null)}
          </TooltipContent>
        </Tooltip>
      </div>
      <p className="mt-0.5 text-muted-foreground">
        {parts.length === 1 ? (
          <>
            Based on recency only ({formatPercent(recency)}). Add a target budget or a location to
            rank by price fit or distance.
          </>
        ) : (
          parts.join(" · ")
        )}
      </p>
    </div>
  );
}
