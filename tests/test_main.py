"""Tests for main orchestrator and scheduler."""

import asyncio
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest
from apscheduler.triggers.cron import CronTrigger

from src.collectors.base import CollectedItem
from src.main import Orchestrator
from src.scheduler import ReportScheduler


@pytest.fixture
def mock_collectors():
    """Create mock collectors."""
    collector1 = Mock()
    collector1.collect = AsyncMock(return_value=[
        CollectedItem(
            source="github",
            source_id="repo1/release1",
            url="https://github.com/repo1/releases/1",
            title="Test Release 1",
            content="Release content",
            published_at=datetime(2024, 1, 15, 10, 0, 0),
        )
    ])
    collector1.get_source_name = Mock(return_value="github")

    collector2 = Mock()
    collector2.collect = AsyncMock(return_value=[
        CollectedItem(
            source="rss",
            source_id="rss-item-1",
            url="https://example.com/article1",
            title="Test Article 1",
            content="Article content",
            published_at=datetime(2024, 1, 15, 11, 0, 0),
        )
    ])
    collector2.get_source_name = Mock(return_value="rss")

    return [collector1, collector2]


@pytest.fixture
def mock_flash_analyzer():
    """Create mock flash analyzer."""
    from src.analyzer.flash_analyzer import FlashAnalysisResult

    analyzer = Mock()
    analyzer.analyze_items = AsyncMock(return_value=[
        FlashAnalysisResult(
            category="zk",
            importance_score=9,
            keywords=["zkVM", "RISC Zero"],
            is_must_read=True,
            flash_summary="zkVM 증명 생성 속도 10배 향상",
            confidence=0.95,
        ),
        FlashAnalysisResult(
            category="defi",
            importance_score=6,
            keywords=["lending", "protocol"],
            is_must_read=False,
            flash_summary="새로운 DeFi 프로토콜 출시",
            confidence=0.85,
        ),
    ])
    return analyzer


@pytest.fixture
def mock_pro_reporter():
    """Create mock pro reporter."""
    reporter = Mock()
    reporter.generate_report = AsyncMock(return_value={
        "executive_summary_ko": "이번 주 ZK 분야 관심 급증",
        "trend_analysis": {
            "rising_categories": [{"category": "zk", "change": "+40%"}],
        },
        "insights": [],
        "must_read_details": [],
    })
    return reporter


@pytest.fixture
def mock_trend_comparator():
    """Create mock trend comparator."""
    comparator = Mock()
    comparator.compare_with_history = AsyncMock(return_value={
        "category_trends": {"zk": "+40%", "defi": "-10%"},
        "keyword_trends": {"zkVM": "+100%"},
    })
    return comparator


@pytest.fixture
def mock_reporters():
    """Create mock reporters (Telegram, Slack)."""
    telegram = Mock()
    telegram.send_report = AsyncMock()
    telegram.get_name = Mock(return_value="telegram")

    slack = Mock()
    slack.send_report = AsyncMock()
    slack.get_name = Mock(return_value="slack")

    return [telegram, slack]


@pytest.fixture
def mock_repository():
    """Create mock repository."""
    repo = Mock()
    # save_item returns an ID for each item saved
    repo.save_item = AsyncMock(side_effect=[1, 2])
    repo.save_trend_snapshot = AsyncMock()
    return repo


class TestOrchestrator:
    """Test cases for Orchestrator."""

    @pytest.mark.asyncio
    async def test_collect_all_items(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that orchestrator collects from all collectors."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify all collectors were called
        assert mock_collectors[0].collect.call_count == 1
        assert mock_collectors[1].collect.call_count == 1

    @pytest.mark.asyncio
    async def test_save_collected_items(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that collected items are saved to repository."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify items were saved (save_item called for each item)
        assert mock_repository.save_item.call_count == 2
        # Check the sources of saved items
        calls = mock_repository.save_item.call_args_list
        assert calls[0][0][0]["source"] == "github"
        assert calls[1][0][0]["source"] == "rss"

    @pytest.mark.asyncio
    async def test_flash_analysis_called(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that flash analyzer is called with new items."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify flash analyzer was called
        mock_flash_analyzer.analyze_items.assert_called_once()

    @pytest.mark.asyncio
    async def test_trend_comparison_called(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that trend comparator is called with analysis results."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify trend comparator was called
        mock_trend_comparator.compare_with_history.assert_called_once()

    @pytest.mark.asyncio
    async def test_pro_report_generation(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that pro reporter generates report with analysis and trend data."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify pro reporter was called with correct arguments
        mock_pro_reporter.generate_report.assert_called_once()
        call_args = mock_pro_reporter.generate_report.call_args[0]
        assert len(call_args) == 2  # analysis_results, trend_data

    @pytest.mark.asyncio
    async def test_send_reports_to_all_reporters(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that report is sent to all configured reporters."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="morning")

        # Verify all reporters were called
        assert mock_reporters[0].send_report.call_count == 1
        assert mock_reporters[1].send_report.call_count == 1

    @pytest.mark.asyncio
    async def test_save_trend_snapshot(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that snapshot is saved with report type."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        await orchestrator.run_report(report_type="evening")

        # Verify snapshot was saved
        mock_repository.save_trend_snapshot.assert_called_once()
        call_args = mock_repository.save_trend_snapshot.call_args
        snapshot_data = call_args[0][0]  # First positional argument
        assert snapshot_data["report_type"] == "evening"
        assert "category_counts" in snapshot_data
        assert "keyword_frequencies" in snapshot_data

    @pytest.mark.asyncio
    async def test_continue_on_collector_failure(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that orchestrator continues even if one collector fails."""
        # Make first collector fail
        mock_collectors[0].collect = AsyncMock(side_effect=Exception("Network error"))

        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        # Should not raise exception
        await orchestrator.run_report(report_type="morning")

        # Second collector should still be called
        assert mock_collectors[1].collect.call_count == 1

    @pytest.mark.asyncio
    async def test_handle_analysis_failure(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that orchestrator handles partial analysis failures."""
        from src.analyzer.flash_analyzer import FlashAnalysisResult

        # Make analyzer return mixed results (some items failed)
        mock_flash_analyzer.analyze_items = AsyncMock(return_value=[
            FlashAnalysisResult(
                category="zk",
                importance_score=9,
                keywords=["zkVM"],
                is_must_read=True,
                flash_summary="Success",
                confidence=0.9,
            ),
            Exception("Analysis failed"),  # Failed item returns exception
        ])

        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        # Should not raise exception
        await orchestrator.run_report(report_type="morning")

        # Pro reporter should still be called with successful results
        mock_pro_reporter.generate_report.assert_called_once()

    @pytest.mark.asyncio
    async def test_reporter_failure_does_not_stop_others(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that if one reporter fails, others still receive the report."""
        # Make first reporter fail
        mock_reporters[0].send_report = AsyncMock(side_effect=Exception("Telegram API error"))

        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        # Should not raise exception
        await orchestrator.run_report(report_type="morning")

        # Second reporter should still be called
        assert mock_reporters[1].send_report.call_count == 1


class TestReportScheduler:
    """Test cases for ReportScheduler."""

    def test_scheduler_initialization(self, mock_collectors, mock_flash_analyzer,
                                       mock_pro_reporter, mock_trend_comparator,
                                       mock_reporters, mock_repository):
        """Test that scheduler initializes with correct timezone."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")

        assert scheduler.orchestrator == orchestrator
        assert str(scheduler.scheduler.timezone) == "Asia/Seoul"

    def test_setup_morning_job(self, mock_collectors, mock_flash_analyzer,
                                mock_pro_reporter, mock_trend_comparator,
                                mock_reporters, mock_repository):
        """Test that morning job is scheduled at 9 AM."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")
        scheduler.setup()

        jobs = scheduler.scheduler.get_jobs()
        assert len(jobs) == 2  # morning and evening

        # Check morning job
        morning_job = jobs[0]
        assert isinstance(morning_job.trigger, CronTrigger)
        # Check that trigger string contains hour=9
        trigger_str = str(morning_job.trigger)
        assert "hour='9'" in trigger_str or "hour=9" in trigger_str

    def test_setup_evening_job(self, mock_collectors, mock_flash_analyzer,
                                mock_pro_reporter, mock_trend_comparator,
                                mock_reporters, mock_repository):
        """Test that evening job is scheduled at 6 PM."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")
        scheduler.setup()

        jobs = scheduler.scheduler.get_jobs()

        # Check evening job
        evening_job = jobs[1]
        assert isinstance(evening_job.trigger, CronTrigger)
        # Check that trigger string contains hour=18
        trigger_str = str(evening_job.trigger)
        assert "hour='18'" in trigger_str or "hour=18" in trigger_str

    @pytest.mark.asyncio
    async def test_scheduler_start_stop(self, mock_collectors, mock_flash_analyzer,
                                   mock_pro_reporter, mock_trend_comparator,
                                   mock_reporters, mock_repository):
        """Test that scheduler can be started and stopped."""
        import asyncio

        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")
        scheduler.setup()

        # Start scheduler
        scheduler.start()
        assert scheduler.scheduler.running is True

        # Give it a moment to actually start
        await asyncio.sleep(0.1)

        # Stop scheduler with wait=False to avoid blocking
        scheduler.stop(wait=False)

        # Give it a moment to process shutdown
        await asyncio.sleep(0.1)

        # Verify scheduler is no longer running
        assert scheduler.scheduler.running is False

    def test_morning_job_calls_orchestrator_with_correct_type(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that morning job passes 'morning' as report_type."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")
        scheduler.setup()

        jobs = scheduler.scheduler.get_jobs()
        morning_job = jobs[0]

        # Check kwargs
        assert morning_job.kwargs == {"report_type": "morning"}

    def test_evening_job_calls_orchestrator_with_correct_type(
        self, mock_collectors, mock_flash_analyzer, mock_pro_reporter,
        mock_trend_comparator, mock_reporters, mock_repository
    ):
        """Test that evening job passes 'evening' as report_type."""
        orchestrator = Orchestrator(
            collectors=mock_collectors,
            flash_analyzer=mock_flash_analyzer,
            pro_reporter=mock_pro_reporter,
            trend_comparator=mock_trend_comparator,
            reporters=mock_reporters,
            repository=mock_repository,
        )

        scheduler = ReportScheduler(orchestrator, timezone="Asia/Seoul")
        scheduler.setup()

        jobs = scheduler.scheduler.get_jobs()
        evening_job = jobs[1]

        # Check kwargs
        assert evening_job.kwargs == {"report_type": "evening"}
