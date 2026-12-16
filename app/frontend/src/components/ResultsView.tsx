"use client";

import { CircleAlert, SearchX } from "lucide-react";
import type { Ref } from "react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { AppliedSearch, SortKey } from "@/lib/search/types";
import type { ListingsState } from "@/lib/use-listings";

import { AppliedFiltersSummary } from "./AppliedFiltersSummary";
import { Pagination } from "./Pagination";
import { PropertyCard } from "./PropertyCard";
import { ResultsToolbar } from "./ResultsToolbar";
import { CardSkeletons } from "./SearchSkeleton";

interface ResultsViewProps {
  state: ListingsState;
  applied: AppliedSearch;
  headingRef?: Ref<HTMLHeadingElement>;
  onSortChange: (sort: SortKey) => void;
  onPageChange: (page: number) => void;
  onRetry: () => void;
  onReset: () => void;
  today?: Date;
  /** How the applied location is named on the summary and the cards. */
  nearLabel?: string;
}

/** Switches between loading, error, empty and results (design D-6). */
export function ResultsView({
  state,
  applied,
  headingRef,
  onSortChange,
  onPageChange,
  onRetry,
  onReset,
  today,
  nearLabel,
}: ResultsViewProps) {
  const loading = state.status === "loading";
  return (
    <section aria-labelledby="results-heading" className="min-w-0">
      <ResultsToolbar
        status={state.status}
        total={state.data?.total}
        sort={applied.sort}
        onSortChange={onSortChange}
        headingRef={headingRef}
      />
      <div className="mt-2 mb-4">
        <AppliedFiltersSummary filters={applied.filters} nearLabel={nearLabel} />
      </div>

      <div aria-busy={loading} className="min-w-0">
        {loading && (
          <>
            <p className="sr-only" role="status">
              Loading listings…
            </p>
            <CardSkeletons />
          </>
        )}

        {state.status === "error" && (
          <ErrorState
            message={state.error.message}
            validation={state.error.isValidation}
            pageError={state.error.field === "page"}
            onRetry={onRetry}
            onReset={onReset}
            onFirstPage={() => onPageChange(1)}
          />
        )}

        {state.status === "success" && state.data.total === 0 && (
          <div className="rounded-panel border bg-card px-6 py-10 text-center shadow-panel">
            <SearchX aria-hidden="true" className="mx-auto size-8 text-muted-foreground" />
            <p className="mt-3 font-semibold">No homes match these filters.</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Try a wider price range, fewer bedrooms or another city.
            </p>
            <Button type="button" variant="secondary" className="mt-4 h-9" onClick={onReset}>
              Reset Filters
            </Button>
          </div>
        )}

        {state.status === "success" && state.data.total > 0 && (
          <>
            <ul className="grid gap-3.5 sm:grid-cols-2" aria-label="Listings">
              {state.data.items.map((listing, index) => (
                <li key={`${listing.source}:${listing.id}`} className="flex min-w-0">
                  <PropertyCard listing={listing} index={index} today={today} nearLabel={nearLabel} />
                </li>
              ))}
            </ul>
            <Pagination
              page={state.data.page}
              totalPages={state.data.totalPages}
              onPageChange={onPageChange}
            />
          </>
        )}
      </div>

      <p className="mt-6 text-xs text-muted-foreground">
        Relevance blends how close the price is to your target budget (going over costs more than
        going under), how near the home is to your location, and how recently it was listed. Each
        card&apos;s info button shows the weights in use. Homes listed by several feeds are shown
        once. Illustrations are decorative.
      </p>
    </section>
  );
}

interface ErrorStateProps {
  message: string;
  validation: boolean;
  pageError: boolean;
  onRetry: () => void;
  onReset: () => void;
  onFirstPage: () => void;
}

function ErrorState({ message, validation, pageError, onRetry, onReset, onFirstPage }: ErrorStateProps) {
  if (validation) {
    return (
      <Alert variant="destructive" className="rounded-panel bg-card">
        <CircleAlert aria-hidden="true" />
        <AlertTitle>This search can&apos;t run</AlertTitle>
        <AlertDescription>
          <p>{message}</p>
          <div className="mt-3">
            {pageError ? (
              <Button type="button" variant="secondary" className="h-9" onClick={onFirstPage}>
                Go to first page
              </Button>
            ) : (
              <Button type="button" variant="secondary" className="h-9" onClick={onReset}>
                Reset Filters
              </Button>
            )}
          </div>
        </AlertDescription>
      </Alert>
    );
  }
  return (
    <Alert variant="destructive" className="rounded-panel bg-card">
      <CircleAlert aria-hidden="true" />
      <AlertTitle>We couldn&apos;t load listings</AlertTitle>
      <AlertDescription>
        <p>The search service isn&apos;t responding right now. Please try again in a moment.</p>
        <div className="mt-3">
          <Button type="button" className="h-9" onClick={onRetry}>
            Try again
          </Button>
        </div>
      </AlertDescription>
    </Alert>
  );
}
