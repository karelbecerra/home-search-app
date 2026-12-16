import { Info } from "lucide-react";

import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { formatPercent, formatScore } from "@/lib/search/format";

interface ScoreHintProps {
  score: number;
  budgetFit: number | null;
  recency: number;
}

/** Relevance score plus why (design D3): the two parts with a target budget, recency only without. */
export function ScoreHint({ score, budgetFit, recency }: ScoreHintProps) {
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
            With a target budget: 70% budget fit plus 30% recency. Without one: recency only.
            Recency halves every 30 days since listing.
          </TooltipContent>
        </Tooltip>
      </div>
      <p className="mt-0.5 text-muted-foreground">
        {budgetFit === null ? (
          <>
            Based on recency only ({formatPercent(recency)}). Add a target budget to rank by
            price fit.
          </>
        ) : (
          <>
            Budget fit {formatPercent(budgetFit)} · recency {formatPercent(recency)}
          </>
        )}
      </p>
    </div>
  );
}
