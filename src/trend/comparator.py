"""TrendComparator - Compares current trends with historical data."""

import json
from dataclasses import dataclass
from typing import Any

from src.trend.keyword_tracker import KeywordTracker


@dataclass
class CategoryChange:
    """Represents a change in category frequency."""
    category: str
    current_count: int
    previous_count: int
    change_percent: float


@dataclass
class TrendComparison:
    """Comprehensive comparison of current vs historical trends."""
    rising_categories: list[CategoryChange]
    declining_categories: list[CategoryChange]
    new_keywords: list[str]
    disappeared_keywords: list[str]
    persistent_keywords: list[str]


class TrendComparator:
    """Compares current trend data with historical patterns."""

    def __init__(self, repository: Any):
        """
        Initialize TrendComparator.

        Args:
            repository: Repository instance for accessing historical data
        """
        self.repository = repository
        self.keyword_tracker = KeywordTracker()

    async def compare_with_history(
        self,
        current_results: list[Any],
        days: int = 7,
    ) -> TrendComparison:
        """
        Compare current results with historical trend data.

        Args:
            current_results: List of FlashAnalysisResult objects
            days: Number of days of history to compare against

        Returns:
            TrendComparison with rising/declining categories and keyword changes
        """
        # Extract current category counts
        current_categories = self._count_categories(current_results)

        # Extract current keywords
        current_keywords = self.keyword_tracker.extract_keywords(current_results)

        # Fetch historical data
        historical_snapshots = await self.repository.get_trend_history(days=days)

        if not historical_snapshots:
            # No historical data - all current data is "new"
            return TrendComparison(
                rising_categories=[],
                declining_categories=[],
                new_keywords=list(current_keywords.keys()),
                disappeared_keywords=[],
                persistent_keywords=[],
            )

        # Aggregate historical category counts
        historical_categories = self._aggregate_historical_categories(
            historical_snapshots
        )

        # Calculate category changes
        rising, declining = self._calculate_category_changes(
            current_categories,
            historical_categories,
        )

        # Extract historical keywords
        historical_keywords = self._extract_historical_keywords(historical_snapshots)

        # Find new keywords
        new_keywords = self.keyword_tracker.find_new_keywords(
            current_keywords,
            historical_keywords,
        )

        # Find disappeared keywords
        disappeared_keywords = self._find_disappeared_keywords(
            current_keywords,
            historical_keywords,
        )

        # Find persistent keywords
        persistent_keywords = self.keyword_tracker.find_persistent_keywords(
            current_keywords,
            historical_keywords,
            min_occurrences=3,
        )

        return TrendComparison(
            rising_categories=rising,
            declining_categories=declining,
            new_keywords=new_keywords,
            disappeared_keywords=disappeared_keywords,
            persistent_keywords=persistent_keywords,
        )

    def _count_categories(self, results: list[Any]) -> dict[str, int]:
        """Count occurrences of each category in results."""
        category_counts: dict[str, int] = {}

        for result in results:
            # Handle both dict and object access
            if isinstance(result, dict):
                category = result.get('category')
            else:
                category = getattr(result, 'category', None)

            if category:
                category_counts[category] = category_counts.get(category, 0) + 1

        return category_counts

    def _aggregate_historical_categories(
        self,
        snapshots: list[dict[str, Any]],
    ) -> dict[str, int]:
        """
        Aggregate historical category counts from snapshots.

        Computes average counts across all historical snapshots.
        """
        if not snapshots:
            return {}

        # Accumulate counts across all snapshots
        category_totals: dict[str, int] = {}
        category_appearance_count: dict[str, int] = {}

        for snapshot in snapshots:
            category_counts = snapshot.get("category_counts", {})

            # Handle JSON string or dict
            if isinstance(category_counts, str):
                category_counts = json.loads(category_counts)

            for category, count in category_counts.items():
                category_totals[category] = category_totals.get(category, 0) + count
                category_appearance_count[category] = (
                    category_appearance_count.get(category, 0) + 1
                )

        # Calculate averages
        historical_averages = {}
        for category, total in category_totals.items():
            appearances = category_appearance_count[category]
            historical_averages[category] = int(total / appearances)

        return historical_averages

    def _calculate_category_changes(
        self,
        current: dict[str, int],
        previous: dict[str, int],
    ) -> tuple[list[CategoryChange], list[CategoryChange]]:
        """
        Calculate rising and declining categories.

        Args:
            current: Current category counts
            previous: Previous/historical category counts

        Returns:
            Tuple of (rising_categories, declining_categories)
        """
        rising: list[CategoryChange] = []
        declining: list[CategoryChange] = []

        # Get all unique categories
        all_categories = set(current.keys()) | set(previous.keys())

        for category in all_categories:
            current_count = current.get(category, 0)
            previous_count = previous.get(category, 0)

            # Calculate percentage change
            if previous_count == 0:
                if current_count > 0:
                    # New category appearing
                    change_percent = 100.0
                else:
                    continue
            else:
                change_percent = (
                    (current_count - previous_count) / previous_count * 100
                )

            change = CategoryChange(
                category=category,
                current_count=current_count,
                previous_count=previous_count,
                change_percent=round(change_percent, 1),
            )

            if change_percent > 0:
                rising.append(change)
            elif change_percent < 0:
                declining.append(change)

        # Sort by absolute percentage change
        rising.sort(key=lambda x: abs(x.change_percent), reverse=True)
        declining.sort(key=lambda x: abs(x.change_percent), reverse=True)

        return rising, declining

    def _extract_historical_keywords(
        self,
        snapshots: list[dict[str, Any]],
    ) -> list[dict[str, int]]:
        """Extract keyword frequencies from historical snapshots."""
        historical_keywords = []

        for snapshot in snapshots:
            keyword_freq = snapshot.get("keyword_frequencies", {})

            # Handle JSON string or dict
            if isinstance(keyword_freq, str):
                keyword_freq = json.loads(keyword_freq)

            if keyword_freq:
                historical_keywords.append(keyword_freq)

        return historical_keywords

    def _find_disappeared_keywords(
        self,
        current: dict[str, int],
        historical: list[dict[str, int]],
    ) -> list[str]:
        """
        Find keywords that appeared in historical data but not in current.

        Args:
            current: Current keyword frequencies
            historical: List of historical keyword frequency dicts

        Returns:
            List of disappeared keywords
        """
        if not historical:
            return []

        # Collect all historical keywords
        historical_keywords = set()
        for hist_dict in historical:
            historical_keywords.update(hist_dict.keys())

        # Find keywords in historical but not in current
        current_keywords = set(current.keys())
        disappeared = list(historical_keywords - current_keywords)

        return disappeared
