"""Must-read article analysis prompts."""

from typing import Any
from src.collectors.base import CollectedItem


def build_must_read_prompt(
    item: CollectedItem,
    flash_result: dict[str, Any],
) -> str:
    """Build prompt for deep analysis of must-read article.

    Args:
        item: Original collected item
        flash_result: Flash analysis result

    Returns:
        Formatted prompt for deep analysis
    """
    return f"""You are a senior blockchain technology analyst performing deep analysis on a must-read article.

# Article Information
- **Title**: {item.title}
- **Source**: {item.source}
- **URL**: {item.url}
- **Published**: {item.published_at}

# Flash Analysis Context
- **Category**: {flash_result.get('category', 'N/A')}
- **Importance Score**: {flash_result.get('importance_score', 'N/A')}/10
- **Keywords**: {', '.join(flash_result.get('keywords', []))}
- **Flash Summary**: {flash_result.get('flash_summary', 'N/A')}

# Article Content
{item.content or 'Content not available'}

# Task
Perform a comprehensive deep analysis and return a JSON response with the following structure:

{{
    "title": "string (article title)",
    "why_important": "string (detailed explanation of why this article is critically important)",
    "key_takeaways": ["string", "string", "string"],
    "technical_details": "string (detailed technical breakdown)",
    "action_recommendation": "string (specific action readers should take)",
    "related_resources": ["url1", "url2"]
}}

# Analysis Guidelines
1. **Why Important**: Explain the strategic significance and potential impact on the industry
2. **Key Takeaways**: Extract 3-5 most important points that readers must understand
3. **Technical Details**: Provide technical depth - explain how it works, not just what it does
4. **Action Recommendation**: Give specific, actionable advice (e.g., "Review their implementation", "Compare with X")
5. **Related Resources**: Suggest documentation, papers, or tools for deeper learning

Be thorough and technical. This is for experienced professionals who need depth, not summaries.

Return ONLY valid JSON, no additional text.
"""


def format_must_read_for_report(analysis: dict[str, Any]) -> str:
    """Format must-read analysis for inclusion in report.

    Args:
        analysis: MustReadAnalysis as dict

    Returns:
        Formatted markdown text
    """
    takeaways = "\n".join([f"- {t}" for t in analysis['key_takeaways']])
    resources = "\n".join([f"- {r}" for r in analysis['related_resources']])

    return f"""## {analysis['title']}

**Why This Matters**
{analysis['why_important']}

**Key Takeaways**
{takeaways}

**Technical Details**
{analysis['technical_details']}

**Action Recommendation**
{analysis['action_recommendation']}

**Related Resources**
{resources}
"""
