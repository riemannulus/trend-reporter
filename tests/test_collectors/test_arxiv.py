"""Tests for arXiv collector."""
import pytest
import respx
from httpx import Response
from datetime import datetime
from src.collectors.arxiv import ArxivCollector, ArxivFeedConfig
from src.collectors.base import CollectedItem


class TestArxivCollector:
    """Test ArxivCollector."""

    def test_get_source_name(self):
        """Test that ArxivCollector returns correct source name."""
        collector = ArxivCollector(feeds=[])
        assert collector.get_source_name() == "arxiv"

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_single_arxiv_feed(self):
        """Test collecting from a single arXiv RSS feed."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <channel>
    <title>cs.AI updates on arXiv.org</title>
    <link>http://arxiv.org/</link>
    <description>Computer Science - Artificial Intelligence updates</description>
    <item>
      <title>Large Language Models for Code Generation</title>
      <link>http://arxiv.org/abs/2401.12345</link>
      <description>This paper presents a comprehensive study of large language models (LLMs) for automated code generation. We evaluate several state-of-the-art models across multiple programming languages and tasks.</description>
      <guid>http://arxiv.org/abs/2401.12345</guid>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
      <arxiv:primary_category>cs.AI</arxiv:primary_category>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 1
        assert items[0].source == "arxiv"
        assert items[0].source_id == "2401.12345"
        assert items[0].title == "Large Language Models for Code Generation"
        assert items[0].url == "http://arxiv.org/abs/2401.12345"
        assert "large language models" in items[0].content.lower()
        assert items[0].published_at is not None

    @pytest.mark.asyncio
    @respx.mock
    async def test_extract_arxiv_id_from_url(self):
        """Test that arXiv ID is correctly extracted from URL."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Test Paper</title>
      <link>http://arxiv.org/abs/2401.12345v2</link>
      <guid>http://arxiv.org/abs/2401.12345v2</guid>
      <description>Test abstract</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 1
        assert items[0].source_id == "2401.12345"  # Version suffix removed

    @pytest.mark.asyncio
    @respx.mock
    async def test_filter_by_keywords(self):
        """Test keyword filtering on title and content."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Deep Learning for Image Recognition</title>
      <link>http://arxiv.org/abs/2401.00001</link>
      <guid>http://arxiv.org/abs/2401.00001</guid>
      <description>A study on deep learning techniques for image recognition tasks.</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Quantum Computing Algorithms</title>
      <link>http://arxiv.org/abs/2401.00002</link>
      <guid>http://arxiv.org/abs/2401.00002</guid>
      <description>Novel algorithms for quantum computers.</description>
      <pubDate>Mon, 15 Jan 2024 11:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Neural Networks for Natural Language Processing</title>
      <link>http://arxiv.org/abs/2401.00003</link>
      <guid>http://arxiv.org/abs/2401.00003</guid>
      <description>Deep learning approaches for NLP tasks.</description>
      <pubDate>Mon, 15 Jan 2024 12:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [
            ArxivFeedConfig(
                url="http://export.arxiv.org/rss/cs.AI",
                name="AI",
                keywords=["deep learning", "neural networks"]
            )
        ]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        # Should only return items with keywords
        assert len(items) == 2
        titles = {item.title for item in items}
        assert "Deep Learning for Image Recognition" in titles
        assert "Neural Networks for Natural Language Processing" in titles
        assert "Quantum Computing Algorithms" not in titles

    @pytest.mark.asyncio
    @respx.mock
    async def test_no_keyword_filtering_when_none(self):
        """Test that all items are returned when keywords is None."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Paper 1</title>
      <link>http://arxiv.org/abs/2401.00001</link>
      <guid>http://arxiv.org/abs/2401.00001</guid>
      <description>Abstract 1</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Paper 2</title>
      <link>http://arxiv.org/abs/2401.00002</link>
      <guid>http://arxiv.org/abs/2401.00002</guid>
      <description>Abstract 2</description>
      <pubDate>Mon, 15 Jan 2024 11:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        # All items should be returned
        assert len(items) == 2

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_multiple_feeds(self):
        """Test collecting from multiple arXiv feeds concurrently."""
        ai_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>AI Paper</title>
      <link>http://arxiv.org/abs/2401.00001</link>
      <guid>http://arxiv.org/abs/2401.00001</guid>
      <description>AI abstract</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        crypto_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Crypto Paper</title>
      <link>http://arxiv.org/abs/2401.00002</link>
      <guid>http://arxiv.org/abs/2401.00002</guid>
      <description>Cryptography abstract</description>
      <pubDate>Mon, 15 Jan 2024 11:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=ai_rss)
        )
        respx.get("http://export.arxiv.org/rss/cs.CR").mock(
            return_value=Response(200, text=crypto_rss)
        )

        feeds = [
            ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI"),
            ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.CR", name="Crypto"),
        ]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 2
        titles = {item.title for item in items}
        assert "AI Paper" in titles
        assert "Crypto Paper" in titles

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_empty_feed(self):
        """Test collecting from an empty arXiv feed."""
        empty_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Empty Feed</title>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=empty_rss)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 0

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_handles_network_error(self):
        """Test that network errors are handled gracefully."""
        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(500)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        # Should return empty list instead of crashing
        assert items == []

    @pytest.mark.asyncio
    @respx.mock
    async def test_collect_handles_invalid_xml(self):
        """Test that invalid XML is handled gracefully."""
        invalid_xml = "This is not valid XML"

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=invalid_xml)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        # Should return empty list instead of crashing
        assert items == []

    @pytest.mark.asyncio
    @respx.mock
    async def test_keyword_matching_case_insensitive(self):
        """Test that keyword matching is case-insensitive."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>BLOCKCHAIN Technology</title>
      <link>http://arxiv.org/abs/2401.00001</link>
      <guid>http://arxiv.org/abs/2401.00001</guid>
      <description>Study on blockchain</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Machine Learning</title>
      <link>http://arxiv.org/abs/2401.00002</link>
      <guid>http://arxiv.org/abs/2401.00002</guid>
      <description>ML techniques</description>
      <pubDate>Mon, 15 Jan 2024 11:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [
            ArxivFeedConfig(
                url="http://export.arxiv.org/rss/cs.AI",
                name="AI",
                keywords=["blockchain"]  # lowercase keyword
            )
        ]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 1
        assert items[0].title == "BLOCKCHAIN Technology"

    @pytest.mark.asyncio
    @respx.mock
    async def test_multiple_items_from_single_feed(self):
        """Test collecting multiple items from a single arXiv feed."""
        arxiv_rss = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <title>Paper 1</title>
      <link>http://arxiv.org/abs/2401.00001</link>
      <guid>http://arxiv.org/abs/2401.00001</guid>
      <description>Abstract 1</description>
      <pubDate>Mon, 15 Jan 2024 10:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Paper 2</title>
      <link>http://arxiv.org/abs/2401.00002</link>
      <guid>http://arxiv.org/abs/2401.00002</guid>
      <description>Abstract 2</description>
      <pubDate>Mon, 15 Jan 2024 11:30:00 GMT</pubDate>
    </item>
    <item>
      <title>Paper 3</title>
      <link>http://arxiv.org/abs/2401.00003</link>
      <guid>http://arxiv.org/abs/2401.00003</guid>
      <description>Abstract 3</description>
      <pubDate>Mon, 15 Jan 2024 12:30:00 GMT</pubDate>
    </item>
  </channel>
</rss>"""

        respx.get("http://export.arxiv.org/rss/cs.AI").mock(
            return_value=Response(200, text=arxiv_rss)
        )

        feeds = [ArxivFeedConfig(url="http://export.arxiv.org/rss/cs.AI", name="AI")]
        collector = ArxivCollector(feeds=feeds)
        items = await collector.collect()

        assert len(items) == 3
        ids = [item.source_id for item in items]
        assert "2401.00001" in ids
        assert "2401.00002" in ids
        assert "2401.00003" in ids
