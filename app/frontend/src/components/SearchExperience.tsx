"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useRef } from "react";

import { TooltipProvider } from "@/components/ui/tooltip";
import { fetchCities, fetchListings } from "@/lib/api";
import {
  type AppliedSearch,
  FILTER_FIELDS,
  type FieldErrors,
  type FilterField,
  type SearchFilters,
  type SortKey,
} from "@/lib/search/types";
import { locationLabel } from "@/lib/search/format";
import { parseSearchParams, toHref } from "@/lib/search/url";
import { useCities } from "@/lib/use-cities";
import { useListings } from "@/lib/use-listings";

import { FilterPanel } from "./FilterPanel";
import { ResultsView } from "./ResultsView";

interface SearchExperienceProps {
  /** Injection points for tests; the app uses the real API client. */
  listingsFetcher?: typeof fetchListings;
  citiesFetcher?: typeof fetchCities;
}

function isFilterField(field: string | null): field is FilterField {
  return field !== null && (FILTER_FIELDS as readonly string[]).includes(field);
}

/**
 * The client boundary of the search page. The URL is the source of truth for the applied
 * search (design D-5): every action pushes a new URL, and the results follow it, so the
 * back button and shared links work.
 */
export function SearchExperience({
  listingsFetcher = fetchListings,
  citiesFetcher = fetchCities,
}: SearchExperienceProps) {
  const router = useRouter();
  const params = useSearchParams();
  const applied = parseSearchParams(new URLSearchParams(params.toString()));
  const listings = useListings(applied, listingsFetcher);
  const { cities, failed: citiesFailed } = useCities(citiesFetcher);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const near = applied.filters.near;
  const nearLabel = near === undefined ? undefined : locationLabel(near, cities);

  function go(next: AppliedSearch) {
    router.push(toHref(next), { scroll: false });
    headingRef.current?.focus();
  }

  const onApply = (filters: SearchFilters) => go({ filters, sort: applied.sort, page: 1 });
  const onReset = () => go({ filters: {}, sort: "relevance", page: 1 });
  const onSortChange = (sort: SortKey) => go({ ...applied, sort, page: 1 });
  const onPageChange = (page: number) => go({ ...applied, page });

  const serverErrors: FieldErrors = {};
  if (listings.status === "error" && listings.error.isValidation && isFilterField(listings.error.field)) {
    serverErrors[listings.error.field] = listings.error.message;
  }

  // Remount the form when the applied filters change (back button, shared URL, Reset), so the
  // inputs always start from what is actually applied.
  const formKey = toHref({ filters: applied.filters, sort: "relevance", page: 1 });

  return (
    <TooltipProvider>
      <div className="mt-6 grid gap-[22px] lg:grid-cols-[300px_minmax(0,1fr)] lg:items-start">
        <FilterPanel
          key={formKey}
          applied={applied.filters}
          cities={cities}
          citiesFailed={citiesFailed}
          serverErrors={serverErrors}
          onApply={onApply}
          onReset={onReset}
        />
        <ResultsView
          state={listings}
          applied={applied}
          headingRef={headingRef}
          onSortChange={onSortChange}
          onPageChange={onPageChange}
          onRetry={listings.retry}
          onReset={onReset}
          nearLabel={nearLabel}
        />
      </div>
    </TooltipProvider>
  );
}
