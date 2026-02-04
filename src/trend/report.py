"""Trend report data models."""
from dataclasses import dataclass
from datetime import datetime


@dataclass
class TrendAnalysis:
    """Trend analysis data."""

    rising_categories: list[dict[str, str]]
    declining_categories: list[dict[str, str]]
    new_keywords: list[str]
    persistent_topics: list[str]


@dataclass
class Insight:
    """Analysis insight."""

    title: str
    description: str
    importance: str
    action_item: str


@dataclass
class WeeklyOutlook:
    """Weekly outlook data."""

    emerging_topics: list[str]
    recommended_learning: list[str]


@dataclass
class MustReadItem:
    """Must-read item."""

    title: str
    url: str
    category: str
    importance_score: int
    flash_summary: str
    published_at: datetime
    reading_time: str | None = None
    why_read: str | None = None


@dataclass
class ProReport:
    """Professional trend report."""

    trend_analysis: TrendAnalysis
    insights: list[Insight]
    must_read_details: list[MustReadItem]
    weekly_outlook: WeeklyOutlook
    action_items: list[str]
    executive_summary_ko: str
