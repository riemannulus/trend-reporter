"""Telegram message formatter."""

import re

from src.reporters.base import ProReport, MustReadItem


class TelegramFormatter:
    """Formatter for Telegram messages."""

    @staticmethod
    def escape_markdown(text: str) -> str:
        """Escape special Markdown characters for Telegram.

        Args:
            text: Raw text to escape

        Returns:
            Escaped text safe for Telegram Markdown
        """
        if not text:
            return ""
        # Escape special characters for Telegram MarkdownV1
        # Characters to escape: _ * ` [
        escape_chars = r"_*`["
        return re.sub(f"([{re.escape(escape_chars)}])", r"\\\1", text)

    @staticmethod
    def format_main_report(report: ProReport) -> str:
        """Format main report for Telegram.

        Args:
            report: ProReport object

        Returns:
            Formatted Markdown string
        """
        lines = []

        # Header
        lines.append("📊 *일간 블록체인 트렌드 리포트*")
        lines.append("")

        # Executive Summary
        if report.executive_summary_ko:
            lines.append("*📝 요약*")
            lines.append(TelegramFormatter.escape_markdown(report.executive_summary_ko))
            lines.append("")

        # Trend Analysis
        lines.append("*📈 트렌드 분석*")
        lines.append("")

        # Handle both dict and object access for trend_analysis
        trend = report.trend_analysis
        if isinstance(trend, dict):
            rising = trend.get("rising_categories", [])
            declining = trend.get("declining_categories", [])
            new_kw = trend.get("new_keywords", [])
            persistent = trend.get("persistent_topics", [])
        else:
            rising = getattr(trend, "rising_categories", []) or []
            declining = getattr(trend, "declining_categories", []) or []
            new_kw = getattr(trend, "new_keywords", []) or []
            persistent = getattr(trend, "persistent_topics", []) or []

        esc = TelegramFormatter.escape_markdown

        if rising:
            lines.append("*상승 카테고리:*")
            for cat in rising:
                if isinstance(cat, dict):
                    lines.append(f"• {esc(cat['category'])}: {esc(str(cat['change']))} - {esc(cat.get('reason', ''))}")
                else:
                    lines.append(f"• {esc(str(cat))}")
            lines.append("")

        if declining:
            lines.append("*하락 카테고리:*")
            for cat in declining:
                if isinstance(cat, dict):
                    lines.append(f"• {esc(cat['category'])}: {esc(str(cat['change']))} - {esc(cat.get('reason', ''))}")
                else:
                    lines.append(f"• {esc(str(cat))}")
            lines.append("")

        if new_kw:
            escaped_kw = [esc(kw) for kw in new_kw]
            lines.append(f"*새로운 키워드:* {', '.join(escaped_kw)}")
            lines.append("")

        if persistent:
            escaped_topics = [esc(t) for t in persistent]
            lines.append(f"*지속 주제:* {', '.join(escaped_topics)}")
            lines.append("")

        # Insights
        if report.insights:
            lines.append("*💡 주요 인사이트*")
            lines.append("")
            for insight in report.insights:
                # Handle both dict and object access for insight
                if isinstance(insight, dict):
                    importance = insight.get("importance", "medium")
                    title = insight.get("title", "")
                    description = insight.get("description", "")
                    action_item = insight.get("action_item")
                else:
                    importance = getattr(insight, "importance", "medium") or "medium"
                    title = getattr(insight, "title", "")
                    description = getattr(insight, "description", "")
                    action_item = getattr(insight, "action_item", None)

                importance_emoji = {
                    "high": "🔴",
                    "critical": "🔴",
                    "medium": "🟡",
                    "low": "🟢",
                }.get(importance, "⚪")

                lines.append(f"{importance_emoji} *{esc(title)}*")
                lines.append(f"  {esc(description)}")
                if action_item:
                    lines.append(f"  📌 액션: {esc(action_item)}")
                lines.append("")

        # Weekly Outlook
        if report.weekly_outlook:
            lines.append("*🔮 오늘의 전망*")
            lines.append("")

            if report.weekly_outlook.get("emerging_topics"):
                escaped_topics = [esc(t) for t in report.weekly_outlook['emerging_topics']]
                lines.append(f"*주목할 주제:* {', '.join(escaped_topics)}")

            if report.weekly_outlook.get("recommended_learning"):
                escaped_learning = [esc(t) for t in report.weekly_outlook['recommended_learning']]
                lines.append(f"*학습 추천:* {', '.join(escaped_learning)}")
            lines.append("")

        # Action Items
        if report.action_items:
            lines.append("*✅ 액션 아이템*")
            for item in report.action_items:
                if isinstance(item, dict):
                    priority = item.get("priority", "")
                    task = item.get("task", "")
                    deadline = item.get("deadline", "")
                    priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(priority, "⚪")
                    line = f"• {priority_emoji} {esc(task)}"
                    if deadline:
                        line += f" (기한: {esc(deadline)})"
                    lines.append(line)
                elif isinstance(item, str):
                    lines.append(f"• {esc(item)}")
                else:
                    lines.append(f"• {esc(str(item))}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def format_must_read_links(items: list[MustReadItem]) -> str:
        """Format must-read links for Telegram.

        Args:
            items: List of MustReadItem objects

        Returns:
            Formatted Markdown string
        """
        lines = []
        esc = TelegramFormatter.escape_markdown

        lines.append("📚 *필독 링크*")
        lines.append("")

        for item in items:
            # Importance stars
            stars = "⭐" * min(item.importance_score, 10)

            lines.append(f"*{esc(item.title)}*")
            lines.append(f"{stars} (중요도: {item.importance_score}/10)")
            lines.append(f"📁 카테고리: {esc(item.category)}")
            lines.append(f"📝 {esc(item.flash_summary)}")
            lines.append(f"🔗 {item.link}")

            if item.keywords:
                escaped_kw = [esc(kw) for kw in item.keywords]
                lines.append(f"🏷️ {', '.join(escaped_kw)}")

            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def split_message(text: str, max_length: int = 4096) -> list[str]:
        """Split long message into chunks respecting Telegram's limit.

        Args:
            text: Message text to split
            max_length: Maximum length per chunk (default: 4096)

        Returns:
            List of message chunks
        """
        if len(text) <= max_length:
            return [text]

        chunks = []
        lines = text.split("\n")
        current_chunk = []
        current_length = 0

        for line in lines:
            line_length = len(line) + 1  # +1 for newline

            if current_length + line_length > max_length:
                # Save current chunk
                if current_chunk:
                    chunks.append("\n".join(current_chunk))
                    current_chunk = []
                    current_length = 0

                # If single line is too long, split it
                if line_length > max_length:
                    for i in range(0, len(line), max_length):
                        chunks.append(line[i : i + max_length])
                else:
                    current_chunk.append(line)
                    current_length = line_length
            else:
                current_chunk.append(line)
                current_length += line_length

        # Add remaining chunk
        if current_chunk:
            chunks.append("\n".join(current_chunk))

        return chunks
