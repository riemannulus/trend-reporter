"""Tests for KeywordTracker - TDD approach."""

import pytest
from dataclasses import dataclass


@dataclass
class FlashAnalysisResult:
    """Mock FlashAnalysisResult for testing."""
    category: str
    importance_score: int
    keywords: list[str]
    flash_summary: str
    is_must_read: bool


def test_extract_keywords_returns_keyword_frequencies():
    """Test that extract_keywords aggregates keyword counts from results."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    results = [
        FlashAnalysisResult(
            category="zk",
            importance_score=9,
            keywords=["zkVM", "RISC Zero", "proof"],
            flash_summary="zkVM breakthrough",
            is_must_read=True,
        ),
        FlashAnalysisResult(
            category="consensus",
            importance_score=7,
            keywords=["PoS", "zkVM", "BFT"],
            flash_summary="Consensus update",
            is_must_read=False,
        ),
        FlashAnalysisResult(
            category="zk",
            importance_score=8,
            keywords=["zkVM", "proof", "verification"],
            flash_summary="Proof optimization",
            is_must_read=True,
        ),
    ]

    keyword_freq = tracker.extract_keywords(results)

    assert keyword_freq["zkVM"] == 3
    assert keyword_freq["proof"] == 2
    assert keyword_freq["RISC Zero"] == 1
    assert keyword_freq["PoS"] == 1
    assert keyword_freq["BFT"] == 1
    assert keyword_freq["verification"] == 1


def test_extract_keywords_handles_empty_results():
    """Test that extract_keywords handles empty results list."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()
    keyword_freq = tracker.extract_keywords([])

    assert keyword_freq == {}


def test_extract_keywords_handles_empty_keyword_lists():
    """Test that extract_keywords handles results with empty keywords."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    results = [
        FlashAnalysisResult(
            category="zk",
            importance_score=5,
            keywords=[],
            flash_summary="No keywords",
            is_must_read=False,
        ),
    ]

    keyword_freq = tracker.extract_keywords(results)

    assert keyword_freq == {}


def test_find_new_keywords_identifies_new_keywords():
    """Test that find_new_keywords identifies keywords not in historical data."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    current = {"zkVM": 5, "parallel EVM": 3, "data availability": 2}
    historical = [
        {"zkVM": 3, "data availability": 4},
        {"zkVM": 2, "rollup": 3},
    ]

    new_keywords = tracker.find_new_keywords(current, historical)

    assert "parallel EVM" in new_keywords
    assert "zkVM" not in new_keywords
    assert "data availability" not in new_keywords


def test_find_new_keywords_handles_empty_historical():
    """Test that find_new_keywords handles empty historical data."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    current = {"zkVM": 5, "PoS": 3}
    historical = []

    new_keywords = tracker.find_new_keywords(current, historical)

    # All keywords are "new" when there's no history
    assert set(new_keywords) == {"zkVM", "PoS"}


def test_find_new_keywords_handles_empty_current():
    """Test that find_new_keywords handles empty current keywords."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    current = {}
    historical = [{"zkVM": 3}]

    new_keywords = tracker.find_new_keywords(current, historical)

    assert new_keywords == []


def test_find_persistent_keywords_identifies_recurring_keywords():
    """Test that find_persistent_keywords identifies keywords appearing consistently."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    current = {"data availability": 5, "zkVM": 4, "MEV": 2}
    historical = [
        {"data availability": 3, "zkVM": 2, "rollup": 3},
        {"data availability": 4, "zkVM": 3, "PoS": 2},
        {"data availability": 2, "rollup": 1, "MEV": 3},
    ]

    # data availability appears in all 3 historical + current = 4 times
    # zkVM appears in 2 historical + current = 3 times
    # MEV appears in 1 historical + current = 2 times
    persistent = tracker.find_persistent_keywords(current, historical, min_occurrences=3)

    assert "data availability" in persistent
    assert "zkVM" in persistent
    assert "MEV" not in persistent
    assert "rollup" not in persistent


def test_find_persistent_keywords_respects_min_occurrences():
    """Test that find_persistent_keywords respects min_occurrences parameter."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    current = {"zkVM": 5}
    historical = [
        {"zkVM": 3},
        {"zkVM": 2},
    ]

    # zkVM appears 3 times total (current + 2 historical)
    persistent_min_3 = tracker.find_persistent_keywords(current, historical, min_occurrences=3)
    assert "zkVM" in persistent_min_3

    persistent_min_4 = tracker.find_persistent_keywords(current, historical, min_occurrences=4)
    assert "zkVM" not in persistent_min_4


def test_find_persistent_keywords_handles_empty_data():
    """Test that find_persistent_keywords handles empty data."""
    from src.trend.keyword_tracker import KeywordTracker

    tracker = KeywordTracker()

    # Empty current
    persistent = tracker.find_persistent_keywords({}, [{"zkVM": 3}], min_occurrences=2)
    assert persistent == []

    # Empty historical
    persistent = tracker.find_persistent_keywords({"zkVM": 5}, [], min_occurrences=2)
    assert persistent == []

    # Both empty
    persistent = tracker.find_persistent_keywords({}, [], min_occurrences=2)
    assert persistent == []
