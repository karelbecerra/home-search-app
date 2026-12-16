// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { type FetchImpl, type Logger, forward } from "./backend";

const KEY = "frontend-test-key-" + "k".repeat(32);
const ENV = { BACKEND_API_URL: "http://127.0.0.1:8000", BACKEND_API_KEY: KEY };

function request(query = ""): Request {
  return new Request(`http://localhost:3000/api/listings${query}`);
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function setup(respond: (url: URL, init: RequestInit) => Promise<Response> | Response) {
  const calls: { url: URL; init: RequestInit }[] = [];
  const fetchImpl: FetchImpl = vi.fn(async (url, init) => {
    calls.push({ url, init });
    return respond(url, init);
  });
  const logs: string[] = [];
  const logger: Logger = {
    error: (m) => logs.push(`error ${m}`),
    debug: (m) => logs.push(`debug ${m}`),
  };
  return { calls, fetchImpl, logs, logger };
}

const OK = { items: [], page: 1, pageSize: 6, total: 0, totalPages: 0, sort: "relevance" };

describe("forward", () => {
  it("passes a 200 through, with the key attached server-side and no-store", async () => {
    const t = setup(() => json(200, OK));
    const res = await forward("listings", request("?city=Vienna"), ENV, t.fetchImpl, t.logger);

    expect(res.status).toBe(200);
    expect(await res.json()).toEqual(OK);
    expect(res.headers.get("cache-control")).toBe("no-store");
    const headers = t.calls[0].init.headers as Record<string, string>;
    expect(headers["X-API-Key"]).toBe(KEY);
    expect(t.calls[0].init.redirect).toBe("error");
  });

  it("forwards only allowlisted parameters", async () => {
    const t = setup(() => json(200, OK));
    await forward(
      "listings",
      request("?city=Vienna&debug=true&minPrice=1&apiKey=x&sort=newest&page=2&pageSize=6"),
      ENV,
      t.fetchImpl,
      t.logger,
    );
    const sent = t.calls[0].url.searchParams;
    expect(Object.fromEntries(sent)).toEqual({
      city: "Vienna",
      minPrice: "1",
      sort: "newest",
      page: "2",
      pageSize: "6",
    });
    expect(t.logs).toContain("debug [proxy] dropped parameters: debug, apiKey");
  });

  it("forwards the location parameter", async () => {
    const t = setup(() => json(200, OK));
    await forward("listings", request("?near=22180&debug=1"), ENV, t.fetchImpl, t.logger);
    expect(Object.fromEntries(t.calls[0].url.searchParams)).toEqual({ near: "22180" });
  });

  it.each([
    ["http://127.0.0.1:8000", "http://127.0.0.1:8000/v1/listings?city=Vienna"],
    ["http://127.0.0.1:8000/", "http://127.0.0.1:8000/v1/listings?city=Vienna"],
    ["https://internal.example/svc/api", "https://internal.example/svc/api/v1/listings?city=Vienna"],
    ["https://internal.example/svc/api/", "https://internal.example/svc/api/v1/listings?city=Vienna"],
    ["https://internal.example/svc/?x=1#f", "https://internal.example/svc/v1/listings?city=Vienna"],
  ])("resolves the fixed path under the base URL %s", async (base, expected) => {
    const t = setup(() => json(200, OK));
    const env = { ...ENV, BACKEND_API_URL: base };
    await forward("listings", request("?city=Vienna"), env, t.fetchImpl, t.logger);
    expect(t.calls[0].url.toString()).toBe(expected);
  });

  it("keeps the fixed path when the request tries to steer it", async () => {
    const t = setup(() => json(200, OK));
    const env = { ...ENV, BACKEND_API_URL: "https://internal.example/svc" };
    await forward(
      "listings",
      new Request("http://localhost:3000/api/listings/../../admin?city=//evil.example/x"),
      env,
      t.fetchImpl,
      t.logger,
    );
    const sent = t.calls[0].url;
    expect(sent.origin + sent.pathname).toBe("https://internal.example/svc/v1/listings");
  });

  it("forwards nothing to the cities endpoint", async () => {
    const t = setup(() => json(200, { items: ["Vienna"] }));
    const res = await forward("cities", request("?city=Vienna"), ENV, t.fetchImpl, t.logger);
    expect(res.status).toBe(200);
    expect(t.calls[0].url.toString()).toBe("http://127.0.0.1:8000/v1/cities");
  });

  it.each([
    "?city=http://evil.example/x",
    "?path=/v1/admin&url=http://evil.example",
    "?city=../../admin",
    "?city=%2F%2Fevil.example%2F",
    "?keyword=@evil.example",
  ])("cannot redirect the path or host (%s)", async (query) => {
    const t = setup(() => json(200, OK));
    await forward("listings", request(query), ENV, t.fetchImpl, t.logger);
    const sent = t.calls[0].url;
    expect(sent.origin).toBe("http://127.0.0.1:8000");
    expect(sent.pathname).toBe("/v1/listings");
  });

  it.each([400, 422])("passes a %i error body through", async (status) => {
    const body = {
      error: { code: "invalid_price_range", message: "m", field: "minPrice", details: [] },
    };
    const t = setup(() => json(status, body));
    const res = await forward("listings", request(), ENV, t.fetchImpl, t.logger);
    expect(res.status).toBe(status);
    expect(await res.json()).toEqual(body);
    expect(res.headers.get("cache-control")).toBe("no-store");
  });

  it.each([401, 403, 404, 405, 500, 503])(
    "maps backend %i to a generic 502 upstream_error",
    async (status) => {
      const t = setup(() =>
        json(status, { error: { code: "unauthorized", message: "A valid API key is required." } }),
      );
      const res = await forward("listings", request(), ENV, t.fetchImpl, t.logger);
      expect(res.status).toBe(502);
      const text = await res.text();
      expect(JSON.parse(text).error.code).toBe("upstream_error");
      expect(text).not.toMatch(/key|unauthori[sz]ed|auth/i);
      expect(res.headers.get("cache-control")).toBe("no-store");
      expect(t.logs).toContain(`error [proxy] /v1/listings returned ${status}`);
    },
  );

  it("maps a network failure to 502", async () => {
    const t = setup(() => {
      throw new TypeError("fetch failed: connect ECONNREFUSED 127.0.0.1:8000");
    });
    const res = await forward("listings", request(), ENV, t.fetchImpl, t.logger);
    expect(res.status).toBe(502);
    expect(await res.text()).not.toContain("ECONNREFUSED");
  });

  it("maps a non-JSON success body to 502", async () => {
    const t = setup(() => new Response("<html>proxy page</html>", { status: 200 }));
    const res = await forward("listings", request(), ENV, t.fetchImpl, t.logger);
    expect(res.status).toBe(502);
  });

  it("maps a timeout to 504 upstream_timeout", async () => {
    const t = setup(
      (_url, init) =>
        new Promise<Response>((_resolve, reject) => {
          init.signal?.addEventListener("abort", () => reject(init.signal?.reason));
        }),
    );
    const res = await forward("listings", request(), ENV, t.fetchImpl, t.logger, 20);
    expect(res.status).toBe(504);
    expect((await res.json()).error.code).toBe("upstream_timeout");
    expect(t.logs).toContain("error [proxy] /v1/listings timed out after 20ms");
  });

  it.each([
    [{ BACKEND_API_URL: "http://127.0.0.1:8000" }, "BACKEND_API_KEY"],
    [{ BACKEND_API_KEY: KEY }, "BACKEND_API_URL"],
    [{}, "BACKEND_API_URL, BACKEND_API_KEY"],
  ])("returns 502 when settings are missing and names them in the log", async (env, names) => {
    const t = setup(() => json(200, OK));
    const res = await forward("listings", request(), env, t.fetchImpl, t.logger);
    expect(res.status).toBe(502);
    expect(t.fetchImpl).not.toHaveBeenCalled();
    expect(t.logs).toEqual([`error [proxy] missing server setting(s): ${names}`]);
  });

  it.each(["not a url", "ftp://127.0.0.1", "javascript:alert(1)"])(
    "returns 502 for an unusable BACKEND_API_URL (%s)",
    async (base) => {
      const t = setup(() => json(200, OK));
      const res = await forward(
        "listings",
        request(),
        { ...ENV, BACKEND_API_URL: base },
        t.fetchImpl,
        t.logger,
      );
      expect(res.status).toBe(502);
      expect(t.fetchImpl).not.toHaveBeenCalled();
    },
  );

  it("never logs the key or the backend URL", async () => {
    const scenarios: ((url: URL, init: RequestInit) => Response)[] = [
      () => json(401, {}),
      () => json(500, {}),
      () => {
        throw new TypeError("boom");
      },
    ];
    for (const respond of scenarios) {
      const t = setup(respond);
      await forward("listings", request("?x=1"), ENV, t.fetchImpl, t.logger);
      expect(t.logs.join("\n")).not.toContain(KEY);
      expect(t.logs.join("\n")).not.toContain(ENV.BACKEND_API_URL);
    }
  });
});
