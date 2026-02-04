"""Slack Block Kit formatter for reports."""

from typing import Any

from src.reporters.base import ProReport, MustReadItem


class SlackFormatter:
    """Formatter for Slack Block Kit messages."""

    @staticmethod
    def format_main_report(report: ProReport) -> list[dict[str, Any]]:
        """Format the main report as Slack blocks."""
        blocks: list[dict[str, Any]] = []

        # Header
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "📊 블록체인 기술 트렌드 리포트",
                "emoji": True
            }
        })

        # Context (date)
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"분석 by Gemini 3 Pro"
                }
            ]
        })

        blocks.append({"type": "divider"})

        # Trend Analysis
        if report.trend_analysis:
            trend_text = "*📈 트렌드 변화*\n"

            for cat in report.trend_analysis.rising_categories:
                trend_text += f"• {cat['category']} {cat['change']} ↑\n"

            for cat in report.trend_analysis.declining_categories:
                trend_text += f"• {cat['category']} {cat['change']} ↓\n"

            if report.trend_analysis.new_keywords:
                new_keywords = report.trend_analysis.new_keywords
                trend_text += f"\n*🆕 신규:* `{'` `'.join(new_keywords[:5])}`"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": trend_text}
            })

            blocks.append({"type": "divider"})

        # Insights
        if report.insights:
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "*💡 핵심 인사이트*"}
            })

            for i, insight in enumerate(report.insights[:3], 1):
                insight_text = f"*{i}. {insight.title}*\n"
                insight_text += insight.description
                if insight.action_item:
                    insight_text += f"\n→ _{insight.action_item}_"

                blocks.append({
                    "type": "section",
                    "text": {"type": "mrkdwn", "text": insight_text}
                })

            blocks.append({"type": "divider"})

        # Executive Summary
        if report.executive_summary_ko:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*📝 요약*\n{report.executive_summary_ko}"
                }
            })

        return blocks

    @staticmethod
    def format_must_read_links(items: list[MustReadItem]) -> list[dict[str, Any]]:
        """Format must-read items as Slack blocks with buttons."""
        blocks: list[dict[str, Any]] = []

        # Header
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🔗 필독 아티클",
                "emoji": True
            }
        })

        blocks.append({"type": "divider"})

        for i, item in enumerate(items[:10], 1):
            # Item section with button
            item_text = f"*{i}. {item.title}*\n"
            item_text += f"`{item.category}` ⭐️{item.importance_score}"

            if hasattr(item, 'reading_time') and item.reading_time:
                item_text += f" | ⏱️{item.reading_time}"

            if hasattr(item, 'why_read') and item.why_read:
                item_text += f"\n{item.why_read[:200]}"

            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": item_text}
            })

            # Add button as separate action block
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "읽기",
                            "emoji": True
                        },
                        "url": item.link,
                        "action_id": f"read-article-{i}"
                    }
                ]
            })

        # Footer
        blocks.append({"type": "divider"})
        blocks.append({
            "type": "context",
            "elements": [
                {"type": "mrkdwn", "text": f"총 {len(items)}건의 필독 아티클"}
            ]
        })

        return blocks

    @staticmethod
    def format_error(error_message: str) -> list[dict[str, Any]]:
        """Format an error message."""
        return [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"⚠️ *오류 발생*\n```{error_message}```"
                }
            }
        ]
