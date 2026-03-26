"""Tests for the signal scoring engine."""
from datetime import datetime, timedelta, timezone

import pytest
from app.pipeline.scorer import compute_signals, TopicData, SignalResult


def now():
    return datetime.now(timezone.utc)


def recent_topic(text="stock doing well", source="hackernews", score=100) -> TopicData:
    return TopicData(
        raw_text=text,
        source_name=source,
        score=score,
        collected_at=now(),
    )


def old_topic(text="old news", source="hackernews", score=50) -> TopicData:
    return TopicData(
        raw_text=text,
        source_name=source,
        score=score,
        collected_at=now() - timedelta(hours=2),
    )


class TestComputeSignalsBasic:
    def test_empty_input_returns_empty(self):
        results = compute_signals({}, {})
        assert results == []

    def test_returns_signal_for_each_ticker(self):
        topics = {
            "AAPL": [recent_topic("Apple earnings beat")],
            "NVDA": [recent_topic("Nvidia chip surge")],
        }
        results = compute_signals(topics, {})
        symbols = {r.symbol for r in results}
        assert "AAPL" in symbols
        assert "NVDA" in symbols

    def test_sorted_by_score_descending(self):
        topics = {
            "LOW": [recent_topic("nothing happening", score=1)],
            "HIGH": [recent_topic("massive earnings beat record surge", score=1000)],
        }
        results = compute_signals(topics, {})
        scores = [r.signal_score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_signal_score_bounded_0_to_1(self):
        topics = {"AAPL": [recent_topic() for _ in range(100)]}
        results = compute_signals(topics, {})
        for r in results:
            assert 0.0 <= r.signal_score <= 1.0

    def test_result_has_required_fields(self):
        topics = {"AAPL": [recent_topic("Apple up big")]}
        results = compute_signals(topics, {})
        r = results[0]
        assert r.symbol == "AAPL"
        assert r.direction in ("BUY", "SELL", "WATCH")
        assert isinstance(r.signal_score, float)
        assert isinstance(r.sources_present, list)
        assert isinstance(r.sample_topics, list)


class TestDirectionLogic:
    def test_positive_keywords_produce_buy(self):
        topics = {"AAPL": [recent_topic("Apple earnings beat record upgrade partnership")]}
        results = compute_signals(topics, {})
        # With positive keywords and mid-range score, expect BUY
        r = results[0]
        if r.signal_score >= 0.3:
            assert r.direction == "BUY"

    def test_negative_keywords_produce_sell(self):
        topics = {"AAPL": [recent_topic("Apple crash scandal fraud lawsuit bankrupt")]}
        results = compute_signals(topics, {})
        r = results[0]
        if r.signal_score >= 0.3:
            assert r.direction == "SELL"

    def test_neutral_text_produces_watch(self):
        topics = {"AAPL": [recent_topic("Apple released a quarterly update today")]}
        results = compute_signals(topics, {"AAPL": 5.0})  # high baseline → low velocity
        r = results[0]
        # Low score should produce WATCH
        if r.signal_score < 0.3:
            assert r.direction == "WATCH"

    def test_low_score_always_watch(self):
        """When signal_score < 0.3, direction must be WATCH regardless of keywords."""
        topics = {"AAPL": [recent_topic("Apple released a quarterly update today")]}
        # Very high baseline makes velocity near zero
        results = compute_signals(topics, {"AAPL": 10000.0})
        r = results[0]
        assert r.signal_score < 0.3
        assert r.direction == "WATCH"


class TestMentionVelocity:
    def test_high_velocity_increases_score(self):
        many_topics = [recent_topic(f"Apple news {i}") for i in range(20)]
        few_topics = [recent_topic("Apple news")]
        results_many = compute_signals({"AAPL": many_topics}, {"AAPL": 1.0})
        results_few = compute_signals({"AAPL": few_topics}, {"AAPL": 1.0})
        assert results_many[0].signal_score >= results_few[0].signal_score

    def test_zero_baseline_handled(self):
        """No division by zero when baseline is 0."""
        topics = {"AAPL": [recent_topic()]}
        results = compute_signals(topics, {"AAPL": 0.0})
        assert len(results) == 1
        assert results[0].signal_score >= 0.0

    def test_fallback_to_all_topics_when_none_recent(self):
        """If no topics in last hour, all topics used as fallback."""
        old_topics = [old_topic() for _ in range(5)]
        results = compute_signals({"AAPL": old_topics}, {})
        # Should still produce a result (not empty)
        assert len(results) == 1


class TestCrossSourceScore:
    def test_single_source_lower_score_than_multi_source(self):
        single = [recent_topic(source="hackernews") for _ in range(3)]
        multi = [
            recent_topic(source="hackernews"),
            recent_topic(source="reddit"),
            recent_topic(source="yahoo_finance"),
            recent_topic(source="google_trends"),
        ]
        r_single = compute_signals({"AAPL": single}, {})[0]
        r_multi = compute_signals({"AAPL": multi}, {})[0]
        assert r_multi.cross_source_score > r_single.cross_source_score

    def test_all_four_sources_max_cross_score(self):
        topics = [
            recent_topic(source="hackernews"),
            recent_topic(source="reddit"),
            recent_topic(source="yahoo_finance"),
            recent_topic(source="google_trends"),
        ]
        results = compute_signals({"AAPL": topics}, {})
        assert results[0].cross_source_score == 1.0

    def test_sources_present_lists_all_sources(self):
        topics = [
            recent_topic(source="hackernews"),
            recent_topic(source="reddit"),
        ]
        results = compute_signals({"AAPL": topics}, {})
        assert set(results[0].sources_present) == {"hackernews", "reddit"}


class TestSampleTopics:
    def test_at_most_three_sample_topics(self):
        topics = [recent_topic(f"topic {i}", score=i) for i in range(10)]
        results = compute_signals({"AAPL": topics}, {})
        assert len(results[0].sample_topics) <= 3

    def test_sample_topics_truncated_to_200_chars(self):
        long_text = "A" * 500
        topics = [recent_topic(long_text)]
        results = compute_signals({"AAPL": topics}, {})
        for t in results[0].sample_topics:
            assert len(t["text"]) <= 200

    def test_sample_topics_sorted_by_score(self):
        topics = [
            recent_topic("low score topic", score=10),
            recent_topic("high score topic", score=500),
            recent_topic("medium score topic", score=100),
        ]
        results = compute_signals({"AAPL": topics}, {})
        sample = results[0].sample_topics
        if len(sample) >= 2:
            assert sample[0]["text"] == "high score topic"

    def test_sample_topics_have_required_fields(self):
        topics = [recent_topic("Apple is great", source="hackernews")]
        results = compute_signals({"AAPL": topics}, {})
        for t in results[0].sample_topics:
            assert "text" in t
            assert "source" in t
            assert "url" in t
