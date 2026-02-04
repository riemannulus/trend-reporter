"""Flash analysis prompt builder."""

from src.collectors.base import CollectedItem


# Novelty focus instructions for diverse analysis
NOVELTY_FOCUS = """
## 분석 우선순위 (참신성 중심)
1. 이 콘텐츠에서 **완전히 새로운 것**은 무엇인가?
2. 기존 트렌드와 **다른 방향**을 제시하는 부분은?
3. **예상 밖의 요소**나 반전이 있는가?

### 요약 작성 시 주의사항
- 일반적인 설명 대신 **구체적인 변화/발전** 중심
- "~에 대한 내용" 식의 피상적 요약 금지
- 기술적 세부사항과 수치 포함
"""


def build_flash_prompt(
    item: CollectedItem,
    previous_context: str | None = None,
) -> str:
    """Build prompt for Flash analysis.

    Args:
        item: Collected item to analyze
        previous_context: Optional summary of previous analyses for same source

    Returns:
        Formatted prompt string
    """
    # Build previous analysis context if available
    history_section = ""
    if previous_context:
        history_section = f"""
## 이전 분석 참고 (중복 관점 피하기)
{previous_context}

위 내용과 다른 새로운 관점에서 분석하세요.
"""

    return f"""You are a blockchain technology expert analyzing technical content.
{NOVELTY_FOCUS}
{history_section}
Analyze the following article and provide a quick assessment:

**Title:** {item.title}
**Source:** {item.source}
**URL:** {item.url}
**Published:** {item.published_at.isoformat()}
**Content:**
{item.content[:2000]}

Provide your analysis in JSON format with these fields:
- category: One of [consensus, security, scalability, defi, infrastructure, cryptography, smart-contracts, other]
- importance_score: Integer 0-100 (technical significance for blockchain engineers)
- keywords: List of 3-5 key technical terms (prioritize NEW terms not seen in previous analyses)
- flash_summary: 1-2 sentence technical summary (focus on WHAT'S NEW, avoid generic descriptions)
- is_must_read: Boolean (true if score >= 80)
- confidence: Float 0-1 (your confidence in this assessment)

Respond with ONLY the JSON object, no additional text."""
