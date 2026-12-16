"use client";

import type { Ref } from "react";

import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { formatNumber } from "@/lib/search/format";
import { SORT_KEYS, SORT_LABELS, type SortKey } from "@/lib/search/types";

interface ResultsToolbarProps {
  status: "loading" | "success" | "error";
  total?: number;
  sort: SortKey;
  onSortChange: (sort: SortKey) => void;
  headingRef?: Ref<HTMLHeadingElement>;
}

export function resultsHeading(status: ResultsToolbarProps["status"], total?: number): string {
  if (status === "loading") return "Searching…";
  if (status === "error" || total === undefined) return "Results unavailable";
  if (total === 0) return "No matching listings";
  return `${formatNumber(total)} ${total === 1 ? "listing" : "listings"}`;
}

export function ResultsToolbar({
  status,
  total,
  sort,
  onSortChange,
  headingRef,
}: ResultsToolbarProps) {
  return (
    <div className="flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <p className="eyebrow">Search results</p>
        <h2
          id="results-heading"
          ref={headingRef}
          tabIndex={-1}
          aria-live="polite"
          className="text-[21px] font-bold outline-none"
        >
          {resultsHeading(status, total)}
        </h2>
      </div>
      <div className="flex items-center gap-2">
        <Label htmlFor="sort" className="text-xs font-semibold whitespace-nowrap">
          Sort by
        </Label>
        <Select value={sort} onValueChange={(value) => onSortChange(value as SortKey)}>
          <SelectTrigger id="sort" className="h-9 w-48 bg-card">
            <SelectValue />
          </SelectTrigger>
          <SelectContent position="popper" align="end">
            {SORT_KEYS.map((key) => (
              <SelectItem key={key} value={key}>
                {SORT_LABELS[key]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
