"use client";

import { useEffect, useState } from "react";

import { fetchCities } from "./api";

/** City options for the filter. On failure the select still offers "All cities". */
export function useCities(fetcher: typeof fetchCities = fetchCities): {
  cities: string[];
  failed: boolean;
} {
  const [state, setState] = useState<{ cities: string[]; failed: boolean }>({
    cities: [],
    failed: false,
  });

  useEffect(() => {
    const controller = new AbortController();
    fetcher(controller.signal).then(
      (body) => {
        if (!controller.signal.aborted) setState({ cities: body.items, failed: false });
      },
      () => {
        if (!controller.signal.aborted) setState({ cities: [], failed: true });
      },
    );
    return () => controller.abort();
  }, [fetcher]);

  return state;
}
