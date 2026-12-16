import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { makeListing, makePage } from "@/test/fixtures";
import { navigation } from "@/test/navigation";

import { Pagination } from "./Pagination";
import { SearchExperience } from "./SearchExperience";

vi.mock("next/navigation", async () => (await import("@/test/navigation")).navigationMock);

beforeEach(() => {
  navigation.search = "";
  navigation.push.mockReset();
});

describe("Pagination", () => {
  const nav = () => screen.getByRole("navigation", { name: "Pagination" });

  it("disables Previous on the first page", () => {
    render(<Pagination page={1} totalPages={3} onPageChange={vi.fn()} />);
    expect(nav()).toHaveTextContent("Page 1 of 3");
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Next" })).toBeEnabled();
  });

  it("disables Next on the last page", () => {
    render(<Pagination page={3} totalPages={3} onPageChange={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Previous" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("disables both on a single page", () => {
    render(<Pagination page={1} totalPages={1} onPageChange={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Previous" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("is hidden when there are no results", () => {
    render(<Pagination page={1} totalPages={0} onPageChange={vi.fn()} />);
    expect(screen.queryByRole("navigation")).not.toBeInTheDocument();
  });

  it("moves one page at a time", async () => {
    const user = userEvent.setup();
    const onPageChange = vi.fn();
    render(<Pagination page={2} totalPages={3} onPageChange={onPageChange} />);
    await user.click(screen.getByRole("button", { name: "Next" }));
    await user.click(screen.getByRole("button", { name: "Previous" }));
    expect(onPageChange.mock.calls).toEqual([[3], [1]]);
  });
});

describe("Pagination in the search page", () => {
  it("pushes the page to the URL, keeping filters and sort, and focuses the results heading", async () => {
    const user = userEvent.setup();
    navigation.search = "city=Vienna&sort=newest";
    const listings = vi
      .fn()
      .mockResolvedValue(makePage([makeListing()], { total: 8, totalPages: 2 }));
    render(
      <SearchExperience
        listingsFetcher={listings}
        citiesFetcher={() => Promise.resolve({ items: ["Vienna"] })}
      />,
    );
    await user.click(await screen.findByRole("button", { name: "Next" }));
    expect(navigation.push).toHaveBeenCalledWith("?city=Vienna&sort=newest&page=2", { scroll: false });
    expect(screen.getByRole("heading", { level: 2, name: "8 listings" })).toHaveFocus();
  });

  it("goes back to page 1 when the sort changes", async () => {
    const user = userEvent.setup();
    navigation.search = "city=Vienna&page=2";
    const listings = vi
      .fn()
      .mockResolvedValue(makePage([makeListing()], { page: 2, total: 8, totalPages: 2 }));
    render(
      <SearchExperience
        listingsFetcher={listings}
        citiesFetcher={() => Promise.resolve({ items: ["Vienna"] })}
      />,
    );
    await screen.findByText("Page 2 of 2");
    await user.click(screen.getByLabelText("Sort by"));
    await user.click(await screen.findByRole("option", { name: "Price: high to low" }));
    expect(navigation.push).toHaveBeenCalledWith("?city=Vienna&sort=price_desc", { scroll: false });
  });

  it("requests the page from the URL", async () => {
    navigation.search = "page=2";
    const listings = vi.fn().mockResolvedValue(makePage([makeListing()], { page: 2, total: 8, totalPages: 2 }));
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={() => Promise.resolve({ items: [] })} />);
    await screen.findByText("Page 2 of 2");
    expect(listings.mock.calls[0][0]).toBe("/api/listings?page=2&pageSize=6");
  });
});
