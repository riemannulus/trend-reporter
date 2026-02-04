"""Telegram reporter implementation."""

from aiogram import Bot

from src.reporters.base import BaseReporter, ProReport, MustReadItem
from src.reporters.formatters.telegram_fmt import TelegramFormatter


class TelegramReporter(BaseReporter):
    """Telegram reporter for sending analysis reports."""

    def __init__(self, bot_token: str, chat_id: str):
        """Initialize Telegram reporter.

        Args:
            bot_token: Telegram bot token
            chat_id: Target chat ID
        """
        self.bot = Bot(token=bot_token)
        self.chat_id = chat_id

    def get_name(self) -> str:
        """Get reporter name."""
        return "telegram"

    async def send_report(self, report: ProReport) -> bool:
        """Send report (alias for send_main_report)."""
        return await self.send_main_report(report)

    async def send_main_report(self, report: ProReport) -> bool:
        """Send main daily report to Telegram.

        Args:
            report: ProReport object containing analysis results

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Format the report
            message = TelegramFormatter.format_main_report(report)

            # Split if too long
            chunks = TelegramFormatter.split_message(message, max_length=4096)

            # Send all chunks
            for chunk in chunks:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=chunk,
                    parse_mode="Markdown",
                )

            return True

        except Exception as e:
            # Log error and return False
            print(f"Error sending main report: {e}")
            return False

    async def send_must_read_links(self, items: list[MustReadItem]) -> bool:
        """Send must-read links to Telegram.

        Args:
            items: List of MustReadItem objects

        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Format the links
            message = TelegramFormatter.format_must_read_links(items)

            # Split if too long
            chunks = TelegramFormatter.split_message(message, max_length=4096)

            # Send all chunks
            for chunk in chunks:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=chunk,
                    parse_mode="Markdown",
                )

            return True

        except Exception as e:
            # Log error and return False
            print(f"Error sending must-read links: {e}")
            return False

    async def close(self) -> None:
        """Close the bot session to clean up resources."""
        await self.bot.session.close()
