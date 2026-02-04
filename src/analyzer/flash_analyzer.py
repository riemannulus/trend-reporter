"""Flash analyzer using Gemini 3 Flash for quick parallel analysis."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

import structlog

from src.analyzer.gemini_client import GeminiClient
from src.analyzer.prompts.flash import build_flash_prompt
from src.analyzer.pro_reporter import extract_json_from_response
from src.collectors.base import CollectedItem

if TYPE_CHECKING:
    from src.database.repository import Repository

logger = structlog.get_logger()


@dataclass
class FlashAnalysisResult:
    """Result from Flash analysis stage."""

    category: str
    importance_score: int
    keywords: list[str]
    flash_summary: str
    is_must_read: bool
    confidence: float


class FlashAnalyzer:
    """Stage 1 analyzer using Gemini Flash for quick parallel analysis."""

    def __init__(
        self,
        client: GeminiClient,
        concurrency: int = 5,
        repository: Repository | None = None,
    ):
        """Initialize Flash analyzer.

        Args:
            client: GeminiClient instance
            concurrency: Maximum concurrent API calls
            repository: Optional repository for fetching analysis history
        """
        self.client = client
        self.repository = repository
        self.semaphore = asyncio.Semaphore(concurrency)
        self._progress_count = 0
        self._total_count = 0
        self._progress_lock = asyncio.Lock()
        self._source_context_cache: dict[str, str] = {}

    async def analyze_items(self, items: list[CollectedItem]) -> list[FlashAnalysisResult]:
        """Analyze multiple items in parallel.

        Args:
            items: List of collected items to analyze

        Returns:
            List of analysis results (may contain exceptions for failed items)
        """
        if not items:
            return []

        self._progress_count = 0
        self._total_count = len(items)
        logger.info("Starting flash analysis", total_items=self._total_count)

        # Prefetch history context for each unique source
        await self._prefetch_source_contexts(items)

        tasks = [self._analyze_single(item) for item in items]
        return await asyncio.gather(*tasks, return_exceptions=True)

    async def _prefetch_source_contexts(self, items: list[CollectedItem]) -> None:
        """Prefetch analysis history for all unique sources.

        Args:
            items: List of items to analyze
        """
        if not self.repository:
            return

        # Get unique sources
        sources = set(item.source for item in items)

        for source in sources:
            try:
                summaries = await self.repository.get_recent_analysis_summaries(
                    source=source,
                    days=7,
                    limit=5,
                )
                if summaries:
                    # Create context string from recent summaries
                    context = "\n".join(f"- {s}" for s in summaries[:3])
                    self._source_context_cache[source] = context
                    logger.debug(
                        "Loaded analysis history",
                        source=source,
                        summary_count=len(summaries),
                    )
            except Exception as e:
                logger.warning(
                    "Failed to load analysis history",
                    source=source,
                    error=str(e),
                )

    async def _analyze_single(self, item: CollectedItem) -> FlashAnalysisResult:
        """Analyze a single item.

        Args:
            item: Collected item to analyze

        Returns:
            FlashAnalysisResult with analysis data

        Raises:
            ValueError: If JSON response is invalid
            KeyError: If required fields are missing
            Exception: If API call fails
        """
        async with self.semaphore:
            # Get previous context for this source (if available)
            previous_context = self._source_context_cache.get(item.source)

            prompt = build_flash_prompt(item, previous_context=previous_context)
            response = await self.client.generate(prompt)

            try:
                json_str = extract_json_from_response(response)
                data = json.loads(json_str)
            except (json.JSONDecodeError, ValueError) as e:
                await self._update_progress()
                raise ValueError(f"Invalid JSON response: {e}") from e

            result = FlashAnalysisResult(
                category=data["category"],
                importance_score=data["importance_score"],
                keywords=data["keywords"],
                flash_summary=data["flash_summary"],
                is_must_read=data["is_must_read"],
                confidence=data["confidence"]
            )

            # Save to analysis history for future context
            await self._save_to_history(item, result)

            await self._update_progress()
            return result

    async def _save_to_history(
        self,
        item: CollectedItem,
        result: FlashAnalysisResult,
    ) -> None:
        """Save analysis result to history.

        Args:
            item: Original collected item
            result: Analysis result to save
        """
        if not self.repository:
            return

        try:
            await self.repository.save_analysis_history(
                source=item.source,
                source_id=item.source_id,
                flash_summary=result.flash_summary,
                keywords=result.keywords,
            )
        except Exception as e:
            # Don't fail the analysis if history save fails
            logger.warning(
                "Failed to save analysis history",
                source_id=item.source_id,
                error=str(e),
            )

    async def _update_progress(self) -> None:
        """Update and log progress."""
        async with self._progress_lock:
            self._progress_count += 1
            if self._progress_count % 10 == 0 or self._progress_count == self._total_count:
                pct = (self._progress_count / self._total_count) * 100
                logger.info(
                    "Analysis progress",
                    completed=self._progress_count,
                    total=self._total_count,
                    percent=f"{pct:.0f}%"
                )
