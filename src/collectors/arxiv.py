"""arXiv RSS/API collector."""
import re
import asyncio
import logging
import feedparser
import httpx
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any

from src.collectors.base import BaseCollector, CollectedItem


logger = logging.getLogger(__name__)


@dataclass
class ArxivFeedConfig:
    """Configuration for an arXiv RSS feed."""

    url: str
    name: str
    keywords: list[str] | None = None


class ArxivCollector(BaseCollector):
    """Collector for arXiv papers via RSS feeds."""

    def __init__(self, feeds: list[ArxivFeedConfig]):
        """Initialize arXiv collector.

        Args:
            feeds: List of arXiv feed configurations
        """
        self.feeds = feeds

    def get_source_name(self) -> str:
        """Return the source name identifier."""
        return "arxiv"

    async def collect(self) -> list[CollectedItem]:
        """Collect items from all configured arXiv feeds.

        Returns:
            List of collected items from all feeds
        """
        # Collect from all feeds concurrently
        tasks = [self._fetch_feed(feed) for feed in self.feeds]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten results and filter out errors
        items: list[CollectedItem] = []
        for result in results:
            if isinstance(result, list):
                items.extend(result)

        return items

    async def _fetch_feed(self, feed: ArxivFeedConfig) -> list[CollectedItem]:
        """Fetch and parse a single arXiv RSS feed.

        Args:
            feed: Feed configuration

        Returns:
            List of collected items from the feed
        """
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(feed.url)

                if response.status_code != 200:
                    logger.error(f"Failed to fetch {feed.url}: HTTP {response.status_code}")
                    return []

            # Parse RSS feed
            parsed = feedparser.parse(response.text)

            if parsed.bozo and not parsed.entries:
                logger.error(f"Malformed feed for {feed.name}")
                return []

            # Extract items
            items: list[CollectedItem] = []
            for entry in parsed.entries:
                # Convert entry to dict to avoid attribute access issues
                entry_dict = dict(entry)
                item = self._parse_entry(entry_dict)
                if item:
                    items.append(item)

            # Apply keyword filtering if configured
            if feed.keywords:
                items = self._filter_by_keywords(items, feed.keywords)

            return items

        except Exception as e:
            logger.error(f"Error fetching feed {feed.url}: {e}")
            return []

    def _parse_entry(self, entry: dict[str, Any]) -> CollectedItem | None:
        """Parse a single RSS entry into a CollectedItem.

        Args:
            entry: feedparser entry dictionary

        Returns:
            CollectedItem or None if parsing fails
        """
        try:
            # Extract arXiv ID from URL (format: http://arxiv.org/abs/2401.12345v2)
            url = entry.get("link", "")
            arxiv_id = self._extract_arxiv_id(url)

            if not arxiv_id:
                logger.warning("Skipping entry with invalid arXiv ID")
                return None

            # Get title and content
            title = entry.get("title", "").strip()
            content = entry.get("description", "").strip()
            if not content:
                content = entry.get("summary", "").strip()

            if not title or not url:
                logger.warning("Skipping entry with missing required fields")
                return None

            # Parse published date
            published_at = datetime.now()
            if "published_parsed" in entry and entry["published_parsed"]:
                try:
                    published_at = datetime(*entry["published_parsed"][:6])
                except Exception:
                    pass
            elif "published" in entry:
                try:
                    published_at = parsedate_to_datetime(entry["published"])
                except Exception:
                    pass

            # Get primary category
            primary_category = None
            if "arxiv_primary_category" in entry:
                cat = entry["arxiv_primary_category"]
                if isinstance(cat, dict):
                    primary_category = cat.get("term")

            return CollectedItem(
                source="arxiv",
                source_id=arxiv_id,
                url=url,
                title=title,
                content=content,
                published_at=published_at,
                raw_data={
                    "primary_category": primary_category,
                }
            )

        except Exception as e:
            logger.error(f"Error parsing entry: {e}")
            return None

    def _extract_arxiv_id(self, url: str) -> str | None:
        """Extract arXiv ID from URL.

        Args:
            url: arXiv paper URL

        Returns:
            arXiv ID without version suffix, or None if not found
        """
        # Match patterns like: 2401.12345v2 or 2401.12345
        match = re.search(r"(\d{4}\.\d{4,5})", url)
        if match:
            return match.group(1)
        return None

    def _filter_by_keywords(
        self,
        items: list[CollectedItem],
        keywords: list[str],
    ) -> list[CollectedItem]:
        """Filter items by keywords in title or content.

        Args:
            items: List of collected items
            keywords: List of keywords to filter by

        Returns:
            Filtered list of items containing at least one keyword
        """
        filtered: list[CollectedItem] = []

        # Convert keywords to lowercase for case-insensitive matching
        keywords_lower = [kw.lower() for kw in keywords]

        for item in items:
            # Combine title and content for searching
            text = f"{item.title} {item.content}".lower()

            # Check if any keyword appears in the text
            if any(keyword in text for keyword in keywords_lower):
                filtered.append(item)

        return filtered
