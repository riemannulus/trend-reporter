"""Tests for database repository layer."""

import json
from datetime import datetime, date
import pytest
import aiosqlite


@pytest.mark.asyncio
async def test_save_item_inserts_new_item(test_db: aiosqlite.Connection) -> None:
    """Test that save_item inserts a new item into database."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    item_data = {
        "source": "arxiv",
        "source_id": "2401.12345",
        "url": "https://arxiv.org/abs/2401.12345",
        "title": "Novel Consensus Algorithm",
        "content": "This paper presents...",
        "published_at": datetime(2024, 1, 15, 10, 0, 0),
        "category": "consensus",
        "importance_score": 8,
        "keywords": ["PoS", "BFT", "consensus"],
        "is_must_read": True,
        "flash_summary": "New consensus algorithm",
    }

    item_id = await repo.save_item(item_data)

    assert item_id is not None
    assert isinstance(item_id, int)
    assert item_id > 0

    # Verify item was saved
    cursor = await test_db.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    row = await cursor.fetchone()
    assert row is not None


@pytest.mark.asyncio
async def test_save_item_updates_existing_item_on_duplicate_source_id(
    test_db: aiosqlite.Connection
) -> None:
    """Test that save_item updates existing item when source_id matches."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Insert first item
    item_data = {
        "source": "arxiv",
        "source_id": "2401.12345",
        "url": "https://arxiv.org/abs/2401.12345",
        "title": "Original Title",
        "content": "Original content",
        "published_at": datetime(2024, 1, 15, 10, 0, 0),
    }

    item_id_1 = await repo.save_item(item_data)

    # Save again with same source_id but different data
    updated_data = {
        "source": "arxiv",
        "source_id": "2401.12345",  # Same source_id
        "url": "https://arxiv.org/abs/2401.12345",
        "title": "Updated Title",
        "content": "Updated content",
        "published_at": datetime(2024, 1, 15, 10, 0, 0),
        "importance_score": 9,
    }

    item_id_2 = await repo.save_item(updated_data)

    # Should return same ID
    assert item_id_2 == item_id_1

    # Verify data was updated
    cursor = await test_db.execute(
        "SELECT title, importance_score FROM items WHERE id = ?", (item_id_1,)
    )
    row = await cursor.fetchone()
    assert row[0] == "Updated Title"
    assert row[1] == 9


@pytest.mark.asyncio
async def test_get_items_since_returns_recent_items(
    test_db: aiosqlite.Connection
) -> None:
    """Test that get_items_since returns items published after given datetime."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Insert items with different dates
    old_item = {
        "source": "blog",
        "source_id": "old-post",
        "url": "https://example.com/old",
        "title": "Old Post",
        "published_at": datetime(2024, 1, 1, 10, 0, 0),
    }

    new_item = {
        "source": "blog",
        "source_id": "new-post",
        "url": "https://example.com/new",
        "title": "New Post",
        "published_at": datetime(2024, 1, 20, 10, 0, 0),
    }

    await repo.save_item(old_item)
    await repo.save_item(new_item)

    # Get items since Jan 15
    cutoff_date = datetime(2024, 1, 15, 0, 0, 0)
    items = await repo.get_items_since(cutoff_date)

    assert len(items) == 1
    assert items[0]["title"] == "New Post"


@pytest.mark.asyncio
async def test_get_unanalyzed_items_returns_items_without_analysis(
    test_db: aiosqlite.Connection
) -> None:
    """Test that get_unanalyzed_items returns only items without analyzed_at."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Analyzed item
    analyzed_item = {
        "source": "arxiv",
        "source_id": "analyzed-1",
        "url": "https://example.com/analyzed",
        "title": "Analyzed Paper",
        "analyzed_at": datetime.now(),
    }

    # Unanalyzed item
    unanalyzed_item = {
        "source": "arxiv",
        "source_id": "unanalyzed-1",
        "url": "https://example.com/unanalyzed",
        "title": "Unanalyzed Paper",
    }

    await repo.save_item(analyzed_item)
    await repo.save_item(unanalyzed_item)

    items = await repo.get_unanalyzed_items()

    assert len(items) == 1
    assert items[0]["title"] == "Unanalyzed Paper"


@pytest.mark.asyncio
async def test_update_analysis_sets_flash_analysis_fields(
    test_db: aiosqlite.Connection
) -> None:
    """Test that update_analysis updates analysis fields."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Create item
    item_data = {
        "source": "blog",
        "source_id": "test-post",
        "url": "https://example.com/test",
        "title": "Test Post",
    }

    item_id = await repo.save_item(item_data)

    # Update with analysis
    analysis_result = {
        "category": "zk",
        "importance_score": 9,
        "keywords": ["zkVM", "RISC Zero"],
        "is_must_read": True,
        "flash_summary": "zkVM breakthrough",
    }

    await repo.update_analysis(item_id, analysis_result)

    # Verify update
    cursor = await test_db.execute(
        "SELECT category, importance_score, keywords, is_must_read, analyzed_at "
        "FROM items WHERE id = ?",
        (item_id,)
    )
    row = await cursor.fetchone()

    assert row[0] == "zk"
    assert row[1] == 9
    assert json.loads(row[2]) == ["zkVM", "RISC Zero"]
    assert row[3] == 1  # SQLite boolean as integer
    assert row[4] is not None  # analyzed_at should be set


@pytest.mark.asyncio
async def test_get_must_read_items_returns_must_reads_for_date(
    test_db: aiosqlite.Connection
) -> None:
    """Test that get_must_read_items returns must-read items for specific date."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Create must-read item
    item_data = {
        "source": "arxiv",
        "source_id": "must-read-1",
        "url": "https://example.com/must-read",
        "title": "Important Paper",
        "is_must_read": True,
        "published_at": datetime(2024, 1, 15, 10, 0, 0),
    }

    item_id = await repo.save_item(item_data)

    # Add to must_read_queue
    target_date = date(2024, 1, 15)
    await test_db.execute(
        "INSERT INTO must_read_queue (item_id, report_date, rank) VALUES (?, ?, ?)",
        (item_id, target_date.isoformat(), 1)
    )
    await test_db.commit()

    # Get must-read items
    items = await repo.get_must_read_items(target_date)

    assert len(items) == 1
    assert items[0]["title"] == "Important Paper"


@pytest.mark.asyncio
async def test_save_trend_snapshot_inserts_snapshot(
    test_db: aiosqlite.Connection
) -> None:
    """Test that save_trend_snapshot saves trend data."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    snapshot_data = {
        "snapshot_date": date(2024, 1, 15),
        "report_type": "morning",
        "category_counts": {"zk": 5, "security": 3},
        "keyword_frequencies": {"zkVM": 4, "MEV": 2},
        "total_items": 18,
        "must_read_count": 3,
        "avg_importance": 6.5,
        "trend_insights": "ZK 분야 관심 급증",
        "weekly_comparison": "전주 대비 +40%",
    }

    snapshot_id = await repo.save_trend_snapshot(snapshot_data)

    assert snapshot_id is not None
    assert isinstance(snapshot_id, int)

    # Verify saved
    cursor = await test_db.execute(
        "SELECT total_items, must_read_count FROM trend_snapshots WHERE id = ?",
        (snapshot_id,)
    )
    row = await cursor.fetchone()
    assert row[0] == 18
    assert row[1] == 3


@pytest.mark.asyncio
async def test_get_trend_history_returns_recent_snapshots(
    test_db: aiosqlite.Connection
) -> None:
    """Test that get_trend_history returns last N days of snapshots."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    # Insert snapshots for multiple days
    for day in range(1, 10):
        snapshot_data = {
            "snapshot_date": date(2024, 1, day),
            "report_type": "morning",
            "category_counts": {"zk": day},
            "keyword_frequencies": {},
            "total_items": day * 10,
            "must_read_count": day,
            "avg_importance": 5.0,
        }
        await repo.save_trend_snapshot(snapshot_data)

    # Get last 7 days
    history = await repo.get_trend_history(days=7)

    assert len(history) == 7
    # Should be ordered by date descending
    assert history[0]["total_items"] == 90


@pytest.mark.asyncio
async def test_mark_as_sent_updates_telegram_flag(
    test_db: aiosqlite.Connection
) -> None:
    """Test that mark_as_sent updates telegram sent flag."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    item_data = {
        "source": "blog",
        "source_id": "test-1",
        "url": "https://example.com/test",
        "title": "Test Post",
    }

    item_id = await repo.save_item(item_data)

    await repo.mark_as_sent(item_id, "telegram")

    cursor = await test_db.execute(
        "SELECT sent_telegram, sent_at FROM items WHERE id = ?", (item_id,)
    )
    row = await cursor.fetchone()

    assert row[0] == 1  # sent_telegram = TRUE
    assert row[1] is not None  # sent_at is set


@pytest.mark.asyncio
async def test_mark_as_sent_updates_slack_flag(
    test_db: aiosqlite.Connection
) -> None:
    """Test that mark_as_sent updates slack sent flag."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    item_data = {
        "source": "blog",
        "source_id": "test-2",
        "url": "https://example.com/test",
        "title": "Test Post",
    }

    item_id = await repo.save_item(item_data)

    await repo.mark_as_sent(item_id, "slack")

    cursor = await test_db.execute(
        "SELECT sent_slack, sent_at FROM items WHERE id = ?", (item_id,)
    )
    row = await cursor.fetchone()

    assert row[0] == 1  # sent_slack = TRUE
    assert row[1] is not None


@pytest.mark.asyncio
async def test_save_item_handles_keywords_as_json(
    test_db: aiosqlite.Connection
) -> None:
    """Test that save_item properly serializes keywords list to JSON."""
    from src.database.repository import Repository

    repo = Repository(test_db)

    item_data = {
        "source": "arxiv",
        "source_id": "test-json",
        "url": "https://example.com/test",
        "title": "Test",
        "keywords": ["keyword1", "keyword2", "keyword3"],
    }

    item_id = await repo.save_item(item_data)

    cursor = await test_db.execute("SELECT keywords FROM items WHERE id = ?", (item_id,))
    row = await cursor.fetchone()

    # Should be stored as JSON string
    keywords = json.loads(row[0])
    assert keywords == ["keyword1", "keyword2", "keyword3"]
