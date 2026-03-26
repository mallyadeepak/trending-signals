import {
  formatScore,
  formatRelativeTime,
  directionColor,
  directionBg,
  sourceIcon,
  cn,
} from "@/lib/utils";

describe("cn", () => {
  it("merges class names", () => {
    expect(cn("foo", "bar")).toBe("foo bar");
  });

  it("deduplicates tailwind classes", () => {
    expect(cn("text-red-500", "text-blue-500")).toBe("text-blue-500");
  });

  it("handles conditional classes", () => {
    expect(cn("base", false && "not-included")).toBe("base");
    expect(cn("base", true && "included")).toBe("base included");
  });

  it("handles undefined and null", () => {
    expect(cn("base", undefined, null)).toBe("base");
  });
});

describe("formatScore", () => {
  it("converts 0 to '0'", () => {
    expect(formatScore(0)).toBe("0");
  });

  it("converts 1.0 to '100'", () => {
    expect(formatScore(1.0)).toBe("100");
  });

  it("converts 0.5 to '50'", () => {
    expect(formatScore(0.5)).toBe("50");
  });

  it("converts 0.756 to '76'", () => {
    expect(formatScore(0.756)).toBe("76");
  });

  it("converts 0.004 to '0'", () => {
    expect(formatScore(0.004)).toBe("0");
  });

  it("returns a string", () => {
    expect(typeof formatScore(0.5)).toBe("string");
  });
});

describe("formatRelativeTime", () => {
  function dateSecondsAgo(seconds: number): string {
    return new Date(Date.now() - seconds * 1000).toISOString();
  }

  it("returns 'just now' for very recent timestamps", () => {
    expect(formatRelativeTime(dateSecondsAgo(5))).toBe("just now");
  });

  it("returns 'just now' for 59 seconds ago", () => {
    expect(formatRelativeTime(dateSecondsAgo(59))).toBe("just now");
  });

  it("returns minutes for 1-59 minutes ago", () => {
    expect(formatRelativeTime(dateSecondsAgo(60))).toBe("1m ago");
    expect(formatRelativeTime(dateSecondsAgo(300))).toBe("5m ago");
    expect(formatRelativeTime(dateSecondsAgo(3540))).toBe("59m ago");
  });

  it("returns hours for 1-23 hours ago", () => {
    expect(formatRelativeTime(dateSecondsAgo(3600))).toBe("1h ago");
    expect(formatRelativeTime(dateSecondsAgo(7200))).toBe("2h ago");
    expect(formatRelativeTime(dateSecondsAgo(82800))).toBe("23h ago");
  });

  it("returns days for 24+ hours ago", () => {
    expect(formatRelativeTime(dateSecondsAgo(86400))).toBe("1d ago");
    expect(formatRelativeTime(dateSecondsAgo(172800))).toBe("2d ago");
  });
});

describe("directionColor", () => {
  it("returns emerald for BUY", () => {
    expect(directionColor("BUY")).toBe("text-emerald-400");
  });

  it("returns red for SELL", () => {
    expect(directionColor("SELL")).toBe("text-red-400");
  });

  it("returns yellow for WATCH", () => {
    expect(directionColor("WATCH")).toBe("text-yellow-400");
  });

  it("returns gray for unknown direction", () => {
    expect(directionColor("UNKNOWN")).toBe("text-gray-400");
    expect(directionColor("")).toBe("text-gray-400");
    expect(directionColor("EXPIRED")).toBe("text-gray-400");
  });
});

describe("directionBg", () => {
  it("returns emerald bg for BUY", () => {
    expect(directionBg("BUY")).toContain("emerald");
  });

  it("returns red bg for SELL", () => {
    expect(directionBg("SELL")).toContain("red");
  });

  it("returns yellow bg for WATCH", () => {
    expect(directionBg("WATCH")).toContain("yellow");
  });

  it("returns gray bg for unknown", () => {
    expect(directionBg("WHATEVER")).toContain("gray");
  });

  it("includes both bg and border classes", () => {
    const cls = directionBg("BUY");
    expect(cls).toContain("bg-");
    expect(cls).toContain("border-");
  });
});

describe("sourceIcon", () => {
  it("returns 'Reddit' for reddit", () => {
    expect(sourceIcon("reddit")).toBe("Reddit");
  });

  it("returns 'HN' for hackernews", () => {
    expect(sourceIcon("hackernews")).toBe("HN");
  });

  it("returns 'GT' for google_trends", () => {
    expect(sourceIcon("google_trends")).toBe("GT");
  });

  it("returns 'YF' for yahoo_finance", () => {
    expect(sourceIcon("yahoo_finance")).toBe("YF");
  });

  it("returns first 2 chars uppercase for unknown source", () => {
    expect(sourceIcon("bloomberg")).toBe("BL");
    expect(sourceIcon("stocktwits")).toBe("ST");
  });

  it("handles short source names", () => {
    expect(sourceIcon("x")).toBe("X");
  });
});
