import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { TooltipProvider } from "@/components/ui/tooltip";
import { ApiRequestError } from "@/lib/api";
import type { AppliedSearch } from "@/lib/search/types";
import type { ListingsState } from "@/lib/use-listings";
import { makeListing, makePage } from "@/test/fixtures";

import { ResultsView } from "./ResultsView";

const applied: AppliedSearch = { filters: { city: "Vienna" }, sort: "relevance", page: 1 };

function setup(state: ListingsState) {
  const handlers = {
    onSortChange: vi.fn(),
    onPageChange: vi.fn(),
    onRetry: vi.fn(),
    onReset: vi.fn(),
  };
  render(
    <TooltipProvider>
      <ResultsView state={state} applied={applied} {...handlers} />
    </TooltipProvider>,
  );
  return handlers;
}

const results = () => screen.getByRole("region", { name: /./ });

describe("ResultsView", () => {
  it("shows skeleton cards and marks the region busy while loading", () => {
    setup({ status: "loading" });
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Searching…");
    expect(screen.getAllByTestId("card-skeleton")).toHaveLength(6);
    expect(screen.getByRole("status")).toHaveTextContent("Loading listings…");
    expect(document.querySelector('[aria-busy="true"]')).not.toBeNull();
    expect(screen.queryByRole("navigation", { name: "Pagination" })).not.toBeInTheDocument();
  });

  it("shows the count in a polite live region", () => {
    setup({ status: "success", data: makePage([makeListing(), makeListing({ id: "T2" })]) });
    const heading = screen.getByRole("heading", { level: 2, name: "2 listings" });
    expect(heading).toHaveAttribute("aria-live", "polite");
    expect(document.querySelector('[aria-busy="true"]')).toBeNull();
  });

  it("renders one card per listing, keyed by source and id", () => {
    setup({
      status: "success",
      data: makePage([makeListing({ id: "T1" }), makeListing({ source: "MLS_U", id: "T1" })]),
    });
    expect(within(results()).getAllByRole("article")).toHaveLength(2);
  });

  it("offers Reset and hides pagination when nothing matches", async () => {
    const user = userEvent.setup();
    const { onReset } = setup({ status: "success", data: makePage([]) });
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("No matching listings");
    expect(screen.getByText("No homes match these filters.")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Pagination" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Reset Filters" }));
    expect(onReset).toHaveBeenCalledOnce();
  });

  it("offers Try again when the service fails", async () => {
    const user = userEvent.setup();
    const { onRetry } = setup({
      status: "error",
      error: new ApiRequestError(502, "upstream_error", "Search is unavailable."),
    });
    expect(screen.getByText("We couldn't load listings")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Results unavailable");
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("shows the server's message for a rejected search", async () => {
    const user = userEvent.setup();
    const { onReset, onRetry } = setup({
      status: "error",
      error: new ApiRequestError(400, "unknown_city", "Unknown city 'Atlantis'.", "city"),
    });
    expect(screen.getByText("Unknown city 'Atlantis'.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Try again" })).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Reset Filters" }));
    expect(onReset).toHaveBeenCalledOnce();
    expect(onRetry).not.toHaveBeenCalled();
  });

  it("offers the first page when the page is out of range", async () => {
    const user = userEvent.setup();
    const { onPageChange } = setup({
      status: "error",
      error: new ApiRequestError(400, "page_out_of_range", "Page 9 is past the last page (2).", "page"),
    });
    await user.click(screen.getByRole("button", { name: "Go to first page" }));
    expect(onPageChange).toHaveBeenCalledWith(1);
  });

  it("changes the sort from the four options", async () => {
    const user = userEvent.setup();
    const { onSortChange } = setup({ status: "success", data: makePage([makeListing()]) });
    await user.click(screen.getByLabelText("Sort by"));
    const options = await screen.findAllByRole("option");
    expect(options.map((o) => o.textContent)).toEqual([
      "Relevance",
      "Price: low to high",
      "Price: high to low",
      "Newest",
    ]);
    await user.click(screen.getByRole("option", { name: "Newest" }));
    expect(onSortChange).toHaveBeenCalledWith("newest");
  });

  it("summarises the applied filters", () => {
    setup({ status: "success", data: makePage([makeListing()]) });
    expect(screen.getByText("Vienna")).toBeInTheDocument();
  });
});
