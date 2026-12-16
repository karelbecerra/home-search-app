import { vi } from "vitest";

/**
 * A stand-in for next/navigation. Tests set `navigation.search` to the current query string
 * and read `navigation.push` calls. Use with:
 *   vi.mock("next/navigation", () => navigationMock);
 */
export const navigation = {
  search: "",
  push: vi.fn(),
};

export const navigationMock = {
  useRouter: () => ({ push: navigation.push, replace: vi.fn(), back: vi.fn(), prefetch: vi.fn() }),
  useSearchParams: () => new URLSearchParams(navigation.search),
};
