"""Slack webhook reporter."""

import httpx
from typing import Any

from src.reporters.base import BaseReporter, ProReport, MustReadItem
from src.reporters.formatters.slack_fmt import SlackFormatter
from src.utils.logging import get_logger

logger = get_logger(__name__)


class SlackReporter(BaseReporter):
    """Reporter that sends messages via Slack webhook."""

    def __init__(self, webhook_url: str) -> None:
        """Initialize the Slack reporter.

        Args:
            webhook_url: Slack incoming webhook URL.
        """
        self.webhook_url = webhook_url
        self.client = httpx.AsyncClient()

    def get_name(self) -> str:
        """Get reporter name."""
        return "slack"

    async def send_report(self, report: ProReport) -> bool:
        """Send report (alias for send_main_report)."""
        return await self.send_main_report(report)

    async def send_main_report(self, report: ProReport) -> bool:
        """Send the main report to Slack.

        Args:
            report: The generated report.

        Returns:
            True if sent successfully, False otherwise.
        """
        try:
            blocks = SlackFormatter.format_main_report(report)
            return await self._send_blocks(blocks)
        except Exception as e:
            logger.error("Failed to send main report to Slack", error=str(e))
            return False

    async def send_must_read_links(self, items: list[MustReadItem]) -> bool:
        """Send must-read links to Slack.

        Args:
            items: List of must-read items.

        Returns:
            True if sent successfully, False otherwise.
        """
        if not items:
            logger.info("No must-read items to send")
            return True

        try:
            blocks = SlackFormatter.format_must_read_links(items)
            return await self._send_blocks(blocks)
        except Exception as e:
            logger.error("Failed to send must-read links to Slack", error=str(e))
            return False

    async def _send_blocks(self, blocks: list[dict[str, Any]]) -> bool:
        """Send blocks to Slack webhook.

        Args:
            blocks: Slack Block Kit blocks.

        Returns:
            True if sent successfully.
        """
        # Slack has a limit of 50 blocks per message
        MAX_BLOCKS = 50

        async with httpx.AsyncClient() as client:
            for i in range(0, len(blocks), MAX_BLOCKS):
                chunk = blocks[i:i + MAX_BLOCKS]
                payload = {"blocks": chunk}

                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=30.0,
                )

                if response.status_code != 200:
                    logger.error(
                        "Slack webhook failed",
                        status_code=response.status_code,
                        response=response.text,
                    )
                    return False

        logger.info("Successfully sent message to Slack", block_count=len(blocks))
        return True
