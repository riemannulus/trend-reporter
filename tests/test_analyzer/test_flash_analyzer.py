"""Tests for FlashAnalyzer."""

import pytest
from unittest.mock import AsyncMock, Mock
from datetime import datetime
from src.analyzer.flash_analyzer import FlashAnalyzer, FlashAnalysisResult
from src.collectors.base import CollectedItem


@pytest.fixture
def mock_gemini_client():
    """Mock GeminiClient."""
    client = Mock()
    client.generate = AsyncMock()
    return client


@pytest.fixture
def sample_item():
    """Sample CollectedItem for testing."""
    return CollectedItem(
        source="test",
        source_id="test-1",
        url="https://example.com/article",
        title="Test Article",
        content="This is a test article about blockchain consensus.",
        published_at=datetime(2024, 1, 1, 12, 0, 0)
    )


@pytest.fixture
def sample_items():
    """Multiple sample CollectedItems."""
    return [
        CollectedItem(
            source="test",
            source_id=f"test-{i}",
            url=f"https://example.com/article-{i}",
            title=f"Test Article {i}",
            content=f"Content {i}",
            published_at=datetime(2024, 1, 1, 12, 0, 0)
        )
        for i in range(3)
    ]


class TestFlashAnalysisResult:
    """Test FlashAnalysisResult dataclass."""

    def test_create_result(self):
        """Should create FlashAnalysisResult with all fields."""
        result = FlashAnalysisResult(
            category="consensus",
            importance_score=85,
            keywords=["blockchain", "consensus"],
            flash_summary="A summary",
            is_must_read=True,
            confidence=0.9
        )

        assert result.category == "consensus"
        assert result.importance_score == 85
        assert result.keywords == ["blockchain", "consensus"]
        assert result.flash_summary == "A summary"
        assert result.is_must_read is True
        assert result.confidence == 0.9


class TestFlashAnalyzerInit:
    """Test FlashAnalyzer initialization."""

    def test_init_with_default_concurrency(self, mock_gemini_client):
        """Should initialize with default concurrency."""
        analyzer = FlashAnalyzer(client=mock_gemini_client)

        assert analyzer.client == mock_gemini_client
        assert analyzer.semaphore._value == 5

    def test_init_with_custom_concurrency(self, mock_gemini_client):
        """Should initialize with custom concurrency."""
        analyzer = FlashAnalyzer(client=mock_gemini_client, concurrency=10)

        assert analyzer.client == mock_gemini_client
        assert analyzer.semaphore._value == 10


class TestFlashAnalyzerAnalyzeSingle:
    """Test FlashAnalyzer._analyze_single method."""

    @pytest.mark.asyncio
    async def test_analyze_single_success(self, mock_gemini_client, sample_item):
        """Should analyze single item successfully."""
        mock_gemini_client.generate.return_value = '''{
            "category": "consensus",
            "importance_score": 85,
            "keywords": ["blockchain", "consensus", "proof-of-stake"],
            "flash_summary": "Article about consensus mechanisms",
            "is_must_read": true,
            "confidence": 0.9
        }'''

        analyzer = FlashAnalyzer(client=mock_gemini_client)
        result = await analyzer._analyze_single(sample_item)

        assert isinstance(result, FlashAnalysisResult)
        assert result.category == "consensus"
        assert result.importance_score == 85
        assert result.keywords == ["blockchain", "consensus", "proof-of-stake"]
        assert result.flash_summary == "Article about consensus mechanisms"
        assert result.is_must_read is True
        assert result.confidence == 0.9
        mock_gemini_client.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_analyze_single_invalid_json(self, mock_gemini_client, sample_item):
        """Should raise error on invalid JSON response."""
        mock_gemini_client.generate.return_value = "invalid json"

        analyzer = FlashAnalyzer(client=mock_gemini_client)

        with pytest.raises(ValueError, match="Invalid JSON response"):
            await analyzer._analyze_single(sample_item)

    @pytest.mark.asyncio
    async def test_analyze_single_missing_fields(self, mock_gemini_client, sample_item):
        """Should raise error on missing required fields."""
        mock_gemini_client.generate.return_value = '''{
            "category": "consensus",
            "importance_score": 85
        }'''

        analyzer = FlashAnalyzer(client=mock_gemini_client)

        with pytest.raises(KeyError):
            await analyzer._analyze_single(sample_item)

    @pytest.mark.asyncio
    async def test_analyze_single_api_error(self, mock_gemini_client, sample_item):
        """Should propagate API errors."""
        mock_gemini_client.generate.side_effect = Exception("API rate limit exceeded")

        analyzer = FlashAnalyzer(client=mock_gemini_client)

        with pytest.raises(Exception, match="API rate limit exceeded"):
            await analyzer._analyze_single(sample_item)


class TestFlashAnalyzerAnalyzeItems:
    """Test FlashAnalyzer.analyze_items method."""

    @pytest.mark.asyncio
    async def test_analyze_items_success(self, mock_gemini_client, sample_items):
        """Should analyze multiple items in parallel."""
        mock_responses = [
            '''{
                "category": "consensus",
                "importance_score": 85,
                "keywords": ["test"],
                "flash_summary": "Summary 0",
                "is_must_read": true,
                "confidence": 0.9
            }''',
            '''{
                "category": "security",
                "importance_score": 90,
                "keywords": ["test"],
                "flash_summary": "Summary 1",
                "is_must_read": true,
                "confidence": 0.95
            }''',
            '''{
                "category": "scalability",
                "importance_score": 70,
                "keywords": ["test"],
                "flash_summary": "Summary 2",
                "is_must_read": false,
                "confidence": 0.8
            }'''
        ]
        mock_gemini_client.generate.side_effect = mock_responses

        analyzer = FlashAnalyzer(client=mock_gemini_client, concurrency=3)
        results = await analyzer.analyze_items(sample_items)

        assert len(results) == 3
        assert all(isinstance(r, FlashAnalysisResult) for r in results)
        assert results[0].category == "consensus"
        assert results[1].category == "security"
        assert results[2].category == "scalability"
        assert mock_gemini_client.generate.call_count == 3

    @pytest.mark.asyncio
    async def test_analyze_items_empty_list(self, mock_gemini_client):
        """Should handle empty item list."""
        analyzer = FlashAnalyzer(client=mock_gemini_client)
        results = await analyzer.analyze_items([])

        assert results == []
        mock_gemini_client.generate.assert_not_called()

    @pytest.mark.asyncio
    async def test_analyze_items_with_errors(self, mock_gemini_client, sample_items):
        """Should return exceptions for failed items."""
        mock_responses = [
            '''{
                "category": "consensus",
                "importance_score": 85,
                "keywords": ["test"],
                "flash_summary": "Summary",
                "is_must_read": true,
                "confidence": 0.9
            }''',
            Exception("API Error"),
            '''{
                "category": "scalability",
                "importance_score": 70,
                "keywords": ["test"],
                "flash_summary": "Summary",
                "is_must_read": false,
                "confidence": 0.8
            }'''
        ]
        mock_gemini_client.generate.side_effect = mock_responses

        analyzer = FlashAnalyzer(client=mock_gemini_client)
        results = await analyzer.analyze_items(sample_items)

        assert len(results) == 3
        assert isinstance(results[0], FlashAnalysisResult)
        assert isinstance(results[1], Exception)
        assert isinstance(results[2], FlashAnalysisResult)

    @pytest.mark.asyncio
    async def test_analyze_items_respects_concurrency(self, mock_gemini_client, sample_items):
        """Should respect concurrency limit via semaphore."""
        # Create analyzer with low concurrency
        analyzer = FlashAnalyzer(client=mock_gemini_client, concurrency=1)

        # Mock generate to track concurrent calls
        call_order = []

        async def track_call(prompt):
            call_order.append("start")
            await asyncio.sleep(0.01)  # Simulate work
            call_order.append("end")
            return '''{
                "category": "test",
                "importance_score": 50,
                "keywords": [],
                "flash_summary": "test",
                "is_must_read": false,
                "confidence": 0.5
            }'''

        mock_gemini_client.generate.side_effect = track_call

        # Import asyncio for the test
        import asyncio

        results = await analyzer.analyze_items(sample_items[:2])

        # With concurrency=1, should see start-end-start-end pattern
        assert call_order == ["start", "end", "start", "end"]
