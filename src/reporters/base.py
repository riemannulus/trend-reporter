"""Base reporter abstract class."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProReport:
    """Pro analysis report data structure."""

    trend_analysis: dict
    insights: list[dict]
    must_read_details: list[dict]
    weekly_outlook: dict
    action_items: list[dict]
    executive_summary_ko: str


@dataclass
class MustReadItem:
    """Must-read item data structure."""

    title: str
    link: str
    category: str
    importance_score: int
    flash_summary: str
    keywords: list[str]


class BaseReporter(ABC):
    """Abstract base class for all reporters."""

    @abstractmethod
    async def send_main_report(self, report: ProReport) -> bool:
        """Send main daily report.

        Args:
            report: ProReport object containing analysis results

        Returns:
            True if sent successfully, False otherwise
        """
        pass

    @abstractmethod
    async def send_must_read_links(self, items: list[MustReadItem]) -> bool:
        """Send must-read links.

        Args:
            items: List of MustReadItem objects

        Returns:
            True if sent successfully, False otherwise
        """
        pass
