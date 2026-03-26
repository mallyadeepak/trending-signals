"use client";

import { useEffect, useState, useCallback } from "react";
import type { Signal } from "@/types/signal";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function useSignalStream() {
  const [latestSignals, setLatestSignals] = useState<Signal[]>([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    let es: EventSource;
    let reconnectTimeout: ReturnType<typeof setTimeout>;

    function connect() {
      es = new EventSource(`${API_BASE}/api/v1/stream`);

      es.onopen = () => setConnected(true);

      es.onmessage = (event) => {
        try {
          const signal: Signal = JSON.parse(event.data);
          setLatestSignals((prev) => {
            // Keep only last 10 live signals, dedupe by id
            const next = [signal, ...prev.filter((s) => s.id !== signal.id)].slice(0, 10);
            return next;
          });
        } catch {
          // ignore parse errors
        }
      };

      es.onerror = () => {
        setConnected(false);
        es.close();
        reconnectTimeout = setTimeout(connect, 5000);
      };
    }

    connect();

    return () => {
      es?.close();
      clearTimeout(reconnectTimeout);
    };
  }, []);

  return { latestSignals, connected };
}
