"use client";

import { useState } from "react";
import type { SourceStatus } from "@/types/signal";
import { SourceStatusBar } from "./SourceStatusBar";
import { api } from "@/lib/api";

interface Props {
  initialStatuses: SourceStatus[];
}

export function DashboardClient({ initialStatuses }: Props) {
  const [statuses, setStatuses] = useState(initialStatuses);
  const [triggering, setTriggering] = useState<string | null>(null);

  async function handleTrigger(sourceName: string) {
    setTriggering(sourceName);
    try {
      await api.triggerIngest(sourceName);
      // Refresh statuses after a moment
      setTimeout(async () => {
        const fresh = await api.getSourcesStatus();
        setStatuses(fresh);
        setTriggering(null);
      }, 3000);
    } catch {
      setTriggering(null);
    }
  }

  return (
    <div>
      <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
        Data Sources
      </h2>
      <SourceStatusBar statuses={statuses} onTrigger={handleTrigger} />
      {triggering && (
        <p className="text-xs text-blue-400 mt-2">
          Triggering {triggering} ingestion...
        </p>
      )}
    </div>
  );
}
