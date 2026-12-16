import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiRequestError } from "@/lib/api";
import { makeListing, makePage } from "@/test/fixtures";
import { navigation } from "@/test/navigation";

import { FilterPanel } from "./FilterPanel";
import { SearchExperience } from "./SearchExperience";

vi.mock("next/navigation", async () => (await import("@/test/navigation")).navigationMock);

const cities = () => Promise.resolve({ items: ["Reston", "Vienna"] });

beforeEach(() => {
  navigation.search = "";
  navigation.push.mockReset();
});

describe("FilterPanel", () => {
  it("shows a message for an inverted price range and does not search", async () => {
    const user = userEvent.setup();
    const onApply = vi.fn();
    render(<FilterPanel applied={{}} cities={[]} onApply={onApply} onReset={vi.fn()} />);

    await user.type(screen.getByLabelText("Min price"), "600000");
    await user.type(screen.getByLabelText("Max price"), "400000");
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    const min = screen.getByLabelText("Min price");
    expect(min).toHaveAttribute("aria-invalid", "true");
    expect(min).toHaveAccessibleDescription("Minimum price must not exceed the maximum price.");
    expect(min).toHaveFocus();
    expect(onApply).not.toHaveBeenCalled();
  });

  it("rejects non-numeric values on the field that has them", async () => {
    const user = userEvent.setup();
    const onApply = vi.fn();
    render(<FilterPanel applied={{}} cities={[]} onApply={onApply} onReset={vi.fn()} />);

    await user.type(screen.getByLabelText("Min bedrooms"), "-2");
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    expect(screen.getByLabelText("Min bedrooms")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByLabelText("Min price")).not.toHaveAttribute("aria-invalid");
    expect(onApply).not.toHaveBeenCalled();
  });

  it("starts from the applied filters", () => {
    render(
      <FilterPanel
        applied={{ city: "Vienna", minPrice: 100000, keyword: "metro" }}
        cities={["Vienna"]}
        onApply={vi.fn()}
        onReset={vi.fn()}
      />,
    );
    expect(screen.getByLabelText("City")).toHaveTextContent("Vienna");
    expect(screen.getByLabelText("Min price")).toHaveValue("100000");
    expect(screen.getByLabelText("Description keyword")).toHaveValue("metro");
  });

  it("shows an API error on the field it names", () => {
    render(
      <FilterPanel
        applied={{ city: "Atlantis" }}
        cities={["Vienna"]}
        serverErrors={{ city: "Unknown city 'Atlantis'." }}
        onApply={vi.fn()}
        onReset={vi.fn()}
      />,
    );
    const city = screen.getByLabelText("City");
    expect(city).toHaveAttribute("aria-invalid", "true");
    expect(city).toHaveAccessibleDescription("Unknown city 'Atlantis'.");
    // The unknown city from the URL stays visible so the user sees what was searched.
    expect(city).toHaveTextContent("Atlantis");
  });

  it("notes when the city list could not be loaded", () => {
    render(<FilterPanel applied={{}} cities={[]} citiesFailed onApply={vi.fn()} onReset={vi.fn()} />);
    expect(screen.getByText(/Couldn't load the city list/)).toBeInTheDocument();
  });
});

describe("FilterPanel in the search page", () => {
  it("applies valid filters by pushing the URL with page 1, keeping the sort", async () => {
    const user = userEvent.setup();
    navigation.search = "sort=price_asc&page=3";
    const listings = vi.fn().mockResolvedValue(makePage([makeListing()]));
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={cities} />);

    await user.type(screen.getByLabelText("Min bedrooms"), "3");
    await user.type(screen.getByLabelText("Description keyword"), "metro");
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    expect(navigation.push).toHaveBeenCalledWith("?minBedrooms=3&keyword=metro&sort=price_asc", {
      scroll: false,
    });
    expect(screen.getByRole("heading", { level: 2, name: /listing/ })).toHaveFocus();
  });

  it("chooses a city from the list", async () => {
    const user = userEvent.setup();
    const listings = vi.fn().mockResolvedValue(makePage([makeListing()]));
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={cities} />);

    await user.click(screen.getByLabelText("City"));
    await user.click(await screen.findByRole("option", { name: "Vienna" }));
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    expect(navigation.push).toHaveBeenCalledWith("?city=Vienna", { scroll: false });
  });

  it("does not search when client validation fails", async () => {
    const user = userEvent.setup();
    const listings = vi.fn().mockResolvedValue(makePage([makeListing()]));
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={cities} />);
    await screen.findByText("1 listing");

    await user.type(screen.getByLabelText("Min price"), "6");
    await user.type(screen.getByLabelText("Max price"), "4");
    await user.click(screen.getByRole("button", { name: "Apply Filters" }));

    expect(navigation.push).not.toHaveBeenCalled();
    expect(listings).toHaveBeenCalledTimes(1);
  });

  it("Reset clears the inputs and the URL", async () => {
    const user = userEvent.setup();
    navigation.search = "city=Vienna&minPrice=100000&sort=newest";
    const listings = vi.fn().mockResolvedValue(makePage([makeListing()]));
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={cities} />);
    expect(screen.getByLabelText("Min price")).toHaveValue("100000");

    await user.type(screen.getByLabelText("Description keyword"), "garden");
    await user.click(screen.getByRole("button", { name: "Reset Filters" }));

    expect(navigation.push).toHaveBeenCalledWith("?", { scroll: false });
    expect(screen.getByLabelText("Min price")).toHaveValue("");
    expect(screen.getByLabelText("Description keyword")).toHaveValue("");
    expect(screen.getByLabelText("City")).toHaveTextContent("All cities");
  });

  it("shows an API validation error on the right field", async () => {
    navigation.search = "minPrice=6&maxPrice=4";
    const error = new ApiRequestError(
      400,
      "invalid_price_range",
      "minPrice must not be greater than maxPrice.",
      "minPrice",
    );
    const listings = vi.fn().mockRejectedValue(error);
    render(<SearchExperience listingsFetcher={listings} citiesFetcher={cities} />);

    await waitFor(() =>
      expect(screen.getByLabelText("Min price")).toHaveAttribute("aria-invalid", "true"),
    );
    expect(screen.getByLabelText("Min price")).toHaveAccessibleDescription(
      "minPrice must not be greater than maxPrice.",
    );
    expect(screen.getByLabelText("Max price")).not.toHaveAttribute("aria-invalid");
  });
});
