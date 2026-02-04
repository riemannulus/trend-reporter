"""KeywordTracker - Tracks and analyzes keyword frequencies across trend data."""

from collections import Counter
from typing import Any


class KeywordTracker:
    """Tracks keyword frequencies and identifies trends in keyword usage."""

    def extract_keywords(self, results: list[Any]) -> dict[str, int]:
        """
        Extract and aggregate keyword frequencies from analysis results.

        Args:
            results: List of FlashAnalysisResult objects with keywords attribute

        Returns:
            Dictionary mapping keywords to their frequency counts
        """
        if not results:
            return {}

        keyword_counter = Counter()

        for result in results:
            # Handle both dict and object access
            if isinstance(result, dict):
                keywords = result.get('keywords', [])
            else:
                keywords = getattr(result, 'keywords', []) or []

            for keyword in keywords:
                keyword_counter[keyword] += 1

        return dict(keyword_counter)

    def find_new_keywords(
        self,
        current: dict[str, int],
        historical: list[dict[str, int]],
    ) -> list[str]:
        """
        Find keywords that appear in current data but not in historical data.

        Args:
            current: Current keyword frequencies
            historical: List of historical keyword frequency dicts

        Returns:
            List of new keywords
        """
        if not current:
            return []

        if not historical:
            return list(current.keys())

        # Collect all historical keywords
        historical_keywords = set()
        for hist_dict in historical:
            historical_keywords.update(hist_dict.keys())

        # Find keywords in current but not in any historical data
        new_keywords = [
            keyword for keyword in current.keys()
            if keyword not in historical_keywords
        ]

        return new_keywords

    def find_persistent_keywords(
        self,
        current: dict[str, int],
        historical: list[dict[str, int]],
        min_occurrences: int = 3,
    ) -> list[str]:
        """
        Find keywords that appear consistently across time periods.

        Args:
            current: Current keyword frequencies
            historical: List of historical keyword frequency dicts
            min_occurrences: Minimum number of periods keyword must appear in
                           (including current)

        Returns:
            List of persistent keywords
        """
        if not current or not historical:
            return []

        # Count how many periods each keyword appears in
        keyword_occurrence_count = Counter()

        # Count current period
        for keyword in current.keys():
            keyword_occurrence_count[keyword] += 1

        # Count historical periods
        for hist_dict in historical:
            for keyword in hist_dict.keys():
                keyword_occurrence_count[keyword] += 1

        # Find keywords that appear in at least min_occurrences periods
        # and are in current data
        persistent = [
            keyword for keyword in current.keys()
            if keyword_occurrence_count[keyword] >= min_occurrences
        ]

        return persistent
