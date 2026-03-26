import { api } from "@/lib/api";
import { notFound } from "next/navigation";
import Link from "next/link";
import { SentimentChart } from "@/components/ticker/SentimentChart";
import { directionColor, directionBg, formatScore, formatRelativeTime, sourceIcon, cn } from "@/lib/utils";

export const revalidate = 30;

interface Props {
  params: { symbol: string };
}

export default async function TickerPage({ params }: Props) {
  let ticker;
  try {
    ticker = await api.getTicker(params.symbol.toUpperCase());
  } catch {
    notFound();
  }

  const latest = ticker.latest_signal;

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="max-w-4xl mx-auto flex items-center gap-4">
          <Link href="/" className="text-gray-400 hover:text-white text-sm">
            ← Back
          </Link>
          <div>
            <h1 className="text-xl font-bold">${ticker.symbol}</h1>
            <p className="text-gray-400 text-xs">{ticker.name}</p>
          </div>
          {ticker.sector && (
            <span className="text-xs bg-gray-800 text-gray-400 px-2 py-1 rounded-full">
              {ticker.sector}
            </span>
          )}
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-6 space-y-6">
        {/* Latest signal hero */}
        {latest ? (
          <div className={cn("rounded-xl border p-6", directionBg(latest.direction))}>
            <div className="flex items-center justify-between">
              <div>
                <span className={cn("text-3xl font-bold", directionColor(latest.direction))}>
                  {latest.direction}
                </span>
                <p className="text-gray-400 text-sm mt-1">Current Signal</p>
              </div>
              <div className="text-right">
                <div className="text-4xl font-bold text-white">{formatScore(latest.signal_score)}</div>
                <div className="text-gray-400 text-sm">Signal Score</div>
              </div>
            </div>

            {/* Score breakdown */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-6">
              {[
                { label: "Velocity", value: latest.mention_velocity },
                { label: "Sentiment", value: latest.sentiment_score },
                { label: "Cross-Source", value: latest.cross_source_score },
                { label: "Vol. Anomaly", value: latest.volume_anomaly },
              ].map(({ label, value }) => (
                <div key={label} className="bg-black/20 rounded-lg p-3">
                  <p className="text-gray-500 text-xs mb-1">{label}</p>
                  <p className="text-white font-semibold">
                    {value != null ? `${formatScore(value)}` : "—"}
                  </p>
                  <div className="w-full bg-gray-800 rounded-full h-1 mt-1.5">
                    <div
                      className="h-1 rounded-full bg-blue-500"
                      style={{ width: `${(value ?? 0) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            {/* Sources */}
            {latest.sources_present && latest.sources_present.length > 0 && (
              <div className="flex gap-2 mt-4">
                {latest.sources_present.map((src) => (
                  <span key={src} className="text-xs bg-blue-600/20 text-blue-300 border border-blue-600/30 px-2 py-0.5 rounded font-mono">
                    {sourceIcon(src)}
                  </span>
                ))}
              </div>
            )}

            <p className="text-gray-500 text-xs mt-4">{formatRelativeTime(latest.generated_at)}</p>
          </div>
        ) : (
          <div className="rounded-xl border border-gray-800 p-6 text-center text-gray-500">
            No signal data yet for ${ticker.symbol}
          </div>
        )}

        {/* Signal score history chart */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
          <h2 className="text-sm font-semibold text-gray-200 mb-4">Signal Score History</h2>
          <SentimentChart signals={ticker.signal_history} />
        </div>

        {/* Contributing topics */}
        {latest?.sample_topics?.topics && latest.sample_topics.topics.length > 0 && (
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
            <h2 className="text-sm font-semibold text-gray-200 mb-3">Top Contributing Topics</h2>
            <div className="space-y-2">
              {latest.sample_topics.topics.map((t, i) => (
                <div key={i} className="flex gap-3 items-start">
                  <span className="text-xs bg-gray-800 text-gray-400 px-1.5 py-0.5 rounded font-mono shrink-0">
                    {sourceIcon(t.source)}
                  </span>
                  {t.url ? (
                    <a
                      href={t.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-sm text-gray-300 hover:text-white"
                    >
                      {t.text}
                    </a>
                  ) : (
                    <p className="text-sm text-gray-300">{t.text}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Signal history table */}
        {ticker.signal_history.length > 1 && (
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
            <h2 className="text-sm font-semibold text-gray-200 mb-3">Signal History</h2>
            <div className="space-y-2">
              {ticker.signal_history.map((s) => (
                <div key={s.id} className="flex items-center justify-between py-2 border-b border-gray-800 last:border-0">
                  <div className="flex items-center gap-3">
                    <span className={cn("text-sm font-medium", directionColor(s.direction))}>
                      {s.direction}
                    </span>
                    <div className="flex gap-1">
                      {(s.sources_present ?? []).map((src) => (
                        <span key={src} className="text-[10px] text-gray-500 font-mono">
                          {sourceIcon(src)}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-sm text-white font-mono">{formatScore(s.signal_score)}</span>
                    <span className="text-xs text-gray-500">{formatRelativeTime(s.generated_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
