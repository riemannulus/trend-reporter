"""Tests for base collector."""
import pytest
from datetime import datetime
from src.collectors.base import BaseCollector, CollectedItem


class TestCollectedItem:
    """Test CollectedItem dataclass."""

    def test_create_collected_item_with_all_fields(self):
        """Test creating CollectedItem with all fields."""
        item = CollectedItem(
            source="arxiv",
            source_id="2401.12345",
            url="https://arxiv.org/abs/2401.12345",
            title="Test Paper",
            content="This is a test paper about AI.",
            published_at=datetime(2024, 1, 15, 10, 30, 0)
        )

        assert item.source == "arxiv"
        assert item.source_id == "2401.12345"
        assert item.url == "https://arxiv.org/abs/2401.12345"
        assert item.title == "Test Paper"
        assert item.content == "This is a test paper about AI."
        assert item.published_at == datetime(2024, 1, 15, 10, 30, 0)

    def test_create_collected_item_with_optional_none(self):
        """Test creating CollectedItem with optional fields as None."""
        item = CollectedItem(
            source="blog",
            source_id="blog-123",
            url="https://example.com/blog/123",
            title="Blog Post",
            content=None,
            published_at=None
        )

        assert item.source == "blog"
        assert item.source_id == "blog-123"
        assert item.url == "https://example.com/blog/123"
        assert item.title == "Blog Post"
        assert item.content is None
        assert item.published_at is None


class TestBaseCollector:
    """Test BaseCollector ABC."""

    def test_cannot_instantiate_base_collector(self):
        """Test that BaseCollector cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseCollector()

    def test_subclass_must_implement_collect(self):
        """Test that subclass must implement collect method."""
        class IncompleteCollector(BaseCollector):
            def get_source_name(self) -> str:
                return "test"

        with pytest.raises(TypeError):
            IncompleteCollector()

    def test_subclass_must_implement_get_source_name(self):
        """Test that subclass must implement get_source_name method."""
        class IncompleteCollector(BaseCollector):
            async def collect(self):
                return []

        with pytest.raises(TypeError):
            IncompleteCollector()

    def test_valid_subclass_can_be_instantiated(self):
        """Test that valid subclass can be instantiated."""
        class ValidCollector(BaseCollector):
            async def collect(self):
                return []

            def get_source_name(self) -> str:
                return "test"

        collector = ValidCollector()
        assert collector.get_source_name() == "test"
