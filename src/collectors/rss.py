"""RSS/Atom feed collector."""
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
import feedparser
import httpx
from src.collectors.base import BaseCollector, CollectedItem


logger = logging.getLogger(__name__)


@dataclass
class FeedConfig:
    """Configuration for a single RSS/Atom feed."""
    url: str
    source: str


class RSSCollector(BaseCollector):
    """Collector for RSS/Atom feeds."""

    def __init__(self, feeds: list[FeedConfig]):
        self.feeds = feeds

    def get_source_name(self) -> str:
        """Get the source name."""
        return "rss"

    async def collect(self) -> list[CollectedItem]:
        """Collect items from all configured feeds."""
        tasks = [self._fetch_feed(feed) for feed in self.feeds]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        items = []
        for result in results:
            if isinstance(result, list):
                items.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Error collecting feed: {result}")

        return items

    async def _fetch_feed(self, feed: FeedConfig) -> list[CollectedItem]:
        """Fetch and parse a single feed."""
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(feed.url)

                if response.status_code != 200:
                    logger.error(f"Failed to fetch {feed.url}: HTTP {response.status_code}")
                    return []

                return self._parse_feed(response.text, feed.source)
        except Exception as e:
            logger.error(f"Error fetching feed {feed.url}: {e}")
            return []

    def _parse_feed(self, content: str, source: str) -> list[CollectedItem]:
        """Parse RSS/Atom feed content."""
        try:
            parsed = feedparser.parse(content)

            if parsed.bozo and not parsed.entries:
                logger.error(f"Malformed feed for source {source}")
                return []

            items = []
            for entry in parsed.entries:
                item = self._parse_entry(entry, source)
                if item:
                    items.append(item)

            return items
        except Exception as e:
            logger.error(f"Error parsing feed for {source}: {e}")
            return []

    def _parse_entry(self, entry, source: str) -> CollectedItem | None:
        """Parse a single feed entry."""
        try:
            # Get ID (guid for RSS, id for Atom)
            source_id = entry.get("id") or entry.get("guid", "")

            # Get URL (link)
            url = entry.get("link", "")

            # Get title
            title = entry.get("title", "")

            # Get content (try multiple fields)
            content = None
            if hasattr(entry, "content") and entry.content:
                content = entry.content[0].get("value", "")
            elif hasattr(entry, "summary"):
                content = entry.summary
            elif hasattr(entry, "description"):
                content = entry.description

            # Get published date
            published_at = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published_at = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                published_at = datetime(*entry.updated_parsed[:6])

            if not source_id or not url or not title:
                logger.warning(f"Skipping entry with missing required fields")
                return None

            return CollectedItem(
                source=source,
                source_id=source_id,
                url=url,
                title=title,
                content=content,
                published_at=published_at
            )
        except Exception as e:
            logger.error(f"Error parsing entry: {e}")
            return None
