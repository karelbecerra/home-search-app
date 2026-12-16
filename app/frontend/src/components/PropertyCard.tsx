import { Badge } from "@/components/ui/badge";
import { formatDate, formatFacts, formatListed, formatPrice } from "@/lib/search/format";
import type { Listing } from "@/lib/search/types";

import { PropertyIllustration } from "./PropertyIllustration";
import { ScoreHint } from "./ScoreHint";

const STATUS_LABEL: Record<Listing["status"], string> = {
  active: "Active",
  pending: "Pending",
  sold: "Sold",
};

interface PropertyCardProps {
  listing: Listing;
  index: number;
  today?: Date;
  /** How the applied location is named in the score hint (see `locationLabel`). */
  nearLabel?: string;
}

export function PropertyCard({ listing, index, today, nearLabel }: PropertyCardProps) {
  const titleId = `listing-${listing.source}-${listing.id}`;
  return (
    <article
      aria-labelledby={titleId}
      className="flex w-full min-w-0 flex-col overflow-hidden rounded-panel border bg-card shadow-panel"
    >
      <div className="relative h-28 bg-illustration">
        <PropertyIllustration index={index} />
        <Badge
          variant="outline"
          className="absolute top-2.5 left-2.5 border-transparent bg-card font-bold"
        >
          {STATUS_LABEL[listing.status]}
        </Badge>
      </div>
      <div className="flex flex-1 flex-col p-4">
        <p className="text-2xl font-bold tracking-[-1px]">{formatPrice(listing.price)}</p>
        <h3 id={titleId} className="mt-0.5 font-bold">
          {listing.address}, {listing.city}
        </h3>
        <p className="mt-1 text-[13px] text-muted-foreground">
          {formatFacts(listing.bedrooms, listing.bathrooms, listing.sqft)}
        </p>
        <p className="mt-2 text-[13px]">{listing.description}</p>
        <div className="mt-auto">
          <ScoreHint
            score={listing.score}
            budgetFit={listing.budgetFit}
            budgetDelta={listing.budgetDelta}
            recency={listing.recency}
            distanceMiles={listing.distanceMiles}
            nearLabel={nearLabel}
          />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs text-muted-foreground">
            <time dateTime={listing.listedDate} title={formatDate(listing.listedDate)}>
              {formatListed(listing.listedDate, today)}
            </time>
            {listing.alsoListedOn.length > 0 && (
              <span>Also listed on {listing.alsoListedOn.join(", ")}</span>
            )}
          </div>
        </div>
      </div>
    </article>
  );
}
