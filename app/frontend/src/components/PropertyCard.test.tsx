import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TooltipProvider } from "@/components/ui/tooltip";
import type { Listing } from "@/lib/search/types";
import { makeListing } from "@/test/fixtures";

import { AppliedFiltersSummary } from "./AppliedFiltersSummary";
import { PropertyCard } from "./PropertyCard";
import { ScoreHint } from "./ScoreHint";

const today = new Date(2026, 11, 16);

function renderCard(listing: Listing) {
  render(
    <TooltipProvider>
      <PropertyCard listing={listing} index={0} today={today} />
    </TooltipProvider>,
  );
}

describe("PropertyCard", () => {
  it("shows the address, price, facts, status, score and listing age", () => {
    renderCard(makeListing({ price: 525000, bathrooms: 2.5, listedDate: "2026-12-10" }));
    const card = screen.getByRole("article", { name: "1 Test Lane, Testville" });
    expect(card).toHaveTextContent("$525,000");
    expect(card).toHaveTextContent("3 beds · 2.5 baths · 1,400 sqft");
    expect(card).toHaveTextContent("Active");
    expect(card).toHaveTextContent("Relevance 88.5");
    const time = screen.getByText("Listed 6 days ago");
    expect(time.tagName).toBe("TIME");
    expect(time).toHaveAttribute("datetime", "2026-12-10");
  });

  it("passes the score parts and the location name to the hint", () => {
    render(
      <TooltipProvider>
        <PropertyCard
          listing={makeListing({ budgetFit: 0.6, budgetDelta: 0.12, distanceMiles: 2.4, recency: 0.5 })}
          index={0}
          today={today}
          nearLabel="Vienna"
        />
      </TooltipProvider>,
    );
    expect(
      screen.getByText("Budget fit 60% (12% over target) · 2.4 mi from Vienna · recency 50%"),
    ).toBeInTheDocument();
  });

  it("names the other feeds a merged home appears on", () => {
    renderCard(makeListing({ alsoListedOn: ["MLS_B"] }));
    expect(screen.getByText("Also listed on MLS_B")).toBeInTheDocument();
  });

  it("omits the hint for a single-feed home", () => {
    renderCard(makeListing());
    expect(screen.queryByText(/Also listed on/)).not.toBeInTheDocument();
  });

  it("keeps the illustration out of the accessibility tree", () => {
    renderCard(makeListing());
    expect(document.querySelector("svg[aria-hidden='true']")).not.toBeNull();
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });
});

describe("ScoreHint", () => {
  const renderHint = (budgetFit: number | null) =>
    render(
      <TooltipProvider>
        <ScoreHint score={74} budgetFit={budgetFit} recency={0.42} />
      </TooltipProvider>,
    );

  it("breaks the score into budget fit and recency with a target budget", () => {
    renderHint(0.9);
    expect(screen.getByText("Relevance 74")).toBeInTheDocument();
    expect(screen.getByText("Budget fit 90% · recency 42%")).toBeInTheDocument();
  });

  it("explains recency-only ranking without a target budget or location", () => {
    renderHint(null);
    expect(screen.getByText(/Based on recency only \(42%\)/)).toHaveTextContent(
      "Add a target budget or a location to rank by price fit or distance.",
    );
  });

  const renderFull = (props: Partial<Parameters<typeof ScoreHint>[0]>) =>
    render(
      <TooltipProvider>
        <ScoreHint score={69} budgetFit={null} recency={0.093} {...props} />
      </TooltipProvider>,
    );

  it("shows budget fit with its direction under the target", () => {
    renderFull({ budgetFit: 0.94, budgetDelta: -0.05 });
    expect(screen.getByText("Relevance 69")).toBeInTheDocument();
    expect(screen.getByText("Budget fit 94% (5% under target) · recency 9%")).toBeInTheDocument();
  });

  it("shows budget fit with its direction over the target", () => {
    renderFull({ budgetFit: 0.6, budgetDelta: 0.12 });
    expect(screen.getByText(/12% over target/)).toBeInTheDocument();
  });

  it("shows the distance from the applied location", () => {
    renderFull({ distanceMiles: 2.4, nearLabel: "Vienna" });
    expect(screen.getByText("2.4 mi from Vienna · recency 9%")).toBeInTheDocument();
  });

  it("combines budget fit, distance and recency", () => {
    renderFull({ budgetFit: 0.877, budgetDelta: -0.1, distanceMiles: 0.8, nearLabel: "22180" });
    expect(
      screen.getByText("Budget fit 88% (10% under target) · 0.8 mi from 22180 · recency 9%"),
    ).toBeInTheDocument();
  });

  it("has a labelled button that explains the formula", () => {
    renderHint(0.5);
    expect(screen.getByRole("button", { name: "How relevance is calculated" })).toBeInTheDocument();
  });
});

describe("AppliedFiltersSummary", () => {
  it("lists each applied filter", () => {
    render(
      <AppliedFiltersSummary
        filters={{ city: "Vienna", minPrice: 300000, maxPrice: 500000, minBedrooms: 3, keyword: "metro", targetBudget: 450000 }}
      />,
    );
    for (const text of ["Vienna", "$300,000 – $500,000", "3+ beds", "“metro”", "Budget $450,000"]) {
      expect(screen.getByText(text)).toBeInTheDocument();
    }
  });

  it("names the location by its label", () => {
    const { rerender } = render(<AppliedFiltersSummary filters={{ near: "vienna" }} nearLabel="Vienna" />);
    expect(screen.getByText("Near Vienna")).toBeInTheDocument();
    rerender(<AppliedFiltersSummary filters={{ near: "22180" }} />);
    expect(screen.getByText("Near 22180")).toBeInTheDocument();
  });

  it("says when no filters are applied", () => {
    render(<AppliedFiltersSummary filters={{}} />);
    expect(screen.getByText("No filters applied: showing all listings.")).toBeInTheDocument();
  });
});
