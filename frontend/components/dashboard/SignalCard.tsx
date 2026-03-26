"use client";

import Link from "next/link";
import type { Signal } from "@/types/signal";
import { directionBg, directionColor, formatRelativeTime, formatScore, sourceIcon } from "@/lib/utils";
import { cn } from "@/lib/utils";

const ALL_SOURCES = ["reddit", "hackernews", "google_trends", "yahoo_finance"];

interface Props {
  signal: Signal;
}

export function SignalCard({ signal }: Props) {
  const topics = signal.sample_topics?.topics ?? [];
  const sources = signal.sources_present ?? [];

  return (
    <Link href={`/ticker/${signal.ticker.symbol}`}>
      <div
        className={cn(
          "rounded-xl border p-4 cursor-pointer transition-all hover:scale-[1.01] hover:shadow-lg",
          directionBg(signal.direction)
        )}
      >
        {/* Header */}
        <div className="flex items-start justify-between gap-2 mb-3">
          <div>
            <div className="flex items-center gap-2">
              <span className={cn("text-lg font-bold", directionColor(signal.direction))}>
                {signal.direction}
              </span>
              <span className="text-white font-semibold text-base">${signal.ticker.symbol}</span>
            </div>
            <p className="text-gray-400 text-xs mt-0.5">{signal.ticker.name}</p>
            {signal.ticker.sector && (
              <p className="text-gray-500 text-xs">{signal.ticker.sector}</p>
            )}
          </div>
          <div className="text-right shrink-0">
            <div className="text-2xl font-bold text-white">{formatScore(signal.signal_score)}</div>
            <div className="text-gray-400 text-xs">/ 100</div>
          </div>
        </div>

        {/* Score bar */}
        <div className="w-full bg-gray-800 rounded-full h-1.5 mb-3">
          <div
            className={cn(
              "h-1.5 rounded-full transition-all",
              signal.direction === "BUY"
                ? "bg-emerald-500"
                : signal.direction === "SELL"
                ? "bg-red-500"
                : "bg-yellow-500"
            )}
            style={{ width: `${signal.signal_score * 100}%` }}
          />
        </div>

        {/* Source indicators */}
        <div className="flex gap-1.5 mb-3">
          {ALL_SOURCES.map((src) => (
            <span
              key={src}
              className={cn(
                "text-xs px-1.5 py-0.5 rounded font-mono",
                sources.includes(src)
                  ? "bg-blue-600/30 text-blue-300 border border-blue-600/40"
                  : "bg-gray-800 text-gray-600"
              )}
            >
              {sourceIcon(src)}
            </span>
          ))}
        </div>

        {/* Sample topics */}
        {topics.length > 0 && (
          <div className="space-y-1">
            {topics.slice(0, 2).map((t, i) => (
              <p key={i} className="text-gray-400 text-xs line-clamp-1">
                <span className="text-gray-500">{sourceIcon(t.source)}: </span>
                {t.text}
              </p>
            ))}
          </div>
        )}

        <p className="text-gray-600 text-xs mt-2">{formatRelativeTime(signal.generated_at)}</p>
      </div>
    </Link>
  );
}
