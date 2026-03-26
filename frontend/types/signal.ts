export interface TickerSummary {
  symbol: string;
  name: string;
  sector: string | null;
}

export interface Signal {
  id: string;
  ticker: TickerSummary;
  direction: "BUY" | "SELL" | "WATCH" | "EXPIRED";
  signal_score: number;
  mention_velocity: number | null;
  sentiment_score: number | null;
  cross_source_score: number | null;
  volume_anomaly: number | null;
  sources_present: string[] | null;
  sample_topics: { topics: SampleTopic[] } | null;
  generated_at: string;
  expires_at: string | null;
}

export interface SampleTopic {
  text: string;
  source: string;
  url: string | null;
}

export interface TrendingTopic {
  id: string;
  source_name: string;
  raw_text: string;
  url: string | null;
  score: number | null;
  comment_count: number | null;
  collected_at: string;
}

export interface SourceStatus {
  source_name: string;
  last_run_at: string | null;
  last_status: string | null;
  items_fetched: number | null;
  is_healthy: boolean;
}

export interface TickerDetail {
  symbol: string;
  name: string;
  sector: string | null;
  exchange: string | null;
  latest_signal: Signal | null;
  signal_history: Signal[];
}
