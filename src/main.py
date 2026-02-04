"""Main orchestrator for the trend reporter system."""

import asyncio
import json
from pathlib import Path
from typing import Any, Optional

import aiosqlite
import structlog

from src.collectors.base import BaseCollector, CollectedItem
from src.collectors.arxiv import ArxivCollector, ArxivFeedConfig
from src.collectors.github import GitHubCollector, RepoConfig
from src.collectors.rss import RSSCollector, FeedConfig
from src.analyzer.gemini_client import GeminiClient
from src.analyzer.flash_analyzer import FlashAnalyzer
from src.analyzer.pro_reporter import ProReporter
from src.trend.comparator import TrendComparator
from src.reporters.telegram import TelegramReporter
from src.reporters.slack import SlackReporter
from src.reporters.base import MustReadItem
from src.database.models import init_database
from src.database.repository import Repository
from src.utils.config import get_settings, Settings

logger = structlog.get_logger()


class Orchestrator:
    """Main orchestrator that coordinates the entire report generation pipeline."""

    def __init__(
        self,
        collectors: list[BaseCollector],
        flash_analyzer: Any,
        pro_reporter: Any,
        trend_comparator: Any,
        reporters: list[Any],
        repository: Any,
        max_items: Optional[int] = None,
    ) -> None:
        """Initialize orchestrator with all components.

        Args:
            collectors: List of data collectors (GitHub, RSS, etc.)
            flash_analyzer: Flash analyzer for quick analysis
            pro_reporter: Pro reporter for detailed report generation
            trend_comparator: Trend comparator for historical analysis
            reporters: List of report delivery services (Telegram, Slack, etc.)
            repository: Database repository for persistence
            max_items: Maximum number of items to process per run
        """
        self.collectors = collectors
        self.flash_analyzer = flash_analyzer
        self.pro_reporter = pro_reporter
        self.trend_comparator = trend_comparator
        self.reporters = reporters
        self.repository = repository
        self.max_items = max_items

    async def close(self) -> None:
        """Clean up resources (close reporter sessions, database, etc.)."""
        # Close reporter sessions
        for reporter in self.reporters:
            if hasattr(reporter, 'close'):
                try:
                    await reporter.close()
                except Exception as e:
                    logger.warning("Failed to close reporter", reporter=reporter.get_name(), error=str(e))

        # Close database connection
        if self.repository and hasattr(self.repository, 'db'):
            try:
                await self.repository.db.close()
            except Exception as e:
                logger.warning("Failed to close database", error=str(e))

    async def run_report(self, report_type: str = "morning") -> None:
        """Run the complete report generation pipeline.

        Args:
            report_type: Type of report ('morning' or 'evening')
        """
        logger.info("Starting report generation", report_type=report_type)

        # Step 1: Collect items from all sources
        items = await self._collect_all()
        logger.info("Collection complete", total_items=len(items))

        # Apply max_items limit with fair distribution across sources (if configured)
        if self.max_items and len(items) > self.max_items:
            logger.info(
                "Limiting items to max_items with fair distribution",
                original_count=len(items),
                max_items=self.max_items,
            )
            items = self._distribute_items_evenly(items, self.max_items)

        if not items:
            logger.warning("No items collected, skipping report generation")
            return

        # Step 2: Save items and get new items (deduplication)
        new_items = await self._save_items(items)
        logger.info("Items saved", new_items_count=len(new_items))

        if not new_items:
            logger.info("No new items to analyze")
            return

        # Step 3: Flash analysis (parallel processing)
        analysis_results = await self.flash_analyzer.analyze_items(new_items)
        logger.info("Flash analysis complete", analyzed_count=len(analysis_results))

        # Combine items with their analysis results, filtering out failures
        successful_analyses = []
        for item, result in zip(new_items, analysis_results):
            if not isinstance(result, Exception):
                # Combine item data with analysis result
                combined = {
                    "title": item.title,
                    "source": item.source,
                    "url": item.url,
                    "content": item.content,
                    "category": result.category,
                    "importance_score": result.importance_score,
                    "keywords": result.keywords,
                    "flash_summary": result.flash_summary,
                    "is_must_read": result.is_must_read,
                    "confidence": result.confidence,
                }
                successful_analyses.append(combined)

        if not successful_analyses:
            logger.warning("No successful analyses, skipping report generation")
            return

        # Step 4: Compare with historical trends
        trend_data = await self.trend_comparator.compare_with_history(successful_analyses)
        logger.info("Trend comparison complete")

        # Step 4.5: Fetch previous report summaries for diversity
        previous_summaries = await self._get_previous_report_summaries()

        # Step 5: Generate Pro report with historical context
        report = await self.pro_reporter.generate_report(
            successful_analyses,
            trend_data,
            previous_summaries=previous_summaries,
        )
        logger.info("Pro report generated")

        # Step 6: Extract must-read items with links
        must_read_items = self._extract_must_read_items(successful_analyses)
        logger.info("Must-read items extracted", count=len(must_read_items))

        # Step 7: Send reports to all configured channels
        await self._send_reports(report, must_read_items)
        logger.info("Reports sent to all channels")

        # Step 8: Save snapshot for trend analysis and report history
        await self._save_snapshot(successful_analyses, report_type, report)
        logger.info("Snapshot saved", report_type=report_type)

    async def _collect_all(self) -> list[CollectedItem]:
        """Collect items from all collectors.

        Returns:
            List of collected items from all sources
        """
        tasks = []
        for collector in self.collectors:
            tasks.append(self._collect_from_source(collector))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Flatten results and filter out errors
        all_items = []
        for result in results:
            if isinstance(result, Exception):
                logger.error("Collector failed", error=str(result))
                continue
            all_items.extend(result)

        return all_items

    async def _collect_from_source(self, collector: BaseCollector) -> list[CollectedItem]:
        """Collect from a single source with error handling.

        Args:
            collector: Collector instance

        Returns:
            List of collected items
        """
        try:
            items = await collector.collect()
            logger.info(
                "Collected from source",
                source=collector.get_source_name(),
                count=len(items),
            )
            return items
        except Exception as e:
            logger.error(
                "Failed to collect from source",
                source=collector.get_source_name(),
                error=str(e),
            )
            raise

    async def _save_items(self, items: list[CollectedItem]) -> list[CollectedItem]:
        """Save items to repository and return new items.

        Args:
            items: List of collected items

        Returns:
            List of newly saved CollectedItem objects
        """
        new_items = []
        for item in items:
            try:
                item_data = {
                    "source_id": item.source_id,
                    "source": item.source,
                    "title": item.title,
                    "url": item.url,
                    "content": item.content,
                    "published_at": item.published_at.isoformat() if item.published_at else None,
                    "raw_data": json.dumps(item.raw_data) if isinstance(item.raw_data, dict) else item.raw_data,
                }
                item_id = await self.repository.save_item(item_data)
                if item_id:
                    new_items.append(item)
            except Exception as e:
                logger.error("Failed to save item", source_id=item.source_id, error=str(e))
        return new_items

    def _distribute_items_evenly(
        self, items: list[CollectedItem], max_items: int
    ) -> list[CollectedItem]:
        """Distribute items evenly across sources to avoid one source dominating.

        Uses round-robin selection to ensure fair distribution across all sources.

        Args:
            items: List of collected items from multiple sources
            max_items: Maximum number of items to return

        Returns:
            List of items distributed evenly across sources
        """
        from collections import defaultdict

        # Group items by source
        items_by_source: dict[str, list[CollectedItem]] = defaultdict(list)
        for item in items:
            items_by_source[item.source].append(item)

        sources = list(items_by_source.keys())
        if not sources:
            return []

        # Log distribution before limiting
        for source, source_items in items_by_source.items():
            logger.debug(f"Source '{source}': {len(source_items)} items")

        # Round-robin selection
        result: list[CollectedItem] = []
        source_indices = {source: 0 for source in sources}

        while len(result) < max_items:
            added_any = False
            for source in sources:
                if len(result) >= max_items:
                    break
                idx = source_indices[source]
                if idx < len(items_by_source[source]):
                    result.append(items_by_source[source][idx])
                    source_indices[source] += 1
                    added_any = True

            # If no items were added in this round, we've exhausted all sources
            if not added_any:
                break

        # Log final distribution
        final_counts: dict[str, int] = defaultdict(int)
        for item in result:
            final_counts[item.source] += 1
        logger.info("Item distribution", distribution=dict(final_counts))

        return result

    async def _get_previous_report_summaries(self) -> list[str]:
        """Fetch recent report summaries for diversity context.

        Returns:
            List of recent executive summary strings
        """
        try:
            summaries = await self.repository.get_recent_report_summaries(days=3)
            if summaries:
                logger.debug("Loaded previous report summaries", count=len(summaries))
            return summaries
        except Exception as e:
            logger.warning("Failed to fetch previous report summaries", error=str(e))
            return []

    def _extract_must_read_items(
        self, analyses: list[dict[str, Any]], max_count: int = 5
    ) -> list[MustReadItem]:
        """Extract must-read items from analysis results.

        Args:
            analyses: List of analysis results with is_must_read flag
            max_count: Maximum number of must-read items to return (default: 5)

        Returns:
            List of MustReadItem objects for items marked as must-read
        """
        must_reads = []
        for item in analyses:
            if item.get("is_must_read"):
                must_reads.append(MustReadItem(
                    title=item.get("title", ""),
                    link=item.get("url", ""),
                    category=item.get("category", ""),
                    importance_score=item.get("importance_score", 0),
                    flash_summary=item.get("flash_summary", ""),
                    keywords=item.get("keywords", []),
                ))
        # Sort by importance score descending and limit to max_count
        must_reads.sort(key=lambda x: x.importance_score, reverse=True)
        return must_reads[:max_count]

    async def _send_reports(
        self, report: Any, must_read_items: list[MustReadItem]
    ) -> None:
        """Send report to all configured reporters.

        Args:
            report: Generated ProReport object
            must_read_items: List of must-read items with links
        """
        if not self.reporters:
            logger.warning("No reporters configured, skipping report delivery")
            return

        logger.info("Sending report to reporters", reporter_count=len(self.reporters))
        tasks = []
        for reporter in self.reporters:
            tasks.append(self._send_to_reporter(reporter, report, must_read_items))

        await asyncio.gather(*tasks, return_exceptions=True)

    async def _send_to_reporter(
        self, reporter: Any, report: Any, must_read_items: list[MustReadItem]
    ) -> None:
        """Send report to a single reporter with error handling.

        Args:
            reporter: Reporter instance (Telegram, Slack, etc.)
            report: ProReport object to send
            must_read_items: List of must-read items with links
        """
        try:
            await reporter.send_report(report)
            logger.info("Main report sent", reporter=reporter.get_name())

            # Send must-read links if available
            if must_read_items:
                await reporter.send_must_read_links(must_read_items)
                logger.info(
                    "Must-read links sent",
                    reporter=reporter.get_name(),
                    count=len(must_read_items),
                )
        except Exception as e:
            logger.error(
                "Failed to send report",
                reporter=reporter.get_name(),
                error=str(e),
            )
            # Don't re-raise, allow other reporters to continue

    async def _save_snapshot(
        self,
        analysis_results: list[dict[str, Any]],
        report_type: str,
        report: Any = None,
    ) -> None:
        """Save snapshot for trend analysis and report history.

        Args:
            analysis_results: Analysis results to include in snapshot
            report_type: Type of report ('morning' or 'evening')
            report: Optional ProReport object to save to history
        """
        from collections import Counter
        from datetime import date

        try:
            # Calculate category counts
            category_counts = Counter(r["category"] for r in analysis_results)

            # Calculate keyword frequencies
            all_keywords = []
            for r in analysis_results:
                all_keywords.extend(r.get("keywords", []))
            keyword_frequencies = dict(Counter(all_keywords).most_common(50))

            # Calculate statistics
            must_read_count = sum(1 for r in analysis_results if r.get("is_must_read"))
            avg_importance = sum(r.get("importance_score", 0) for r in analysis_results) / len(analysis_results) if analysis_results else 0

            snapshot_data = {
                "snapshot_date": date.today(),
                "report_type": report_type,
                "category_counts": dict(category_counts),
                "keyword_frequencies": keyword_frequencies,
                "total_items": len(analysis_results),
                "must_read_count": must_read_count,
                "avg_importance": avg_importance,
            }

            await self.repository.save_trend_snapshot(snapshot_data)
            logger.info("Snapshot saved successfully")

            # Save report history for future diversity
            if report and hasattr(report, 'executive_summary_ko'):
                key_insights = [
                    insight.title
                    for insight in getattr(report, 'insights', [])
                ]
                await self.repository.save_report_history(
                    report_date=date.today(),
                    report_type=report_type,
                    executive_summary=report.executive_summary_ko,
                    key_insights=key_insights,
                )
                logger.info("Report history saved successfully")

        except Exception as e:
            logger.error("Failed to save snapshot", error=str(e))
            raise


async def create_orchestrator(settings: Settings) -> Orchestrator:
    """Create and configure the orchestrator with all components.

    Args:
        settings: Application settings

    Returns:
        Configured Orchestrator instance
    """
    # Initialize database
    db_path = Path(settings.sqlite_db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    db = await aiosqlite.connect(db_path)
    await init_database(db)
    repository = Repository(db)

    # Create Gemini clients
    flash_client = GeminiClient(
        api_key=settings.gemini_api_key,
        model=settings.flash_model,
    )
    pro_client = GeminiClient(
        api_key=settings.gemini_api_key,
        model=settings.pro_model,
    )

    # Create analyzers
    flash_analyzer = FlashAnalyzer(
        client=flash_client,
        concurrency=settings.flash_concurrent_requests,
        repository=repository,  # Pass repository for history context
    )
    pro_reporter = ProReporter(client=pro_client)

    # Create trend comparator
    trend_comparator = TrendComparator(repository=repository)

    # Create collectors
    collectors: list[BaseCollector] = [
        ArxivCollector(feeds=[
            ArxivFeedConfig(
                url="https://arxiv.org/rss/cs.CR",
                name="Cryptography",
                keywords=["blockchain", "smart contract", "consensus", "zero-knowledge"],
            ),
            ArxivFeedConfig(
                url="https://arxiv.org/rss/cs.DC",
                name="Distributed Systems",
                keywords=["blockchain", "distributed ledger", "consensus"],
            ),
        ]),
        GitHubCollector(repos=[
            RepoConfig("ethereum", "go-ethereum"),
            RepoConfig("ethereum", "solidity"),
            RepoConfig("bitcoin", "bitcoin"),
            RepoConfig("solana-labs", "solana"),
            RepoConfig("paradigmxyz", "reth"),
        ]),
        RSSCollector(feeds=[
            FeedConfig(url="https://blog.ethereum.org/feed.xml", source="Ethereum Foundation"),
            FeedConfig(url="https://vitalik.eth.limo/feed.xml", source="Vitalik Buterin"),
        ]),
    ]

    # Create reporters (supports multiple channels)
    reporters: list[Any] = []

    if settings.telegram_bot_token and settings.telegram_chat_ids:
        for chat_id in settings.telegram_chat_ids:
            reporters.append(TelegramReporter(
                bot_token=settings.telegram_bot_token,
                chat_id=chat_id,
            ))
            logger.info("Telegram reporter configured", chat_id=chat_id)

    if settings.slack_webhook_urls:
        for webhook_url in settings.slack_webhook_urls:
            reporters.append(SlackReporter(webhook_url=webhook_url))
            logger.info("Slack reporter configured", webhook_url=webhook_url[:50] + "...")

    if not reporters:
        logger.warning("No reporters configured!")

    return Orchestrator(
        collectors=collectors,
        flash_analyzer=flash_analyzer,
        pro_reporter=pro_reporter,
        trend_comparator=trend_comparator,
        reporters=reporters,
        repository=repository,
        max_items=settings.max_daily_items,
    )


async def run_once(orchestrator: Orchestrator, report_type: str = "manual") -> None:
    """Run the report generation once.

    Args:
        orchestrator: Configured orchestrator
        report_type: Type of report to generate
    """
    await orchestrator.run_report(report_type=report_type)


async def main() -> None:
    """Main entry point for the scheduler."""
    from src.scheduler import ReportScheduler
    from src.utils.logging import setup_logging

    setup_logging(level="INFO")
    logger.info("Starting Blockchain Trend Reporter")

    settings = get_settings()
    orchestrator = await create_orchestrator(settings)

    scheduler = ReportScheduler(orchestrator, settings=settings)
    scheduler.setup()
    scheduler.start()

    logger.info("Scheduler started, waiting for scheduled jobs...")

    try:
        # Keep the program running
        while True:
            await asyncio.sleep(3600)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.stop()


if __name__ == "__main__":
    asyncio.run(main())
