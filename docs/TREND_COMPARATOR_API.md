# Trend Comparator API Documentation

## Overview

The Trend Comparator module provides functionality to analyze and compare blockchain technology trends over time. It consists of two main components:

1. **KeywordTracker** - Tracks keyword frequencies and identifies patterns
2. **TrendComparator** - Compares current trends with historical data

## Installation

```bash
# Install dependencies
pip install -e ".[dev]"
```

## Quick Start

```python
from src.database.repository import Repository
from src.trend.comparator import TrendComparator
import aiosqlite

# Initialize database connection
async with aiosqlite.connect("data/trends.db") as db:
    repo = Repository(db)
    comparator = TrendComparator(repo)

    # Compare current results with 7 days of history
    comparison = await comparator.compare_with_history(
        current_results=flash_analysis_results,
        days=7
    )

    # Access results
    print(f"Rising categories: {len(comparison.rising_categories)}")
    print(f"New keywords: {comparison.new_keywords}")
```

## API Reference

### KeywordTracker

#### `extract_keywords(results: list[FlashAnalysisResult]) -> dict[str, int]`

Extracts and aggregates keyword frequencies from analysis results.

**Parameters:**
- `results`: List of FlashAnalysisResult objects with keywords attribute

**Returns:**
- Dictionary mapping keywords to their frequency counts

**Example:**
```python
from src.trend.keyword_tracker import KeywordTracker

tracker = KeywordTracker()
keyword_freq = tracker.extract_keywords(results)
# Output: {"zkVM": 5, "proof": 3, "rollup": 2}
```

#### `find_new_keywords(current: dict[str, int], historical: list[dict[str, int]]) -> list[str]`

Identifies keywords that appear in current data but not in historical data.

#### `find_persistent_keywords(current: dict[str, int], historical: list[dict[str, int]], min_occurrences: int = 3) -> list[str]`

Identifies keywords that appear consistently across time periods.

### TrendComparator

#### `async compare_with_history(current_results: list[FlashAnalysisResult], days: int = 7) -> TrendComparison`

Compares current trend data with historical patterns.

**Returns:**
- TrendComparison object containing rising/declining categories and keyword changes

## Data Models

### CategoryChange

```python
@dataclass
class CategoryChange:
    category: str           # Category name
    current_count: int      # Current period count
    previous_count: int     # Previous period count
    change_percent: float   # Percentage change
```

### TrendComparison

```python
@dataclass
class TrendComparison:
    rising_categories: list[CategoryChange]
    declining_categories: list[CategoryChange]
    new_keywords: list[str]
    disappeared_keywords: list[str]
    persistent_keywords: list[str]
```

## Testing

```bash
# Run all trend tests
python -m pytest tests/test_trend/ -v

# Run with coverage
python -m pytest tests/test_trend/ --cov=src/trend --cov-report=html
```
