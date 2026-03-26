import { api } from "@/lib/api";
import { SignalFeed } from "@/components/dashboard/SignalFeed";
import { TrendingTopicsPanel } from "@/components/dashboard/TrendingTopicsPanel";
import { DashboardClient } from "@/components/dashboard/DashboardClient";

export const revalidate = 30;

export default async function DashboardPage() {
  const [signals, topics, statuses] = await Promise.allSettled([
    api.getSignals({ limit: "50" }),
    api.getTrending(),
    api.getSourcesStatus(),
  ]);

  const initialSignals = signals.status === "fulfilled" ? signals.value : [];
  const initialTopics = topics.status === "fulfilled" ? topics.value : [];
  const initialStatuses = statuses.status === "fulfilled" ? statuses.value : [];

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-white">Trending Signals</h1>
            <p className="text-gray-500 text-xs mt-0.5">
              Real-time stock signals from Reddit, HN, Google Trends &amp; Yahoo Finance
            </p>
          </div>
          <div className="text-xs text-gray-600">
            {initialSignals.length} active signals
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        {/* Source status + trigger */}
        <DashboardClient initialStatuses={initialStatuses} />

        {/* Main layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Signal feed — takes 2/3 */}
          <div className="lg:col-span-2">
            <h2 className="text-sm font-semibold text-gray-200 mb-3">Signal Feed</h2>
            <SignalFeed initialSignals={initialSignals} />
          </div>

          {/* Trending topics — takes 1/3 */}
          <div>
            <TrendingTopicsPanel topics={initialTopics} />
          </div>
        </div>
      </main>
    </div>
  );
}
