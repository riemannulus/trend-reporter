"""Tests for RSS collector."""
import pytest
import respx
from httpx import Response
from datetime import datetime
from src.collectors.rss import RSSCollector, FeedConfig
from src.collectors.base import CollectedItem


class TestRSSCollector:
    """Test RSSCollector."""

    def test_get_source_name(self):
        """Test that RSSCollector returns correct source name."""
        collector = RSSCollector(feeds=[])
        assert collector.get_source_name() == "rss"

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_single_rss_feed(self):
        """Test collecting from a single RSS feed."""
        rss_content = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Blog</title>
    <link>https://example.com</link>
    <description>Test blog description</description>
    <item>
      <title>First Post</title>
      <link>https://example.com/post1</link>
      <description>Content of first post</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
      <guid>post-1</guid>
    </item>
  </channel>
</rss>"""

        respx.get("https://example.com/feed.xml").mock(
            return_value=Response(200, text=rss_content)
        )

        feeds = [FeedConfig(url="https://example.com/feed.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 1
        assert items[0].source == "blog"
        assert items[0].title == "First Post"
        assert items[0].url == "https://example.com/post1"
        assert items[0].source_id == "post-1"
        assert items[0].content == "Content of first post"
        assert items[0].published_at is not None

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_atom_feed(self):
        """Test collecting from an Atom feed."""
        atom_content = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test Atom Feed</title>
  <link href="https://example.com"/>
  <entry>
    <title>Atom Entry</title>
    <link href="https://example.com/entry1"/>
    <id>entry-1</id>
    <summary>Atom entry content</summary>
    <published>2024-01-15T10:30:00Z</published>
  </entry>
</feed>"""

        respx.get("https://example.com/atom.xml").mock(
            return_value=Response(200, text=atom_content)
        )

        feeds = [FeedConfig(url="https://example.com/atom.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 1
        assert items[0].source == "blog"
        assert items[0].title == "Atom Entry"
        assert items[0].url == "https://example.com/entry1"
        assert items[0].source_id == "entry-1"
        assert items[0].content == "Atom entry content"

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_multiple_feeds(self):
        """Test collecting from multiple feeds concurrently."""
        rss_content = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>RSS Post</title>
      <link>https://example.com/rss-post</link>
      <guid>rss-1</guid>
    </item>
  </channel>
</rss>"""

        atom_content = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Atom Post</title>
    <link href="https://example.com/atom-post"/>
    <id>atom-1</id>
  </entry>
</feed>"""

        respx.get("https://example.com/feed1.xml").mock(
            return_value=Response(200, text=rss_content)
        )
        respx.get("https://example.com/feed2.xml").mock(
            return_value=Response(200, text=atom_content)
        )

        feeds = [
            FeedConfig(url="https://example.com/feed1.xml", source="blog1"),
            FeedConfig(url="https://example.com/feed2.xml", source="blog2"),
        ]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 2
        titles = {item.title for item in items}
        assert "RSS Post" in titles
        assert "Atom Post" in titles

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_empty_feed(self):
        """Test collecting from an empty feed."""
        empty_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Empty Feed</title>
  </channel>
</rss>"""

        respx.get("https://example.com/empty.xml").mock(
            return_value=Response(200, text=empty_rss)
        )

        feeds = [FeedConfig(url="https://example.com/empty.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 0

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_handles_network_error(self):
        """Test that network errors are handled gracefully."""
        respx.get("https://example.com/error.xml").mock(
            return_value=Response(500)
        )

        feeds = [FeedConfig(url="https://example.com/error.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        # Should return empty list instead of crashing
        assert items == []

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_handles_invalid_url(self):
        """Test that invalid URLs are handled gracefully."""
        feeds = [FeedConfig(url="not-a-valid-url", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        # Should return empty list instead of crashing
        assert items == []

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_handles_malformed_xml(self):
        """Test that malformed XML is handled gracefully."""
        malformed_xml = "This is not valid XML"

        respx.get("https://example.com/malformed.xml").mock(
            return_value=Response(200, text=malformed_xml)
        )

        feeds = [FeedConfig(url="https://example.com/malformed.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        # Should return empty list instead of crashing
        assert items == []

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_multiple_items_from_single_feed(self):
        """Test collecting multiple items from a single feed."""
        rss_content = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Post 1</title>
      <link>https://example.com/post1</link>
      <guid>post-1</guid>
    </item>
    <item>
      <title>Post 2</title>
      <link>https://example.com/post2</link>
      <guid>post-2</guid>
    </item>
    <item>
      <title>Post 3</title>
      <link>https://example.com/post3</link>
      <guid>post-3</guid>
    </item>
  </channel>
</rss>"""

        respx.get("https://example.com/feed.xml").mock(
            return_value=Response(200, text=rss_content)
        )

        feeds = [FeedConfig(url="https://example.com/feed.xml", source="blog")]
        collector = RSSCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 3
        titles = [item.title for item in items]
        assert "Post 1" in titles
        assert "Post 2" in titles
        assert "Post 3" in titles
