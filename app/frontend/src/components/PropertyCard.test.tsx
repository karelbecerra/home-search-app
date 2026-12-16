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

  it("explains recency-only ranking without a target budget", () => {
    renderHint(null);
    expect(screen.getByText(/Based on recency only \(42%\)/)).toHaveTextContent(
      "Add a target budget to rank by price fit.",
    );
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

  it("says when no filters are applied", () => {
    render(<AppliedFiltersSummary filters={{}} />);
    expect(screen.getByText("No filters applied: showing all listings.")).toBeInTheDocument();
  });
});
