"""Pro Reporter - Stage 2 deep analysis and report generation."""

import json
import re
from dataclasses import dataclass
from typing import Any

from src.analyzer.gemini_client import GeminiClient
from src.analyzer.prompts.pro_report import build_pro_report_prompt
from src.analyzer.prompts.must_read import build_must_read_prompt
from src.collectors.base import CollectedItem


def extract_json_from_response(response: str) -> str:
    """Extract JSON object from LLM response that may contain extra text.

    Handles cases where the model returns:
    - JSON wrapped in markdown code blocks
    - Extra text before or after the JSON
    - Multiple JSON objects (takes the first complete one)

    Args:
        response: Raw response from LLM

    Returns:
        Extracted JSON string

    Raises:
        ValueError: If no valid JSON object found
    """
    # First, try to extract from markdown code block
    code_block_match = re.search(r'```(?:json)?\s*\n?([\s\S]*?)\n?```', response)
    if code_block_match:
        response = code_block_match.group(1).strip()

    # Find the first { and match it with its closing }
    start_idx = response.find('{')
    if start_idx == -1:
        raise ValueError("No JSON object found in response")

    # Count braces to find the matching closing brace
    brace_count = 0
    in_string = False
    escape_next = False
    end_idx = start_idx

    for i, char in enumerate(response[start_idx:], start=start_idx):
        if escape_next:
            escape_next = False
            continue

        if char == '\\' and in_string:
            escape_next = True
            continue

        if char == '"' and not escape_next:
            in_string = not in_string
            continue

        if in_string:
            continue

        if char == '{':
            brace_count += 1
        elif char == '}':
            brace_count -= 1
            if brace_count == 0:
                end_idx = i
                break

    if brace_count != 0:
        raise ValueError("Unbalanced braces in JSON response")

    return response[start_idx:end_idx + 1]


@dataclass
class TrendAnalysis:
    """Trend analysis across multiple dimensions."""

    rising_categories: list[dict[str, Any]]
    declining_categories: list[dict[str, Any]]
    new_keywords: list[str]
    persistent_topics: list[str]


@dataclass
class Insight:
    """Strategic insight with action recommendation."""

    title: str
    description: str
    importance: str  # 'critical', 'high', 'medium'
    action_item: str | None


@dataclass
class MustReadAnalysis:
    """Deep analysis of must-read article."""

    title: str
    why_important: str
    key_takeaways: list[str]
    technical_details: str
    action_recommendation: str
    related_resources: list[str]


@dataclass
class ProReport:
    """Complete Pro-level analysis report."""

    trend_analysis: TrendAnalysis
    insights: list[Insight]
    must_read_details: list[dict[str, Any]]
    weekly_outlook: dict[str, Any]
    action_items: list[dict[str, Any]]
    executive_summary_ko: str


class ProReporter:
    """Pro-level reporter using Gemini 3 Pro with deep thinking."""

    def __init__(self, client: GeminiClient):
        """Initialize ProReporter.

        Args:
            client: GeminiClient instance (should use gemini-3-pro-preview model)
        """
        self.client = client

    async def generate_report(
        self,
        analysis_results: list[dict[str, Any]],
        trend_data: dict[str, Any] | None,
        previous_summaries: list[str] | None = None,
    ) -> ProReport:
        """Generate comprehensive Pro report.

        Args:
            analysis_results: List of Flash analysis results
            trend_data: Optional trend snapshot data
            previous_summaries: Optional list of recent report summaries to avoid repetition

        Returns:
            ProReport with deep analysis

        Raises:
            ValueError: If response cannot be parsed
        """
        prompt = build_pro_report_prompt(
            analysis_results,
            trend_data,
            previous_summaries=previous_summaries,
        )

        response = await self.client.generate(
            prompt,
            max_output_tokens=8192,
        )

        try:
            json_str = extract_json_from_response(response)
            data = json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as e:
            raise ValueError(f"Failed to parse Pro report: {e}") from e

        # Parse trend analysis
        trend_data = data["trend_analysis"]
        trend_analysis = TrendAnalysis(
            rising_categories=trend_data["rising_categories"],
            declining_categories=trend_data["declining_categories"],
            new_keywords=trend_data["new_keywords"],
            persistent_topics=trend_data["persistent_topics"],
        )

        # Parse insights
        insights = [
            Insight(
                title=item["title"],
                description=item["description"],
                importance=item["importance"],
                action_item=item.get("action_item"),
            )
            for item in data["insights"]
        ]

        return ProReport(
            trend_analysis=trend_analysis,
            insights=insights,
            must_read_details=data["must_read_details"],
            weekly_outlook=data["weekly_outlook"],
            action_items=data["action_items"],
            executive_summary_ko=data["executive_summary_ko"],
        )

    async def analyze_must_read(
        self,
        item: CollectedItem,
        flash_result: dict[str, Any],
    ) -> MustReadAnalysis:
        """Perform deep analysis on must-read article.

        Args:
            item: Original collected item
            flash_result: Flash analysis result

        Returns:
            MustReadAnalysis with detailed breakdown

        Raises:
            ValueError: If response cannot be parsed
        """
        prompt = build_must_read_prompt(item, flash_result)

        response = await self.client.generate(prompt)

        try:
            json_str = extract_json_from_response(response)
            data = json.loads(json_str)
        except (json.JSONDecodeError, ValueError) as e:
            raise ValueError(f"Failed to parse must-read analysis: {e}") from e

        return MustReadAnalysis(
            title=data["title"],
            why_important=data["why_important"],
            key_takeaways=data["key_takeaways"],
            technical_details=data["technical_details"],
            action_recommendation=data["action_recommendation"],
            related_resources=data["related_resources"],
        )
