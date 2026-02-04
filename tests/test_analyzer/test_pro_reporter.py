"""Tests for ProReporter - TDD approach."""

import pytest
from unittest.mock import AsyncMock, Mock
from datetime import datetime

# These imports will fail initially - that's expected in RED phase
from src.analyzer.pro_reporter import (
    TrendAnalysis,
    Insight,
    ProReport,
    MustReadAnalysis,
    ProReporter,
    extract_json_from_response,
)
from src.collectors.base import CollectedItem


class TestExtractJsonFromResponse:
    """Tests for extract_json_from_response helper function."""

    def test_extract_clean_json(self):
        """Test extraction of clean JSON without extra text."""
        response = '{"key": "value", "number": 42}'
        result = extract_json_from_response(response)
        assert result == '{"key": "value", "number": 42}'

    def test_extract_json_with_extra_text_after(self):
        """Test extraction when there's extra text after JSON."""
        response = '{"key": "value"}\n\nSome extra text here'
        result = extract_json_from_response(response)
        assert result == '{"key": "value"}'

    def test_extract_json_with_text_before(self):
        """Test extraction when there's text before JSON."""
        response = 'Here is the JSON:\n{"key": "value"}'
        result = extract_json_from_response(response)
        assert result == '{"key": "value"}'

    def test_extract_json_from_markdown_code_block(self):
        """Test extraction from markdown code block."""
        response = '```json\n{"key": "value"}\n```'
        result = extract_json_from_response(response)
        assert result == '{"key": "value"}'

    def test_extract_json_from_code_block_without_lang(self):
        """Test extraction from code block without language specifier."""
        response = '```\n{"key": "value"}\n```'
        result = extract_json_from_response(response)
        assert result == '{"key": "value"}'

    def test_extract_nested_json(self):
        """Test extraction of nested JSON objects."""
        response = '{"outer": {"inner": {"deep": "value"}}}'
        result = extract_json_from_response(response)
        assert result == '{"outer": {"inner": {"deep": "value"}}}'

    def test_extract_json_with_strings_containing_braces(self):
        """Test extraction when JSON contains strings with braces."""
        response = '{"code": "function() { return {}; }"}'
        result = extract_json_from_response(response)
        assert result == '{"code": "function() { return {}; }"}'

    def test_extract_json_with_escaped_quotes(self):
        """Test extraction when JSON contains escaped quotes."""
        response = r'{"text": "He said \"hello\""}'
        result = extract_json_from_response(response)
        assert result == r'{"text": "He said \"hello\""}'

    def test_no_json_raises_error(self):
        """Test that missing JSON raises ValueError."""
        response = "No JSON here at all"
        with pytest.raises(ValueError, match="No JSON object found"):
            extract_json_from_response(response)

    def test_unbalanced_braces_raises_error(self):
        """Test that unbalanced braces raise ValueError."""
        response = '{"key": "value"'
        with pytest.raises(ValueError, match="Unbalanced braces"):
            extract_json_from_response(response)


class TestTrendAnalysis:
    """Test TrendAnalysis dataclass."""

    def test_create_trend_analysis(self):
        """Test creating TrendAnalysis with all fields."""
        analysis = TrendAnalysis(
            rising_categories=[{"category": "zk", "change": "+40%"}],
            declining_categories=[],
            new_keywords=["zkVM"],
            persistent_topics=["data availability"],
        )

        assert len(analysis.rising_categories) == 1
        assert analysis.rising_categories[0]["category"] == "zk"
        assert len(analysis.new_keywords) == 1
        assert analysis.new_keywords[0] == "zkVM"


class TestInsight:
    """Test Insight dataclass."""

    def test_create_insight_with_action(self):
        """Test creating Insight with action item."""
        insight = Insight(
            title="zkVM 성능 경쟁",
            description="경쟁이 치열해짐",
            importance="high",
            action_item="벤치마크 비교",
        )

        assert insight.title == "zkVM 성능 경쟁"
        assert insight.importance == "high"
        assert insight.action_item == "벤치마크 비교"

    def test_create_insight_without_action(self):
        """Test creating Insight without action item."""
        insight = Insight(
            title="관찰 사항",
            description="단순 관찰",
            importance="medium",
            action_item=None,
        )

        assert insight.action_item is None


@pytest.fixture
def mock_gemini_client():
    """Mock GeminiClient for testing."""
    client = Mock()
    client.generate = AsyncMock()
    return client


@pytest.fixture
def sample_flash_results():
    """Sample Flash analysis results."""
    return [
        {
            "source": "arxiv",
            "title": "zkVM Performance Breakthrough",
            "category": "zk",
            "importance_score": 9,
            "keywords": ["zkVM", "proof generation"],
            "flash_summary": "zkVM 증명 생성 속도 10배 향상",
            "is_must_read": True,
            "confidence": 0.95,
        },
        {
            "source": "github",
            "title": "Parallel EVM Release",
            "category": "execution",
            "importance_score": 8,
            "keywords": ["parallel EVM", "performance"],
            "flash_summary": "병렬 EVM 구현 공개",
            "is_must_read": False,
            "confidence": 0.88,
        },
    ]


@pytest.fixture
def sample_trend_data():
    """Sample trend snapshot data."""
    return {
        "timestamp": "2024-01-15T10:00:00Z",
        "category_distribution": {"zk": 45, "execution": 30, "da": 25},
        "trending_keywords": ["zkVM", "parallel EVM", "data availability"],
    }


@pytest.fixture
def sample_collected_item():
    """Sample collected item."""
    return CollectedItem(
        source="arxiv",
        source_id="2401.12345",
        url="https://arxiv.org/abs/2401.12345",
        title="zkVM Performance Breakthrough",
        content="This paper presents a breakthrough in zkVM proof generation...",
        published_at=datetime(2024, 1, 15, 10, 30, 0),
    )


class TestProReporter:
    """Test ProReporter class."""

    @pytest.mark.asyncio
    async def test_generate_report_success(
        self, mock_gemini_client, sample_flash_results, sample_trend_data
    ):
        """Test successful Pro report generation."""
        # Mock Gemini response
        mock_response = """{
            "trend_analysis": {
                "rising_categories": [
                    {"category": "zk", "change": "+40%", "reason": "zkVM 경쟁 심화"}
                ],
                "declining_categories": [],
                "new_keywords": ["zkVM", "parallel EVM"],
                "persistent_topics": ["data availability"]
            },
            "insights": [
                {
                    "title": "zkVM 성능 경쟁 본격화",
                    "description": "RISC Zero, SP1 간 경쟁이 치열해짐",
                    "importance": "high",
                    "action_item": "zkVM 벤치마크 비교 필수"
                }
            ],
            "must_read_details": [
                {
                    "title": "zkVM Performance Breakthrough",
                    "why_important": "업계 표준을 바꿀 혁신",
                    "key_takeaways": ["10배 빠른 증명", "메모리 효율 개선"],
                    "action_recommendation": "즉시 검토"
                }
            ],
            "weekly_outlook": {
                "emerging_topics": ["parallel EVM"],
                "recommended_learning": ["zkVM 아키텍처"]
            },
            "action_items": [
                {
                    "priority": "high",
                    "task": "zkVM 벤치마크 비교",
                    "deadline": "이번 주"
                }
            ],
            "executive_summary_ko": "이번 주 ZK 분야 관심 급증..."
        }"""
        mock_gemini_client.generate.return_value = mock_response

        reporter = ProReporter(mock_gemini_client)
        report = await reporter.generate_report(sample_flash_results, sample_trend_data)

        # Assertions
        assert isinstance(report, ProReport)
        assert isinstance(report.trend_analysis, TrendAnalysis)
        assert len(report.trend_analysis.rising_categories) == 1
        assert report.trend_analysis.rising_categories[0]["category"] == "zk"
        assert len(report.insights) == 1
        assert isinstance(report.insights[0], Insight)
        assert report.insights[0].importance == "high"
        assert len(report.must_read_details) == 1
        assert report.executive_summary_ko.startswith("이번 주 ZK")

        # Verify Gemini was called
        mock_gemini_client.generate.assert_called_once()
        call_args = mock_gemini_client.generate.call_args
        assert call_args.kwargs["max_output_tokens"] == 8192

    @pytest.mark.asyncio
    async def test_generate_report_without_trend_data(
        self, mock_gemini_client, sample_flash_results
    ):
        """Test report generation when trend data is None."""
        mock_response = """{
            "trend_analysis": {
                "rising_categories": [],
                "declining_categories": [],
                "new_keywords": [],
                "persistent_topics": []
            },
            "insights": [],
            "must_read_details": [],
            "weekly_outlook": {"emerging_topics": [], "recommended_learning": []},
            "action_items": [],
            "executive_summary_ko": "트렌드 데이터 없음"
        }"""
        mock_gemini_client.generate.return_value = mock_response

        reporter = ProReporter(mock_gemini_client)
        report = await reporter.generate_report(sample_flash_results, None)

        assert isinstance(report, ProReport)
        assert len(report.trend_analysis.rising_categories) == 0
        mock_gemini_client.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_analyze_must_read_success(
        self, mock_gemini_client, sample_collected_item
    ):
        """Test must-read article analysis."""
        flash_result = {
            "category": "zk",
            "importance_score": 9,
            "keywords": ["zkVM"],
            "flash_summary": "zkVM 혁신",
            "is_must_read": True,
        }

        mock_response = """{
            "title": "zkVM Performance Breakthrough",
            "why_important": "업계 표준을 바꿀 혁신",
            "key_takeaways": ["10배 빠른 증명", "메모리 효율 개선"],
            "technical_details": "새로운 증명 시스템 아키텍처",
            "action_recommendation": "즉시 검토",
            "related_resources": ["https://docs.risc0.com"]
        }"""
        mock_gemini_client.generate.return_value = mock_response

        reporter = ProReporter(mock_gemini_client)
        analysis = await reporter.analyze_must_read(sample_collected_item, flash_result)

        assert isinstance(analysis, MustReadAnalysis)
        assert analysis.title == "zkVM Performance Breakthrough"
        assert analysis.why_important == "업계 표준을 바꿀 혁신"
        assert len(analysis.key_takeaways) == 2
        assert analysis.action_recommendation == "즉시 검토"

    @pytest.mark.asyncio
    async def test_generate_report_json_parse_error(
        self, mock_gemini_client, sample_flash_results
    ):
        """Test handling of invalid JSON response."""
        mock_gemini_client.generate.return_value = "Invalid JSON response"

        reporter = ProReporter(mock_gemini_client)

        with pytest.raises(ValueError, match="Failed to parse Pro report"):
            await reporter.generate_report(sample_flash_results, None)

    @pytest.mark.asyncio
    async def test_analyze_must_read_json_parse_error(
        self, mock_gemini_client, sample_collected_item
    ):
        """Test handling of invalid JSON in must-read analysis."""
        flash_result = {"category": "zk", "importance_score": 9}
        mock_gemini_client.generate.return_value = "Not valid JSON"

        reporter = ProReporter(mock_gemini_client)

        with pytest.raises(ValueError, match="Failed to parse must-read analysis"):
            await reporter.analyze_must_read(sample_collected_item, flash_result)

    @pytest.mark.asyncio
    async def test_generate_report_with_extra_data_after_json(
        self, mock_gemini_client, sample_flash_results
    ):
        """Test handling of JSON with extra text after (the bug case)."""
        # Simulate the actual bug: valid JSON followed by extra text
        mock_response = """{
            "trend_analysis": {
                "rising_categories": [],
                "declining_categories": [],
                "new_keywords": [],
                "persistent_topics": []
            },
            "insights": [],
            "must_read_details": [],
            "weekly_outlook": {"emerging_topics": [], "recommended_learning": []},
            "action_items": [],
            "executive_summary_ko": "요약"
        }

Some extra commentary from the model here.
This would normally cause JSONDecodeError: Extra data"""
        mock_gemini_client.generate.return_value = mock_response

        reporter = ProReporter(mock_gemini_client)
        report = await reporter.generate_report(sample_flash_results, None)

        # Should parse successfully despite extra text
        assert isinstance(report, ProReport)
        assert report.executive_summary_ko == "요약"

    @pytest.mark.asyncio
    async def test_generate_report_with_markdown_code_block(
        self, mock_gemini_client, sample_flash_results
    ):
        """Test handling of JSON wrapped in markdown code block."""
        mock_response = """Here's the report:

```json
{
    "trend_analysis": {
        "rising_categories": [],
        "declining_categories": [],
        "new_keywords": [],
        "persistent_topics": []
    },
    "insights": [],
    "must_read_details": [],
    "weekly_outlook": {"emerging_topics": [], "recommended_learning": []},
    "action_items": [],
    "executive_summary_ko": "마크다운 블록 테스트"
}
```

Additional notes from the model."""
        mock_gemini_client.generate.return_value = mock_response

        reporter = ProReporter(mock_gemini_client)
        report = await reporter.generate_report(sample_flash_results, None)

        assert isinstance(report, ProReport)
        assert report.executive_summary_ko == "마크다운 블록 테스트"
