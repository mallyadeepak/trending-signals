import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatScore(score: number): string {
  return (score * 100).toFixed(0);
}

export function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return "just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.floor(diffHr / 24)}d ago`;
}

export function directionColor(direction: string): string {
  switch (direction) {
    case "BUY": return "text-emerald-400";
    case "SELL": return "text-red-400";
    case "WATCH": return "text-yellow-400";
    default: return "text-gray-400";
  }
}

export function directionBg(direction: string): string {
  switch (direction) {
    case "BUY": return "bg-emerald-500/10 border-emerald-500/30";
    case "SELL": return "bg-red-500/10 border-red-500/30";
    case "WATCH": return "bg-yellow-500/10 border-yellow-500/30";
    default: return "bg-gray-500/10 border-gray-500/30";
  }
}

export function sourceIcon(source: string): string {
  switch (source) {
    case "reddit": return "Reddit";
    case "hackernews": return "HN";
    case "google_trends": return "GT";
    case "yahoo_finance": return "YF";
    default: return source.slice(0, 2).toUpperCase();
  }
}
