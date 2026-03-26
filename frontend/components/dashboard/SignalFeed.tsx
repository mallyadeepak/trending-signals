"use client";

import { useState } from "react";
import type { Signal } from "@/types/signal";
import { SignalCard } from "./SignalCard";
import { useSignalStream } from "@/hooks/useSignalStream";
import { cn } from "@/lib/utils";

interface Props {
  initialSignals: Signal[];
}

type Filter = "ALL" | "BUY" | "SELL" | "WATCH";

export function SignalFeed({ initialSignals }: Props) {
  const [filter, setFilter] = useState<Filter>("ALL");
  const { latestSignals, connected } = useSignalStream();

  // Merge live signals with initial, dedupe by id
  const allSignals = [...latestSignals, ...initialSignals].reduce<Signal[]>((acc, s) => {
    if (!acc.find((x) => x.id === s.id)) acc.push(s);
    return acc;
  }, []);

  const filtered =
    filter === "ALL" ? allSignals : allSignals.filter((s) => s.direction === filter);

  const filters: Filter[] = ["ALL", "BUY", "SELL", "WATCH"];

  return (
    <div>
      {/* Filter tabs + live indicator */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex gap-1">
          {filters.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={cn(
                "px-3 py-1 rounded-lg text-sm font-medium transition-colors",
                filter === f
                  ? "bg-blue-600 text-white"
                  : "text-gray-400 hover:text-white hover:bg-gray-800"
              )}
            >
              {f}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-1.5 text-xs">
          <span className={cn("w-2 h-2 rounded-full", connected ? "bg-emerald-500 animate-pulse" : "bg-gray-600")} />
          <span className="text-gray-500">{connected ? "Live" : "Reconnecting..."}</span>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <p>No signals yet. Trigger an ingestion run to get started.</p>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {filtered.map((signal) => (
            <SignalCard key={signal.id} signal={signal} />
          ))}
        </div>
      )}
    </div>
  );
}
