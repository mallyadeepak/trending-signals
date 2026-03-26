"use client";

import { useState } from "react";
import type { TrendingTopic } from "@/types/signal";
import { formatRelativeTime, cn } from "@/lib/utils";

interface Props {
  topics: TrendingTopic[];
}

const SOURCES = [
  { key: "all", label: "All" },
  { key: "hackernews", label: "HN" },
  { key: "reddit", label: "Reddit" },
  { key: "google_trends", label: "Trends" },
  { key: "yahoo_finance", label: "Yahoo" },
];

export function TrendingTopicsPanel({ topics }: Props) {
  const [activeSource, setActiveSource] = useState("all");

  const filtered =
    activeSource === "all"
      ? topics
      : topics.filter((t) => t.source_name === activeSource);

  return (
    <div className="bg-gray-900 rounded-xl border border-gray-800 p-4 h-full">
      <h2 className="text-sm font-semibold text-gray-200 mb-3">Trending Now</h2>

      {/* Source tabs */}
      <div className="flex gap-1 mb-3 overflow-x-auto">
        {SOURCES.map((s) => (
          <button
            key={s.key}
            onClick={() => setActiveSource(s.key)}
            className={cn(
              "px-2 py-1 rounded text-xs font-medium whitespace-nowrap transition-colors",
              activeSource === s.key
                ? "bg-gray-700 text-white"
                : "text-gray-500 hover:text-gray-300"
            )}
          >
            {s.label}
          </button>
        ))}
      </div>

      {/* Topic list */}
      <div className="space-y-2 overflow-y-auto max-h-[500px] pr-1">
        {filtered.slice(0, 40).map((topic, i) => (
          <div key={topic.id} className="flex gap-2 items-start group">
            <span className="text-gray-600 text-xs w-4 shrink-0 mt-0.5">{i + 1}</span>
            <div className="min-w-0 flex-1">
              {topic.url ? (
                <a
                  href={topic.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-xs text-gray-300 hover:text-white line-clamp-2 leading-relaxed"
                >
                  {topic.raw_text}
                </a>
              ) : (
                <p className="text-xs text-gray-300 line-clamp-2 leading-relaxed">{topic.raw_text}</p>
              )}
              <div className="flex items-center gap-2 mt-0.5">
                <span className="text-gray-600 text-[10px]">{formatRelativeTime(topic.collected_at)}</span>
                {topic.score !== null && topic.score > 0 && (
                  <span className="text-gray-600 text-[10px]">{topic.score} pts</span>
                )}
              </div>
            </div>
          </div>
        ))}
        {filtered.length === 0 && (
          <p className="text-gray-600 text-xs text-center py-4">No data yet</p>
        )}
      </div>
    </div>
  );
}
