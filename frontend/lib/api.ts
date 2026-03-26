import type { Signal, TrendingTopic, SourceStatus, TickerDetail, TickerSummary } from "@/types/signal";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function fetchJSON<T>(path: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${API_BASE}${path}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  }
  const res = await fetch(url.toString(), { next: { revalidate: 30 } });
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json();
}

export const api = {
  getSignals: (params?: { direction?: string; min_score?: string; limit?: string }) =>
    fetchJSON<Signal[]>("/api/v1/signals", params as Record<string, string>),

  getSignal: (id: string) => fetchJSON<Signal>(`/api/v1/signals/${id}`),

  getTickers: (search?: string) =>
    fetchJSON<TickerSummary[]>("/api/v1/tickers", search ? { search } : undefined),

  getTicker: (symbol: string) => fetchJSON<TickerDetail>(`/api/v1/tickers/${symbol}`),

  getTrending: (source?: string) =>
    fetchJSON<TrendingTopic[]>("/api/v1/trending", source ? { source } : undefined),

  getSourcesStatus: () => fetchJSON<SourceStatus[]>("/api/v1/sources/status"),

  triggerIngest: async (sourceName: string) => {
    const res = await fetch(`${API_BASE}/api/v1/sources/${sourceName}/trigger`, {
      method: "POST",
    });
    return res.json();
  },
};
