"""Tests for TrendComparator - TDD approach."""

import pytest
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from unittest.mock import AsyncMock, Mock


@dataclass
class FlashAnalysisResult:
    """Mock FlashAnalysisResult for testing."""
    category: str
    importance_score: int
    keywords: list[str]
    flash_summary: str
    is_must_read: bool


@pytest.mark.asyncio
async def test_compare_with_history_calculates_rising_categories():
    """Test that compare_with_history identifies rising categories."""
    from src.trend.comparator import TrendComparator

    # Mock repository
    mock_repo = AsyncMock()

    # Historical data: 7 days ago had fewer zk items
    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "category_counts": {"zk": 3, "consensus": 5, "security": 2},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=6)).isoformat(),
            "category_counts": {"zk": 4, "consensus": 4, "security": 3},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("zk", 9, ["zkVM"], "zkVM news", True),
        FlashAnalysisResult("zk", 8, ["proof"], "proof news", True),
        FlashAnalysisResult("zk", 7, ["RISC Zero"], "RISC news", False),
        FlashAnalysisResult("zk", 8, ["zkVM"], "More zkVM", True),
        FlashAnalysisResult("zk", 9, ["zkVM"], "zkVM again", True),
        FlashAnalysisResult("zk", 7, ["proof"], "Proof update", False),
        FlashAnalysisResult("consensus", 6, ["PoS"], "PoS update", False),
        FlashAnalysisResult("consensus", 5, ["BFT"], "BFT news", False),
        FlashAnalysisResult("security", 7, ["audit"], "Audit report", True),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # zk: current=6, previous avg=(3+4)/2=3.5, change=+71%
    # consensus: current=2, previous avg=(5+4)/2=4.5, change=-56%
    assert len(comparison.rising_categories) > 0

    zk_change = next((c for c in comparison.rising_categories if c.category == "zk"), None)
    assert zk_change is not None
    assert zk_change.current_count == 6
    assert zk_change.change_percent > 50  # Should show significant increase


@pytest.mark.asyncio
async def test_compare_with_history_calculates_declining_categories():
    """Test that compare_with_history identifies declining categories."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()

    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "category_counts": {"consensus": 10, "zk": 5},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=6)).isoformat(),
            "category_counts": {"consensus": 12, "zk": 4},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("consensus", 6, ["PoS"], "PoS update", False),
        FlashAnalysisResult("consensus", 5, ["BFT"], "BFT news", False),
        FlashAnalysisResult("zk", 7, ["zkVM"], "zkVM news", True),
        FlashAnalysisResult("zk", 8, ["proof"], "Proof news", True),
        FlashAnalysisResult("zk", 9, ["zkVM"], "More zkVM", True),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # consensus: current=2, previous avg=(10+12)/2=11, change=-82%
    assert len(comparison.declining_categories) > 0

    consensus_change = next(
        (c for c in comparison.declining_categories if c.category == "consensus"),
        None
    )
    assert consensus_change is not None
    assert consensus_change.current_count == 2
    assert consensus_change.change_percent < -50  # Should show significant decrease


@pytest.mark.asyncio
async def test_compare_with_history_identifies_new_keywords():
    """Test that compare_with_history identifies newly appearing keywords."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()

    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "keyword_frequencies": {"zkVM": 5, "rollup": 3},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=6)).isoformat(),
            "keyword_frequencies": {"zkVM": 4, "data availability": 2},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("zk", 9, ["zkVM", "parallel EVM"], "News 1", True),
        FlashAnalysisResult("zk", 8, ["parallel EVM", "TEE"], "News 2", True),
        FlashAnalysisResult("security", 7, ["TEE", "SGX"], "News 3", False),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # "parallel EVM", "TEE", "SGX" are new (not in historical)
    assert "parallel EVM" in comparison.new_keywords
    assert "TEE" in comparison.new_keywords
    assert "SGX" in comparison.new_keywords
    assert "zkVM" not in comparison.new_keywords  # Already existed


@pytest.mark.asyncio
async def test_compare_with_history_identifies_disappeared_keywords():
    """Test that compare_with_history identifies keywords that disappeared."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()

    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "keyword_frequencies": {"MEV": 5, "rollup": 3, "zkVM": 4},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=6)).isoformat(),
            "keyword_frequencies": {"MEV": 3, "rollup": 2, "PoS": 3},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("zk", 9, ["zkVM", "proof"], "News 1", True),
        FlashAnalysisResult("zk", 8, ["zkVM"], "News 2", True),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # "MEV", "rollup", "PoS" appeared in historical but not in current
    assert "MEV" in comparison.disappeared_keywords
    assert "rollup" in comparison.disappeared_keywords
    assert "PoS" in comparison.disappeared_keywords
    assert "zkVM" not in comparison.disappeared_keywords  # Still present


@pytest.mark.asyncio
async def test_compare_with_history_identifies_persistent_keywords():
    """Test that compare_with_history identifies persistent keywords."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()

    # data availability appears in all snapshots
    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "keyword_frequencies": {"data availability": 5, "zkVM": 3},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=6)).isoformat(),
            "keyword_frequencies": {"data availability": 4, "zkVM": 2},
        },
        {
            "snapshot_date": (date.today() - timedelta(days=5)).isoformat(),
            "keyword_frequencies": {"data availability": 6, "rollup": 3},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("scaling", 9, ["data availability", "zkVM"], "DA news", True),
        FlashAnalysisResult("scaling", 8, ["data availability"], "More DA", True),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # "data availability" appears in all 3 historical + current = 4 times
    # "zkVM" appears in 2 historical + current = 3 times
    assert "data availability" in comparison.persistent_keywords
    assert "zkVM" in comparison.persistent_keywords


@pytest.mark.asyncio
async def test_compare_with_history_handles_no_historical_data():
    """Test that compare_with_history handles absence of historical data."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()
    mock_repo.get_trend_history.return_value = []

    comparator = TrendComparator(mock_repo)

    current_results = [
        FlashAnalysisResult("zk", 9, ["zkVM"], "News 1", True),
        FlashAnalysisResult("consensus", 7, ["PoS"], "News 2", False),
    ]

    comparison = await comparator.compare_with_history(current_results, days=7)

    # No historical data means no changes to calculate
    assert len(comparison.rising_categories) == 0
    assert len(comparison.declining_categories) == 0
    # All keywords are "new" when there's no history
    assert set(comparison.new_keywords) == {"zkVM", "PoS"}
    assert len(comparison.disappeared_keywords) == 0
    assert len(comparison.persistent_keywords) == 0


@pytest.mark.asyncio
async def test_compare_with_history_handles_empty_current_results():
    """Test that compare_with_history handles empty current results."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()

    historical_snapshots = [
        {
            "snapshot_date": (date.today() - timedelta(days=7)).isoformat(),
            "keyword_frequencies": {"zkVM": 5},
            "category_counts": {"zk": 3},
        },
    ]

    mock_repo.get_trend_history.return_value = historical_snapshots

    comparator = TrendComparator(mock_repo)

    comparison = await comparator.compare_with_history([], days=7)

    assert len(comparison.rising_categories) == 0
    assert len(comparison.declining_categories) > 0  # All categories declined to 0
    assert len(comparison.new_keywords) == 0
    assert len(comparison.disappeared_keywords) > 0  # All keywords disappeared


@pytest.mark.asyncio
async def test_calculate_category_changes_computes_correct_percentages():
    """Test that _calculate_category_changes computes correct percentage changes."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()
    comparator = TrendComparator(mock_repo)

    current = {"zk": 10, "consensus": 5, "security": 8}
    previous = {"zk": 5, "consensus": 10, "scaling": 4}

    rising, declining = comparator._calculate_category_changes(current, previous)

    # zk: 5 -> 10 = +100%
    zk_change = next((c for c in rising if c.category == "zk"), None)
    assert zk_change is not None
    assert zk_change.current_count == 10
    assert zk_change.previous_count == 5
    assert zk_change.change_percent == 100.0

    # consensus: 10 -> 5 = -50%
    consensus_change = next((c for c in declining if c.category == "consensus"), None)
    assert consensus_change is not None
    assert consensus_change.current_count == 5
    assert consensus_change.previous_count == 10
    assert consensus_change.change_percent == -50.0

    # security: new category (0 -> 8)
    security_change = next((c for c in rising if c.category == "security"), None)
    assert security_change is not None
    assert security_change.previous_count == 0

    # scaling: disappeared (4 -> 0)
    scaling_change = next((c for c in declining if c.category == "scaling"), None)
    assert scaling_change is not None
    assert scaling_change.current_count == 0


@pytest.mark.asyncio
async def test_calculate_category_changes_handles_zero_previous():
    """Test that _calculate_category_changes handles zero previous count."""
    from src.trend.comparator import TrendComparator

    mock_repo = AsyncMock()
    comparator = TrendComparator(mock_repo)

    current = {"zk": 10}
    previous = {"zk": 0}

    rising, declining = comparator._calculate_category_changes(current, previous)

    # Should handle division by zero gracefully
    # When previous is 0, change should be represented as a large positive number
    # or handled specially
    assert len(rising) > 0 or len(declining) == 0
