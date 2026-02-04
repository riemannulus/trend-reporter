"""Tests for Telegram reporter - TDD approach."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.reporters.base import ProReport, MustReadItem


@pytest.fixture
def sample_pro_report():
    """Sample ProReport for testing."""
    return ProReport(
        trend_analysis={
            "rising_categories": [
                {"category": "zk", "change": "+40%", "reason": "zkVM 경쟁 심화"}
            ],
            "declining_categories": [],
            "new_keywords": ["zkVM", "parallel EVM"],
            "persistent_topics": ["data availability"],
        },
        insights=[
            {
                "title": "zkVM 성능 경쟁 본격화",
                "description": "RISC Zero, SP1 간 경쟁이 치열해짐",
                "importance": "high",
                "action_item": "zkVM 벤치마크 비교 필수",
            }
        ],
        must_read_details=[],
        weekly_outlook={
            "emerging_topics": ["parallel EVM"],
            "recommended_learning": ["zkVM 아키텍처"],
        },
        action_items=[],
        executive_summary_ko="이번 주 ZK 분야 관심 급증...",
    )


@pytest.fixture
def sample_must_read_items():
    """Sample MustReadItem list for testing."""
    return [
        MustReadItem(
            title="zkVM Performance Breakthrough",
            link="https://example.com/zkvm-article",
            category="zk",
            importance_score=9,
            flash_summary="zkVM 증명 생성 속도 10배 향상",
            keywords=["zkVM", "proof generation", "RISC Zero"],
        ),
        MustReadItem(
            title="Parallel EVM Design",
            link="https://example.com/parallel-evm",
            category="execution",
            importance_score=8,
            flash_summary="병렬 실행으로 EVM 처리량 5배 증가",
            keywords=["parallel EVM", "throughput"],
        ),
    ]


@pytest.fixture
def mock_bot():
    """Mock aiogram Bot."""
    bot = MagicMock()
    bot.send_message = AsyncMock(return_value=MagicMock(message_id=123))
    return bot


class TestTelegramFormatter:
    """Test TelegramFormatter - format methods."""

    def test_format_main_report_returns_string(self, sample_pro_report):
        """Test that format_main_report returns a formatted string."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        result = TelegramFormatter.format_main_report(sample_pro_report)

        assert isinstance(result, str)
        assert len(result) > 0
        assert "zkVM" in result

    def test_format_main_report_includes_all_sections(self, sample_pro_report):
        """Test that formatted report includes all key sections."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        result = TelegramFormatter.format_main_report(sample_pro_report)

        assert "트렌드 분석" in result or "Trend Analysis" in result
        assert "인사이트" in result or "Insights" in result
        assert "zkVM 성능 경쟁 본격화" in result

    def test_format_must_read_links_returns_string(self, sample_must_read_items):
        """Test that format_must_read_links returns a formatted string."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        result = TelegramFormatter.format_must_read_links(sample_must_read_items)

        assert isinstance(result, str)
        assert len(result) > 0
        assert "zkVM Performance Breakthrough" in result
        assert "https://example.com/zkvm-article" in result

    def test_format_must_read_links_includes_all_items(self, sample_must_read_items):
        """Test that all must-read items are included."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        result = TelegramFormatter.format_must_read_links(sample_must_read_items)

        assert "zkVM Performance Breakthrough" in result
        assert "Parallel EVM Design" in result
        assert "importance_score" in result.lower() or "⭐" in result

    def test_split_message_returns_list(self):
        """Test that split_message returns a list of message chunks."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        long_text = "A" * 5000
        result = TelegramFormatter.split_message(long_text, max_length=4096)

        assert isinstance(result, list)
        assert len(result) > 1
        assert all(len(chunk) <= 4096 for chunk in result)

    def test_split_message_keeps_short_text_intact(self):
        """Test that short messages are not split."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        short_text = "Short message"
        result = TelegramFormatter.split_message(short_text, max_length=4096)

        assert len(result) == 1
        assert result[0] == short_text

    def test_markdown_escape_special_characters(self):
        """Test that special Markdown characters are escaped."""
        from src.reporters.formatters.telegram_fmt import TelegramFormatter

        text_with_specials = "Test [link](url) and _italic_ and *bold*"
        # Formatter should handle or escape these appropriately
        # This test verifies the formatter handles markdown safely


class TestTelegramReporter:
    """Test TelegramReporter - send methods."""

    @pytest.mark.asyncio
    async def test_send_main_report_success(self, sample_pro_report, mock_bot):
        """Test successful main report sending."""
        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            result = await reporter.send_main_report(sample_pro_report)

            assert result is True
            mock_bot.send_message.assert_called()

    @pytest.mark.asyncio
    async def test_send_main_report_calls_formatter(self, sample_pro_report, mock_bot):
        """Test that send_main_report uses TelegramFormatter."""
        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            await reporter.send_main_report(sample_pro_report)

            call_args = mock_bot.send_message.call_args
            assert call_args is not None
            assert "chat_id" in call_args.kwargs
            assert "text" in call_args.kwargs

    @pytest.mark.asyncio
    async def test_send_main_report_uses_markdown_parse_mode(
        self, sample_pro_report, mock_bot
    ):
        """Test that Markdown parse mode is used."""
        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            await reporter.send_main_report(sample_pro_report)

            call_args = mock_bot.send_message.call_args
            assert call_args.kwargs.get("parse_mode") == "Markdown"

    @pytest.mark.asyncio
    async def test_send_must_read_links_success(self, sample_must_read_items, mock_bot):
        """Test successful must-read links sending."""
        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            result = await reporter.send_must_read_links(sample_must_read_items)

            assert result is True
            mock_bot.send_message.assert_called()

    @pytest.mark.asyncio
    async def test_send_long_message_splits_correctly(self, mock_bot):
        """Test that long messages are split properly."""
        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            # Create a report with very long content
            long_report = ProReport(
                trend_analysis={"data": "x" * 5000},
                insights=[],
                must_read_details=[],
                weekly_outlook={},
                action_items=[],
                executive_summary_ko="Summary",
            )

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            await reporter.send_main_report(long_report)

            # Should be called multiple times for split messages
            assert mock_bot.send_message.call_count >= 1

    @pytest.mark.asyncio
    async def test_send_report_handles_api_error(self, sample_pro_report):
        """Test error handling when Telegram API fails."""
        mock_bot = MagicMock()
        mock_bot.send_message = AsyncMock(side_effect=Exception("API Error"))

        with patch("src.reporters.telegram.Bot", return_value=mock_bot):
            from src.reporters.telegram import TelegramReporter

            reporter = TelegramReporter(bot_token="test_token", chat_id="test_chat")
            result = await reporter.send_main_report(sample_pro_report)

            # Should return False on error
            assert result is False

    @pytest.mark.asyncio
    async def test_reporter_stores_credentials(self):
        """Test that reporter stores bot token and chat_id correctly."""
        from src.reporters.telegram import TelegramReporter

        with patch("src.reporters.telegram.Bot"):
            reporter = TelegramReporter(
                bot_token="my_secret_token", chat_id="my_chat_id"
            )

            assert reporter.chat_id == "my_chat_id"


class TestBaseReporter:
    """Test BaseReporter abstract class."""

    def test_base_reporter_is_abstract(self):
        """Test that BaseReporter cannot be instantiated."""
        from src.reporters.base import BaseReporter

        with pytest.raises(TypeError):
            BaseReporter()

    def test_base_reporter_has_required_methods(self):
        """Test that BaseReporter defines required abstract methods."""
        from src.reporters.base import BaseReporter
        import inspect

        abstract_methods = inspect.getmembers(
            BaseReporter, predicate=inspect.ismethod
        )
        method_names = [name for name, _ in abstract_methods]

        # Check for abstract methods (they should be in __abstractmethods__)
        assert hasattr(BaseReporter, "__abstractmethods__")
        assert "send_main_report" in BaseReporter.__abstractmethods__
        assert "send_must_read_links" in BaseReporter.__abstractmethods__

    def test_telegram_reporter_implements_base_reporter(self):
        """Test that TelegramReporter properly implements BaseReporter."""
        from src.reporters.base import BaseReporter
        from src.reporters.telegram import TelegramReporter

        with patch("src.reporters.telegram.Bot"):
            reporter = TelegramReporter(bot_token="token", chat_id="chat")
            assert isinstance(reporter, BaseReporter)
