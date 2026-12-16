import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ApiRequestError } from "./api";
import type { AppliedSearch, ListingsPage } from "./search/types";
import { useListings } from "./use-listings";

const A: AppliedSearch = { filters: { city: "Vienna" }, sort: "relevance", page: 1 };
const B: AppliedSearch = { filters: { city: "Reston" }, sort: "relevance", page: 1 };

const pageFor = (city: string): ListingsPage => ({
  items: [],
  page: 1,
  pageSize: 6,
  total: city.length,
  totalPages: 1,
  sort: "relevance",
});

/** A fetcher whose responses the test resolves by hand, in any order. */
function controllable() {
  const pending = new Map<string, { resolve: (p: ListingsPage) => void; signal?: AbortSignal }>();
  const fetcher = vi.fn(
    (url: string, signal?: AbortSignal) =>
      new Promise<ListingsPage>((resolve) => pending.set(url, { resolve, signal })),
  );
  const resolve = (fragment: string, city: string) => {
    const [url, entry] = [...pending].find(([u]) => u.includes(fragment))!;
    pending.delete(url);
    entry.resolve(pageFor(city));
    return entry.signal;
  };
  return { fetcher, resolve };
}

describe("useListings", () => {
  it("starts loading, then shows the result", async () => {
    const c = controllable();
    const { result } = renderHook(() => useListings(A, c.fetcher));
    expect(result.current.status).toBe("loading");
    await act(async () => c.resolve("Vienna", "Vienna"));
    expect(result.current.status).toBe("success");
    expect(result.current.data?.total).toBe(6);
  });

  it("never lets a superseded request resolve into state", async () => {
    const c = controllable();
    const { result, rerender } = renderHook(({ search }) => useListings(search, c.fetcher), {
      initialProps: { search: A },
    });
    rerender({ search: B });
    expect(result.current.status).toBe("loading");

    // A finishes after B was requested: it was aborted and must be ignored.
    const signalA = await act(async () => c.resolve("Vienna", "Vienna"));
    expect(signalA?.aborted).toBe(true);
    expect(result.current.status).toBe("loading");

    await act(async () => c.resolve("Reston", "Reston"));
    expect(result.current.status).toBe("success");
    expect(result.current.data?.total).toBe("Reston".length);
  });

  it("does not refetch when the same search is rendered again", () => {
    const c = controllable();
    const { rerender } = renderHook(({ search }) => useListings(search, c.fetcher), {
      initialProps: { search: A },
    });
    rerender({ search: { ...A, filters: { ...A.filters } } });
    expect(c.fetcher).toHaveBeenCalledTimes(1);
  });

  it("reports errors and retries the same search", async () => {
    const fetcher = vi
      .fn()
      .mockRejectedValueOnce(new ApiRequestError(502, "upstream_error", "unavailable"))
      .mockResolvedValueOnce(pageFor("Vienna"));
    const { result } = renderHook(() => useListings(A, fetcher));
    await waitFor(() => expect(result.current.status).toBe("error"));
    expect(result.current.error?.status).toBe(502);

    act(() => result.current.retry());
    expect(result.current.status).toBe("loading");
    await waitFor(() => expect(result.current.status).toBe("success"));
    expect(fetcher).toHaveBeenCalledTimes(2);
    expect(fetcher.mock.calls[0][0]).toBe(fetcher.mock.calls[1][0]);
  });
});
