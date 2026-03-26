import React from "react";
import { render, screen } from "@testing-library/react";
import "@testing-library/jest-dom";
import { SignalCard } from "@/components/dashboard/SignalCard";
import type { Signal } from "@/types/signal";

// Mock next/link to render a plain anchor
jest.mock("next/link", () => {
  return ({ href, children }: { href: string; children: React.ReactNode }) => (
    <a href={href}>{children}</a>
  );
});

function makeSignal(overrides: Partial<Signal> = {}): Signal {
  return {
    id: "test-signal-id",
    ticker: { symbol: "AAPL", name: "Apple", sector: "Technology" },
    direction: "BUY",
    signal_score: 0.85,
    mention_velocity: 0.7,
    sentiment_score: 0.8,
    cross_source_score: 0.75,
    volume_anomaly: 0.6,
    sources_present: ["hackernews", "reddit"],
    sample_topics: {
      topics: [
        { text: "Apple beats quarterly earnings", source: "hackernews", url: null },
        { text: "AAPL hits record high", source: "reddit", url: null },
      ],
    },
    generated_at: new Date(Date.now() - 300000).toISOString(), // 5 min ago
    expires_at: null,
    ...overrides,
  };
}

describe("SignalCard", () => {
  it("renders the ticker symbol", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText("$AAPL")).toBeInTheDocument();
  });

  it("renders the company name", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText("Apple")).toBeInTheDocument();
  });

  it("renders the direction label", () => {
    render(<SignalCard signal={makeSignal({ direction: "BUY" })} />);
    expect(screen.getByText("BUY")).toBeInTheDocument();
  });

  it("renders SELL direction", () => {
    render(<SignalCard signal={makeSignal({ direction: "SELL" })} />);
    expect(screen.getByText("SELL")).toBeInTheDocument();
  });

  it("renders WATCH direction", () => {
    render(<SignalCard signal={makeSignal({ direction: "WATCH" })} />);
    expect(screen.getByText("WATCH")).toBeInTheDocument();
  });

  it("renders the formatted score", () => {
    render(<SignalCard signal={makeSignal({ signal_score: 0.85 })} />);
    expect(screen.getByText("85")).toBeInTheDocument();
  });

  it("renders the sector", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText("Technology")).toBeInTheDocument();
  });

  it("renders sample topic text", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText(/Apple beats quarterly earnings/)).toBeInTheDocument();
  });

  it("renders all four source indicators", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText("HN")).toBeInTheDocument();
    expect(screen.getByText("Reddit")).toBeInTheDocument();
    expect(screen.getByText("GT")).toBeInTheDocument();
    expect(screen.getByText("YF")).toBeInTheDocument();
  });

  it("links to ticker detail page", () => {
    render(<SignalCard signal={makeSignal()} />);
    const link = screen.getByRole("link");
    expect(link).toHaveAttribute("href", "/ticker/AAPL");
  });

  it("renders relative timestamp", () => {
    render(<SignalCard signal={makeSignal()} />);
    expect(screen.getByText(/ago/)).toBeInTheDocument();
  });

  it("handles null sector gracefully", () => {
    const signal = makeSignal();
    signal.ticker.sector = null;
    expect(() => render(<SignalCard signal={signal} />)).not.toThrow();
  });

  it("handles empty sample topics", () => {
    const signal = makeSignal({ sample_topics: { topics: [] } });
    expect(() => render(<SignalCard signal={signal} />)).not.toThrow();
  });

  it("handles null sample_topics", () => {
    const signal = makeSignal({ sample_topics: null });
    expect(() => render(<SignalCard signal={signal} />)).not.toThrow();
  });

  it("handles null sources_present", () => {
    const signal = makeSignal({ sources_present: null });
    expect(() => render(<SignalCard signal={signal} />)).not.toThrow();
  });
});
