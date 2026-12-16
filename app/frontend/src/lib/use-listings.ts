"use client";

import { useCallback, useEffect, useState } from "react";

import { type ApiRequestError, fetchListings, listingsUrl, toApiError } from "./api";
import type { AppliedSearch, ListingsPage } from "./search/types";

export type ListingsState =
  | { status: "loading"; data?: undefined; error?: undefined }
  | { status: "success"; data: ListingsPage; error?: undefined }
  | { status: "error"; data?: undefined; error: ApiRequestError };

interface Settled {
  url: string;
  attempt: number;
  data?: ListingsPage;
  error?: ApiRequestError;
}

/**
 * Fetches the results for the applied search (design D-5). A newer search aborts the older
 * request, and a result only counts when it belongs to the current search and attempt, so
 * stale responses never replace newer ones. "loading" is derived, not stored.
 */
export function useListings(
  search: AppliedSearch,
  fetcher: typeof fetchListings = fetchListings,
): ListingsState & { retry: () => void } {
  const url = listingsUrl(search);
  const [attempt, setAttempt] = useState(0);
  const [settled, setSettled] = useState<Settled | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetcher(url, controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setSettled({ url, attempt, data });
      },
      (error: unknown) => {
        if (!controller.signal.aborted) setSettled({ url, attempt, error: toApiError(error) });
      },
    );
    return () => controller.abort();
  }, [url, attempt, fetcher]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);

  const current = settled !== null && settled.url === url && settled.attempt === attempt;
  if (!current) return { status: "loading", retry };
  if (settled.error) return { status: "error", error: settled.error, retry };
  return { status: "success", data: settled.data!, retry };
}
