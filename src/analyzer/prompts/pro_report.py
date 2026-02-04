"""Pro report generation prompts."""

from typing import Any


# Anti-repetition guidelines to prevent similar reports
ANTI_REPETITION_GUIDELINES = """
## 차별화 필수 규칙

### 시간적 맥락 활용
- 오늘 vs 어제: 갑자기 변한 것에 집중
- 오늘 vs 지난주: 패턴 변화 식별
- 수치 변화는 반드시 % 또는 절대값으로 명시

### 금지 표현 (절대 사용 금지)
- "여전히...", "계속해서...", "앞으로도..."
- "중요하다", "주목할 만하다" (구체적 이유 없이)
- 일반론적 분석, 뻔한 결론
- 이전 리포트와 동일한 문장 구조

### 필수 태그 (해당 시 반드시 사용)
- 🆕 처음 등장: 이전에 없던 주제/키워드
- 🔄 트렌드 반전: 방향이 바뀐 것
- 📈 급부상: 갑작스러운 관심 증가 (전일 대비 50% 이상)
- ⚠️ 주의 필요: 새로운 위험 요소

### 구체성 요구사항
- 모든 인사이트에 "왜 오늘인가?" 답변 필수
- 숫자/데이터 기반 주장만 허용
- 추상적 예측 대신 구체적 시그널 제시
"""


def build_pro_report_prompt(
    analysis_results: list[dict[str, Any]],
    trend_data: dict[str, Any] | None,
    previous_summaries: list[str] | None = None,
) -> str:
    """Build prompt for Pro-level comprehensive report.

    Args:
        analysis_results: List of Flash analysis results
        trend_data: Optional trend snapshot data
        previous_summaries: Optional list of recent report summaries to avoid repetition

    Returns:
        Formatted prompt for Gemini Pro
    """
    # Format analysis results
    results_text = "\n\n".join([
        f"## {i+1}. {result['title']}\n"
        f"- Source: {result['source']}\n"
        f"- Category: {result['category']}\n"
        f"- Importance: {result['importance_score']}/10\n"
        f"- Keywords: {', '.join(result['keywords'])}\n"
        f"- Summary: {result['flash_summary']}\n"
        f"- Must Read: {result['is_must_read']}"
        for i, result in enumerate(analysis_results)
    ])

    # Format trend data if available
    trend_context = ""
    if trend_data:
        # Handle both dict and TrendComparison dataclass
        if hasattr(trend_data, 'new_keywords'):
            # TrendComparison dataclass
            new_kw = ', '.join(trend_data.new_keywords) if trend_data.new_keywords else 'None'
            persistent_kw = ', '.join(trend_data.persistent_keywords) if trend_data.persistent_keywords else 'None'
            trend_context = f"""

## Trend Context (vs Previous Period)
- New Keywords: {new_kw}
- Persistent Keywords: {persistent_kw}
- Rising Categories: {len(trend_data.rising_categories)} categories trending up
- Declining Categories: {len(trend_data.declining_categories)} categories trending down
"""
        elif isinstance(trend_data, dict):
            # Dict format
            trend_context = f"""

## Trend Context
- Timestamp: {trend_data.get('timestamp', 'N/A')}
- Category Distribution: {trend_data.get('category_distribution', {})}
- Trending Keywords: {', '.join(trend_data.get('trending_keywords', []))}
"""

    # Build previous summaries context
    previous_context = ""
    if previous_summaries:
        summaries_text = "\n".join(f"- {s}" for s in previous_summaries[:3])
        previous_context = f"""
## 이전 리포트 요약 (중복 피하기)
{summaries_text}

위 요약과 겹치는 표현/인사이트를 피하고, 새로운 관점을 제시하세요.
"""

    return f"""You are a senior blockchain technology analyst preparing a comprehensive daily report.

# Flash Analysis Results
{results_text}
{trend_context}
{previous_context}
{ANTI_REPETITION_GUIDELINES}

# Task
Generate a comprehensive Pro-level analysis report in JSON format with the following structure:

{{
    "trend_analysis": {{
        "rising_categories": [
            {{"category": "string", "change": "string", "reason": "string"}}
        ],
        "declining_categories": [
            {{"category": "string", "change": "string", "reason": "string"}}
        ],
        "new_keywords": ["string"],
        "persistent_topics": ["string"]
    }},
    "insights": [
        {{
            "title": "string",
            "description": "string",
            "importance": "critical|high|medium",
            "action_item": "string or null"
        }}
    ],
    "must_read_details": [
        {{
            "title": "string",
            "why_important": "string",
            "key_takeaways": ["string"],
            "action_recommendation": "string"
        }}
    ],
    "weekly_outlook": {{
        "emerging_topics": ["string"],
        "recommended_learning": ["string"]
    }},
    "action_items": [
        {{
            "priority": "high|medium|low",
            "task": "string",
            "deadline": "string"
        }}
    ],
    "executive_summary_ko": "string (Korean executive summary, 3-5 sentences)"
}}

# Analysis Guidelines
1. **Trend Analysis**: Identify rising/declining categories based on frequency and importance
2. **Insights**: Extract strategic insights that go beyond individual articles - use 🆕🔄📈⚠️ tags
3. **Must-Read Details**: For articles marked must_read=True, explain why they matter TODAY specifically
4. **Weekly Outlook**: Project what topics will be important - with concrete signals, not speculation
5. **Action Items**: Specific, actionable recommendations with priorities and clear deadlines
6. **Executive Summary (Korean)**: High-level summary emphasizing WHAT'S NEW and WHAT CHANGED

CRITICAL: Apply 차별화 필수 규칙 above. Avoid repetitive language and generic insights.

Return ONLY valid JSON, no additional text.
"""


def format_flash_results_for_prompt(results: list[dict[str, Any]]) -> str:
    """Format Flash analysis results for inclusion in prompt.

    Args:
        results: List of Flash analysis results

    Returns:
        Formatted text representation
    """
    return "\n\n".join([
        f"**{result['title']}**\n"
        f"Category: {result['category']} | "
        f"Importance: {result['importance_score']}/10\n"
        f"Keywords: {', '.join(result['keywords'])}\n"
        f"Summary: {result['flash_summary']}"
        for result in results
    ])
