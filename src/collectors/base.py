"""Base collector interfaces."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class CollectedItem:
    """Collected data item from any source."""

    source: str  # e.g., "github", "rss"
    source_id: str  # unique identifier within source
    url: str
    title: str
    content: str | None
    published_at: datetime | None
    raw_data: dict[str, Any] | None = None


class BaseCollector(ABC):
    """Abstract base class for all collectors."""

    @abstractmethod
    async def collect(self) -> list[CollectedItem]:
        """Collect items from the source."""
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        """Return the source name identifier."""
        pass
