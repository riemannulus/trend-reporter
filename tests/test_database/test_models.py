"""Tests for database models and schema initialization."""

import pytest
import aiosqlite
from pathlib import Path


@pytest.mark.asyncio
async def test_init_database_creates_items_table(test_db_path: Path) -> None:
    """Test that init_database creates items table with correct schema."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        await init_database(db)

        # Verify items table exists
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='items'"
        )
        result = await cursor.fetchone()
        assert result is not None
        assert result[0] == "items"

        # Verify columns
        cursor = await db.execute("PRAGMA table_info(items)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]

        expected_columns = [
            "id", "source", "source_id", "url", "title", "content",
            "published_at", "collected_at", "category", "importance_score",
            "keywords", "is_must_read", "flash_summary", "analyzed_at",
            "pro_summary_ko", "reading_reason", "action_items",
            "sent_telegram", "sent_slack", "sent_at"
        ]

        for col in expected_columns:
            assert col in column_names, f"Column {col} not found in items table"


@pytest.mark.asyncio
async def test_init_database_creates_trend_snapshots_table(test_db_path: Path) -> None:
    """Test that init_database creates trend_snapshots table."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        await init_database(db)

        # Verify trend_snapshots table exists
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='trend_snapshots'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Verify columns
        cursor = await db.execute("PRAGMA table_info(trend_snapshots)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]

        expected_columns = [
            "id", "snapshot_date", "report_type", "category_counts",
            "keyword_frequencies", "total_items", "must_read_count",
            "avg_importance", "trend_insights", "weekly_comparison", "created_at"
        ]

        for col in expected_columns:
            assert col in column_names


@pytest.mark.asyncio
async def test_init_database_creates_must_read_queue_table(test_db_path: Path) -> None:
    """Test that init_database creates must_read_queue table."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        await init_database(db)

        # Verify must_read_queue table exists
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='must_read_queue'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Verify columns
        cursor = await db.execute("PRAGMA table_info(must_read_queue)")
        columns = await cursor.fetchall()
        column_names = [col[1] for col in columns]

        expected_columns = [
            "id", "item_id", "report_date", "rank",
            "link_sent_telegram", "link_sent_slack"
        ]

        for col in expected_columns:
            assert col in column_names


@pytest.mark.asyncio
async def test_init_database_creates_indexes(test_db_path: Path) -> None:
    """Test that init_database creates required indexes."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        await init_database(db)

        # Verify indexes exist
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"
        )
        indexes = await cursor.fetchall()
        index_names = [idx[0] for idx in indexes]

        expected_indexes = [
            "idx_published", "idx_category",
            "idx_importance", "idx_must_read",
            "idx_snapshot_date"
        ]

        for idx in expected_indexes:
            assert idx in index_names, f"Index {idx} not found"


@pytest.mark.asyncio
async def test_init_database_idempotent(test_db_path: Path) -> None:
    """Test that init_database can be called multiple times safely."""
    from src.database.models import init_database

    async with aiosqlite.connect(test_db_path) as db:
        # Call twice - should not raise error
        await init_database(db)
        await init_database(db)

        # Verify tables still exist
        cursor = await db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        tables = await cursor.fetchall()
        table_names = [t[0] for t in tables]

        assert "items" in table_names
        assert "trend_snapshots" in table_names
        assert "must_read_queue" in table_names
