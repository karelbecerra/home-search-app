import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiRequestError, fetchCities, fetchListings, listingsUrl } from "./api";

function mockFetch(impl: (url: string) => Promise<Response> | Response) {
  const spy = vi.fn(async (input: RequestInfo | URL) => impl(String(input)));
  vi.stubGlobal("fetch", spy);
  return spy;
}

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

afterEach(() => vi.unstubAllGlobals());

describe("listingsUrl", () => {
  it("targets the same-origin proxy with a fixed page size", () => {
    expect(listingsUrl({ filters: { city: "Vienna" }, sort: "newest", page: 2 })).toBe(
      "/api/listings?city=Vienna&sort=newest&page=2&pageSize=6",
    );
    expect(listingsUrl({ filters: {}, sort: "relevance", page: 1 })).toBe(
      "/api/listings?pageSize=6&page=1",
    );
  });
});

describe("fetchListings / fetchCities", () => {
  it("returns the parsed body on success, calling only /api", async () => {
    const page = { items: [], page: 1, pageSize: 6, total: 0, totalPages: 0, sort: "relevance" };
    const spy = mockFetch(() => json(200, page));
    await expect(fetchListings("/api/listings?page=1")).resolves.toEqual(page);
    expect(spy).toHaveBeenCalledWith("/api/listings?page=1", expect.objectContaining({ cache: "no-store" }));
  });

  it("raises the API error envelope with its field", async () => {
    mockFetch(() =>
      json(400, { error: { code: "unknown_city", message: "Unknown city 'Atlantis'.", field: "city", details: [] } }),
    );
    const error = await fetchListings("/api/listings").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiRequestError);
    expect(error).toMatchObject({ status: 400, code: "unknown_city", field: "city", isValidation: true });
  });

  it("raises a 502 from the proxy as a non-validation error", async () => {
    mockFetch(() => json(502, { error: { code: "upstream_error", message: "unavailable", field: null, details: [] } }));
    const error = (await fetchListings("/api/listings").catch((e: unknown) => e)) as ApiRequestError;
    expect(error.status).toBe(502);
    expect(error.isValidation).toBe(false);
  });

  it("turns a network failure into a generic error", async () => {
    mockFetch(() => {
      throw new TypeError("Failed to fetch");
    });
    const error = (await fetchCities().catch((e: unknown) => e)) as ApiRequestError;
    expect(error).toMatchObject({ status: 0, code: "network_error" });
    expect(error.message).not.toContain("Failed to fetch");
  });

  it("turns a non-JSON error page into a generic error", async () => {
    mockFetch(() => new Response("<html>Bad gateway</html>", { status: 502 }));
    const error = (await fetchListings("/api/listings").catch((e: unknown) => e)) as ApiRequestError;
    expect(error).toMatchObject({ status: 502, code: "unexpected_response" });
  });

  it("lets an abort propagate as an AbortError", async () => {
    mockFetch(() => {
      throw new DOMException("aborted", "AbortError");
    });
    await expect(fetchListings("/api/listings")).rejects.toMatchObject({ name: "AbortError" });
  });
});
