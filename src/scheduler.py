"""Report scheduler using APScheduler."""

from typing import TYPE_CHECKING

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

if TYPE_CHECKING:
    from src.main import Orchestrator
    from src.utils.config import Settings

logger = structlog.get_logger()


class ReportScheduler:
    """Scheduler for automated report generation."""

    def __init__(
        self,
        orchestrator: "Orchestrator",
        settings: "Settings | None" = None,
        timezone: str = "Asia/Seoul",
    ) -> None:
        """Initialize scheduler with orchestrator and settings.

        Args:
            orchestrator: Orchestrator instance to run reports
            settings: Optional Settings instance for schedule configuration
            timezone: Fallback timezone if settings not provided (default: Asia/Seoul)
        """
        self.settings = settings
        effective_timezone = settings.timezone if settings else timezone
        self.scheduler = AsyncIOScheduler(timezone=effective_timezone)
        self.orchestrator = orchestrator
        self.timezone = effective_timezone

    def setup(self) -> None:
        """Setup scheduled jobs for morning and evening reports based on settings."""
        # Get schedule times from settings or use defaults
        morning_hour = self.settings.morning_report_hour if self.settings else 9
        morning_minute = self.settings.morning_report_minute if self.settings else 0
        morning_enabled = self.settings.morning_report_enabled if self.settings else True

        evening_hour = self.settings.evening_report_hour if self.settings else 18
        evening_minute = self.settings.evening_report_minute if self.settings else 0
        evening_enabled = self.settings.evening_report_enabled if self.settings else True

        # Morning report
        if morning_enabled:
            self.scheduler.add_job(
                self.orchestrator.run_report,
                CronTrigger(hour=morning_hour, minute=morning_minute),
                kwargs={"report_type": "morning"},
                id="morning_report",
            )
            logger.info(
                "Morning report scheduled",
                time=f"{morning_hour:02d}:{morning_minute:02d}",
                timezone=self.timezone,
            )
        else:
            logger.info("Morning report disabled")

        # Evening report
        if evening_enabled:
            self.scheduler.add_job(
                self.orchestrator.run_report,
                CronTrigger(hour=evening_hour, minute=evening_minute),
                kwargs={"report_type": "evening"},
                id="evening_report",
            )
            logger.info(
                "Evening report scheduled",
                time=f"{evening_hour:02d}:{evening_minute:02d}",
                timezone=self.timezone,
            )
        else:
            logger.info("Evening report disabled")

    def start(self) -> None:
        """Start the scheduler."""
        self.scheduler.start()

    def stop(self, wait: bool = True) -> None:
        """Stop the scheduler.

        Args:
            wait: Whether to wait for running jobs to complete (default: True)
        """
        self.scheduler.shutdown(wait=wait)
