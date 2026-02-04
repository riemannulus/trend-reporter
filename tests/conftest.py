"""Pytest fixtures and configuration."""

import asyncio
from collections.abc import AsyncGenerator, Generator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
import aiosqlite


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_db_path(tmp_path: Path) -> Path:
    """Provide temporary database path."""
    return tmp_path / "test_collector.db"


@pytest_asyncio.fixture
async def test_db(test_db_path: Path) -> AsyncGenerator[aiosqlite.Connection, None]:
    """Provide initialized test database connection."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        await init_database(db)
        yield db


@pytest.fixture
def sample_rss_item() -> dict[str, Any]:
    """Sample RSS feed item for testing."""
    return {
        "title": "zkVM Performance Breakthrough",
        "link": "https://example.com/zkvm-article",
        "summary": "New zkVM achieves 10x faster proof generation...",
        "published": "2024-01-15T10:00:00Z",
        "id": "https://example.com/zkvm-article",
    }


@pytest.fixture
def sample_github_release() -> dict[str, Any]:
    """Sample GitHub release for testing."""
    return {
        "tag_name": "v1.14.0",
        "name": "go-ethereum v1.14.0",
        "body": "## Breaking Changes\n- RPC API changes...",
        "html_url": "https://github.com/ethereum/go-ethereum/releases/tag/v1.14.0",
        "published_at": "2024-01-15T08:00:00Z",
    }


@pytest.fixture
def sample_flash_analysis() -> dict[str, Any]:
    """Sample Flash analysis result."""
    return {
        "category": "zk",
        "importance_score": 9,
        "keywords": ["zkVM", "proof generation", "RISC Zero"],
        "flash_summary": "zkVM 증명 생성 속도 10배 향상",
        "is_must_read": True,
        "confidence": 0.95,
    }


@pytest.fixture
def sample_pro_report() -> dict[str, Any]:
    """Sample Pro report result."""
    return {
        "trend_analysis": {
            "rising_categories": [
                {"category": "zk", "change": "+40%", "reason": "zkVM 경쟁 심화"}
            ],
            "declining_categories": [],
            "new_keywords": ["zkVM", "parallel EVM"],
            "persistent_topics": ["data availability"],
        },
        "insights": [
            {
                "title": "zkVM 성능 경쟁 본격화",
                "description": "RISC Zero, SP1 간 경쟁이 치열해짐",
                "importance": "high",
                "action_item": "zkVM 벤치마크 비교 필수",
            }
        ],
        "must_read_details": [],
        "weekly_outlook": {
            "emerging_topics": ["parallel EVM"],
            "recommended_learning": ["zkVM 아키텍처"],
        },
        "action_items": [],
        "executive_summary_ko": "이번 주 ZK 분야 관심 급증...",
    }
