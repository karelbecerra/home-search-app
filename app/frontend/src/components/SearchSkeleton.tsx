import { Skeleton } from "@/components/ui/skeleton";

/** Placeholder cards shaped like PropertyCard. Decorative; the caller announces loading. */
export function CardSkeletons({ count = 6 }: { count?: number }) {
  return (
    <div aria-hidden="true" className="grid gap-3.5 sm:grid-cols-2">
      {Array.from({ length: count }, (_, i) => (
        <div
          key={i}
          data-testid="card-skeleton"
          className="overflow-hidden rounded-panel border bg-card shadow-panel"
        >
          <Skeleton className="h-28 rounded-none bg-illustration" />
          <div className="space-y-2.5 p-4">
            <Skeleton className="h-7 w-32" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-3 w-1/2" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-12 w-full" />
          </div>
        </div>
      ))}
    </div>
  );
}

/** Suspense fallback for the whole search area while the client boundary loads. */
export function SearchSkeleton() {
  return (
    <div className="mt-6 grid gap-[22px] lg:grid-cols-[300px_minmax(0,1fr)] lg:items-start">
      <div aria-hidden="true" className="rounded-panel border bg-card p-5 shadow-panel">
        <Skeleton className="h-4 w-24" />
        <Skeleton className="mt-2 h-6 w-20" />
        <div className="mt-4 space-y-3">
          {Array.from({ length: 5 }, (_, i) => (
            <Skeleton key={i} className="h-10 w-full" />
          ))}
        </div>
      </div>
      <div aria-busy="true">
        <p className="sr-only">Loading search…</p>
        <Skeleton className="mb-4 h-10 w-48" />
        <CardSkeletons />
      </div>
    </div>
  );
}
