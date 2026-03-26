"use client";

import type { SourceStatus } from "@/types/signal";
import { formatRelativeTime, cn } from "@/lib/utils";

interface Props {
  statuses: SourceStatus[];
  onTrigger: (source: string) => void;
}

const SOURCE_LABELS: Record<string, string> = {
  hackernews: "Hacker News",
  reddit: "Reddit",
  google_trends: "Google Trends",
  yahoo_finance: "Yahoo Finance",
};

export function SourceStatusBar({ statuses, onTrigger }: Props) {
  return (
    <div className="flex gap-4 overflow-x-auto pb-1">
      {statuses.map((s) => (
        <div
          key={s.source_name}
          className="flex items-center gap-2 bg-gray-900 rounded-lg border border-gray-800 px-3 py-2 shrink-0"
        >
          <span
            className={cn(
              "w-2 h-2 rounded-full shrink-0",
              s.is_healthy ? "bg-emerald-500" : s.last_status === "failed" ? "bg-red-500" : "bg-gray-600"
            )}
          />
          <div>
            <p className="text-xs font-medium text-gray-200">
              {SOURCE_LABELS[s.source_name] || s.source_name}
            </p>
            <p className="text-[10px] text-gray-500">
              {s.last_run_at ? formatRelativeTime(s.last_run_at) : "Never"}{" "}
              {s.items_fetched != null && `· ${s.items_fetched} items`}
            </p>
          </div>
          <button
            onClick={() => onTrigger(s.source_name)}
            className="ml-1 text-[10px] text-blue-400 hover:text-blue-300 shrink-0"
            title="Trigger ingestion"
          >
            ↻
          </button>
        </div>
      ))}
    </div>
  );
}
