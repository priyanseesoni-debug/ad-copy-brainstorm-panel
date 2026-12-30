import { useCallback, useEffect, useState } from "react";
import { fetchBriefs } from "../services/api";
import type { BriefSummary } from "../types";

export function useBriefs() {
  const [briefs, setBriefs] = useState<BriefSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchBriefs();
      setBriefs(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load campaign briefs.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { briefs, loading, error, refresh };
}
