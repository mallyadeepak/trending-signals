"""Tests for the ticker correlator."""
import pytest
from app.pipeline.correlator import correlate, TickerMatch


def symbols(matches: list[TickerMatch]) -> set[str]:
    return {m.symbol for m in matches}


def by_symbol(matches: list[TickerMatch], symbol: str) -> TickerMatch | None:
    return next((m for m in matches if m.symbol == symbol), None)


class TestDirectSymbolMatch:
    def test_dollar_ticker_extracted(self):
        matches = correlate("$AAPL is up today")
        assert "AAPL" in symbols(matches)

    def test_dollar_ticker_has_full_confidence(self):
        matches = correlate("$AAPL is up today")
        m = by_symbol(matches, "AAPL")
        assert m is not None
        assert m.confidence == 1.0
        assert m.method == "direct_symbol"

    def test_bare_ticker_extracted(self):
        matches = correlate("NVDA reported earnings today")
        assert "NVDA" in symbols(matches)

    def test_bare_ticker_confidence(self):
        matches = correlate("NVDA reported earnings today")
        m = by_symbol(matches, "NVDA")
        assert m is not None
        assert m.confidence == 0.9

    def test_hyphenated_ticker(self):
        matches = correlate("$BRK-B is Warren Buffett's stock")
        assert "BRK-B" in symbols(matches)

    def test_multiple_tickers_in_text(self):
        matches = correlate("$AAPL and $MSFT both rose today")
        syms = symbols(matches)
        assert "AAPL" in syms
        assert "MSFT" in syms

    def test_unknown_ticker_not_extracted(self):
        matches = correlate("$ZZZZ is not a real ticker")
        assert "ZZZZ" not in symbols(matches)

    def test_empty_string(self):
        matches = correlate("")
        assert matches == []

    def test_whitespace_only(self):
        matches = correlate("   ")
        assert matches == []

    def test_deduplication_same_ticker(self):
        """Same ticker mentioned multiple ways should appear once."""
        matches = correlate("$AAPL AAPL Apple up big today")
        aapl_matches = [m for m in matches if m.symbol == "AAPL"]
        assert len(aapl_matches) == 1

    def test_dollar_prefix_wins_over_bare(self):
        """$AAPL mention should produce direct_symbol, not bare."""
        matches = correlate("$AAPL AAPL is doing great")
        m = by_symbol(matches, "AAPL")
        assert m.method == "direct_symbol"
        assert m.confidence == 1.0


class TestAliasMatch:
    def test_company_name_match(self):
        matches = correlate("Apple released a new product today")
        assert "AAPL" in symbols(matches)

    def test_alias_match_confidence(self):
        matches = correlate("Apple released a new product today")
        m = by_symbol(matches, "AAPL")
        assert m is not None
        assert m.confidence == 0.8
        assert m.method == "alias_match"

    def test_nvidia_alias(self):
        matches = correlate("Nvidia announces new H100 chip")
        assert "NVDA" in symbols(matches)

    def test_tesla_alias(self):
        matches = correlate("Elon Musk discusses Tesla Cybertruck deliveries")
        syms = symbols(matches)
        assert "TSLA" in syms

    def test_case_insensitive_alias(self):
        matches = correlate("APPLE and apple and Apple all match")
        aapl_matches = [m for m in matches if m.symbol == "AAPL"]
        assert len(aapl_matches) == 1

    def test_short_alias_ignored(self):
        """Aliases shorter than 3 chars should not match."""
        # "V" is Visa but aliases shorter than 3 chars are filtered
        matches = correlate("v is the ticker")
        # Should not produce spurious Visa match from single letter
        v_match = by_symbol(matches, "V")
        # If it matches at all it must be via direct symbol, not a short alias
        if v_match:
            assert v_match.method in ("direct_symbol",)

    def test_crypto_alias(self):
        matches = correlate("Bitcoin surges past all-time high")
        assert "BTC-USD" in symbols(matches)


class TestEdgeCases:
    def test_no_financial_content(self):
        matches = correlate("The weather is nice today, let's go for a walk")
        assert matches == []

    def test_very_long_text(self):
        text = "AAPL " * 100 + "is doing well"
        matches = correlate(text)
        aapl_matches = [m for m in matches if m.symbol == "AAPL"]
        assert len(aapl_matches) == 1

    def test_returns_list(self):
        result = correlate("some text")
        assert isinstance(result, list)

    def test_match_fields_present(self):
        matches = correlate("$NVDA earnings beat")
        assert len(matches) > 0
        m = matches[0]
        assert hasattr(m, "symbol")
        assert hasattr(m, "method")
        assert hasattr(m, "confidence")
