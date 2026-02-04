"""Tests for Slack reporter."""
import pytest
import respx
from httpx import Response
from datetime import datetime
from src.reporters.slack import SlackReporter
from src.reporters.formatters.slack_fmt import SlackFormatter


@pytest.fixture
def sample_pro_report():
    """Sample ProReport for testing."""
    from src.trend.report import ProReport, TrendAnalysis, Insight, WeeklyOutlook

    return ProReport(
        trend_analysis=TrendAnalysis(
            rising_categories=[
                {"category": "zk", "change": "+40%", "reason": "zkVM 경쟁 심화"}
            ],
            declining_categories=[],
            new_keywords=["zkVM", "parallel EVM"],
            persistent_topics=["data availability"],
        ),
        insights=[
            Insight(
                title="zkVM 성능 경쟁 본격화",
                description="RISC Zero, SP1 간 경쟁이 치열해짐",
                importance="high",
                action_item="zkVM 벤치마크 비교 필수",
            )
        ],
        must_read_details=[],
        weekly_outlook=WeeklyOutlook(
            emerging_topics=["parallel EVM"],
            recommended_learning=["zkVM 아키텍처"],
        ),
        action_items=["zkVM 벤치마크 비교 필수"],
        executive_summary_ko="이번 주 ZK 분야 관심 급증...",
    )


@pytest.fixture
def sample_must_read_items():
    """Sample MustReadItem list for testing."""
    from src.reporters.base import MustReadItem

    return [
        MustReadItem(
            title="zkVM Performance Breakthrough",
            link="https://example.com/zkvm-article",
            category="zk",
            importance_score=9,
            flash_summary="zkVM 증명 생성 속도 10배 향상",
            keywords=["zkVM", "performance", "proof"],
        ),
        MustReadItem(
            title="Parallel EVM Architecture",
            link="https://example.com/parallel-evm",
            category="evm",
            importance_score=8,
            flash_summary="병렬 EVM 실행 구조 제안",
            keywords=["EVM", "parallel", "architecture"],
        ),
    ]


class TestSlackReporter:
    """Test SlackReporter."""

    def test_init_with_webhook_url(self):
        """Test SlackReporter initialization with webhook URL."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"
        reporter = SlackReporter(webhook_url=webhook_url)

        assert reporter.webhook_url == webhook_url
        assert reporter.client is not None

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_main_report_success(self, sample_pro_report):
        """Test sending main report successfully."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        # Mock Slack webhook response
        respx.post(webhook_url).mock(return_value=Response(200, json={"ok": True}))

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_main_report(sample_pro_report)

        assert result is True

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_main_report_failure(self, sample_pro_report):
        """Test handling main report send failure."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        # Mock Slack webhook error response
        respx.post(webhook_url).mock(return_value=Response(400, json={"ok": False}))

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_main_report(sample_pro_report)

        assert result is False

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_must_read_links_success(self, sample_must_read_items):
        """Test sending must-read links successfully."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        # Mock Slack webhook response
        respx.post(webhook_url).mock(return_value=Response(200, json={"ok": True}))

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_must_read_links(sample_must_read_items)

        assert result is True

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_must_read_links_failure(self, sample_must_read_items):
        """Test handling must-read links send failure."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        # Mock Slack webhook error response
        respx.post(webhook_url).mock(return_value=Response(500, json={"ok": False}))

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_must_read_links(sample_must_read_items)

        assert result is False

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_empty_must_read_links(self):
        """Test sending empty must-read links list."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_must_read_links([])

        # Should return True for empty list (no-op)
        assert result is True

    @pytest.mark.asyncio
    @respx.mock
    async def test_send_report_with_network_timeout(self, sample_pro_report):
        """Test handling network timeout."""
        webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"

        # Mock network timeout
        respx.post(webhook_url).mock(side_effect=Exception("Network timeout"))

        reporter = SlackReporter(webhook_url=webhook_url)
        result = await reporter.send_main_report(sample_pro_report)

        assert result is False


class TestSlackFormatter:
    """Test SlackFormatter."""

    def test_format_main_report_structure(self, sample_pro_report):
        """Test main report Block Kit structure."""
        blocks = SlackFormatter.format_main_report(sample_pro_report)

        assert isinstance(blocks, list)
        assert len(blocks) > 0

        # First block should be header
        assert blocks[0]["type"] == "header"
        assert "text" in blocks[0]
        assert blocks[0]["text"]["type"] == "plain_text"

        # Should contain dividers
        dividers = [b for b in blocks if b["type"] == "divider"]
        assert len(dividers) > 0

        # Should contain sections
        sections = [b for b in blocks if b["type"] == "section"]
        assert len(sections) > 0

    def test_format_main_report_contains_executive_summary(self, sample_pro_report):
        """Test that main report contains executive summary."""
        blocks = SlackFormatter.format_main_report(sample_pro_report)

        # Convert blocks to string for easier searching
        blocks_text = str(blocks)
        assert sample_pro_report.executive_summary_ko in blocks_text

    def test_format_main_report_contains_insights(self, sample_pro_report):
        """Test that main report contains insights."""
        blocks = SlackFormatter.format_main_report(sample_pro_report)

        blocks_text = str(blocks)
        for insight in sample_pro_report.insights:
            assert insight.title in blocks_text

    def test_format_must_read_links_structure(self, sample_must_read_items):
        """Test must-read links Block Kit structure."""
        blocks = SlackFormatter.format_must_read_links(sample_must_read_items)

        assert isinstance(blocks, list)
        assert len(blocks) > 0

        # Should have header
        assert blocks[0]["type"] == "header"

        # Should have sections with buttons
        sections = [b for b in blocks if b["type"] == "section"]
        assert len(sections) >= len(sample_must_read_items)

    def test_format_must_read_links_contains_all_items(self, sample_must_read_items):
        """Test that all must-read items are included."""
        blocks = SlackFormatter.format_must_read_links(sample_must_read_items)

        blocks_text = str(blocks)
        for item in sample_must_read_items:
            assert item.title in blocks_text
            assert item.link in blocks_text

    def test_format_must_read_links_with_buttons(self, sample_must_read_items):
        """Test that must-read links include action buttons."""
        blocks = SlackFormatter.format_must_read_links(sample_must_read_items)

        # Should have action blocks with buttons
        actions = [b for b in blocks if b["type"] == "actions"]
        assert len(actions) >= len(sample_must_read_items)

        # Each action should have button element
        for action in actions:
            assert "elements" in action
            buttons = [e for e in action["elements"] if e["type"] == "button"]
            assert len(buttons) > 0

    def test_format_empty_must_read_links(self):
        """Test formatting empty must-read links list."""
        blocks = SlackFormatter.format_must_read_links([])

        assert isinstance(blocks, list)
        # Should at least have a header saying "no items"
        assert len(blocks) >= 1

    def test_format_main_report_with_no_insights(self):
        """Test formatting report with no insights."""
        from src.trend.report import ProReport, TrendAnalysis, WeeklyOutlook

        report = ProReport(
            trend_analysis=TrendAnalysis(
                rising_categories=[],
                declining_categories=[],
                new_keywords=[],
                persistent_topics=[],
            ),
            insights=[],
            must_read_details=[],
            weekly_outlook=WeeklyOutlook(
                emerging_topics=[],
                recommended_learning=[],
            ),
            action_items=[],
            executive_summary_ko="요약 없음",
        )

        blocks = SlackFormatter.format_main_report(report)

        assert isinstance(blocks, list)
        assert len(blocks) > 0

    def test_format_main_report_markdown_safety(self):
        """Test that markdown special characters are handled safely."""
        from src.trend.report import ProReport, TrendAnalysis, Insight, WeeklyOutlook

        report = ProReport(
            trend_analysis=TrendAnalysis(
                rising_categories=[],
                declining_categories=[],
                new_keywords=["*test*", "_underline_", "`code`"],
                persistent_topics=[],
            ),
            insights=[
                Insight(
                    title="Test with *asterisks* and _underscores_",
                    description="Description with `backticks`",
                    importance="high",
                    action_item="Action with <angle brackets>",
                )
            ],
            must_read_details=[],
            weekly_outlook=WeeklyOutlook(
                emerging_topics=[],
                recommended_learning=[],
            ),
            action_items=[],
            executive_summary_ko="Summary with **bold** and __italic__",
        )

        blocks = SlackFormatter.format_main_report(report)

        # Should not crash and should return valid blocks
        assert isinstance(blocks, list)
        assert len(blocks) > 0
