"""Database repository layer for data access operations."""

import json
from datetime import datetime, date
from typing import Any

import aiosqlite


class Repository:
    """Repository for database operations."""

    def __init__(self, db: aiosqlite.Connection) -> None:
        """Initialize repository with database connection.

        Args:
            db: Async SQLite database connection
        """
        self.db = db
        self.db.row_factory = aiosqlite.Row

    async def save_item(self, item_data: dict[str, Any]) -> int:
        """Save item to database. Updates if source_id exists, inserts otherwise.

        Args:
            item_data: Dictionary containing item fields

        Returns:
            Item ID (integer)
        """
        # Check if item with this source_id exists
        if "source_id" in item_data and item_data["source_id"]:
            cursor = await self.db.execute(
                "SELECT id FROM items WHERE source_id = ?",
                (item_data["source_id"],)
            )
            existing = await cursor.fetchone()

            if existing:
                # Update existing item
                item_id = existing[0]
                await self._update_item(item_id, item_data)
                return item_id

        # Insert new item
        return await self._insert_item(item_data)

    async def _insert_item(self, item_data: dict[str, Any]) -> int:
        """Insert new item into database."""
        # Prepare data with JSON serialization for keywords
        prepared_data = self._prepare_item_data(item_data)

        columns = ", ".join(prepared_data.keys())
        placeholders = ", ".join("?" * len(prepared_data))

        cursor = await self.db.execute(
            f"INSERT INTO items ({columns}) VALUES ({placeholders})",
            tuple(prepared_data.values())
        )
        await self.db.commit()

        return cursor.lastrowid  # type: ignore

    async def _update_item(self, item_id: int, item_data: dict[str, Any]) -> None:
        """Update existing item in database."""
        prepared_data = self._prepare_item_data(item_data)

        # Remove source_id from update (it's the key we matched on)
        prepared_data.pop("source_id", None)

        if not prepared_data:
            return

        set_clause = ", ".join(f"{col} = ?" for col in prepared_data.keys())

        await self.db.execute(
            f"UPDATE items SET {set_clause} WHERE id = ?",
            tuple(prepared_data.values()) + (item_id,)
        )
        await self.db.commit()

    def _prepare_item_data(self, item_data: dict[str, Any]) -> dict[str, Any]:
        """Prepare item data for database insertion."""
        prepared = item_data.copy()

        # Convert keywords list to JSON string
        if "keywords" in prepared and isinstance(prepared["keywords"], list):
            prepared["keywords"] = json.dumps(prepared["keywords"])

        # Convert datetime objects to ISO format strings
        for field in ["published_at", "collected_at", "analyzed_at", "sent_at"]:
            if field in prepared and isinstance(prepared[field], datetime):
                prepared[field] = prepared[field].isoformat()

        # Convert boolean to integer for SQLite
        for field in ["is_must_read", "sent_telegram", "sent_slack"]:
            if field in prepared and isinstance(prepared[field], bool):
                prepared[field] = 1 if prepared[field] else 0

        return prepared

    async def get_items_since(self, cutoff_date: datetime) -> list[dict[str, Any]]:
        """Get items published after the given datetime.

        Args:
            cutoff_date: Datetime to filter from

        Returns:
            List of item dictionaries
        """
        cursor = await self.db.execute(
            "SELECT * FROM items WHERE published_at > ? ORDER BY published_at DESC",
            (cutoff_date.isoformat(),)
        )
        rows = await cursor.fetchall()

        return [dict(row) for row in rows]

    async def get_unanalyzed_items(self) -> list[dict[str, Any]]:
        """Get items that haven't been analyzed yet (analyzed_at is NULL).

        Returns:
            List of unanalyzed item dictionaries
        """
        cursor = await self.db.execute(
            "SELECT * FROM items WHERE analyzed_at IS NULL ORDER BY published_at DESC"
        )
        rows = await cursor.fetchall()

        return [dict(row) for row in rows]

    async def update_analysis(
        self, item_id: int, analysis_result: dict[str, Any]
    ) -> None:
        """Update item with Flash analysis results.

        Args:
            item_id: Item ID to update
            analysis_result: Dictionary containing analysis fields
        """
        # Add analyzed_at timestamp
        update_data = analysis_result.copy()
        update_data["analyzed_at"] = datetime.now().isoformat()

        # Convert keywords to JSON if present
        if "keywords" in update_data and isinstance(update_data["keywords"], list):
            update_data["keywords"] = json.dumps(update_data["keywords"])

        # Convert boolean to integer
        if "is_must_read" in update_data and isinstance(update_data["is_must_read"], bool):
            update_data["is_must_read"] = 1 if update_data["is_must_read"] else 0

        set_clause = ", ".join(f"{col} = ?" for col in update_data.keys())

        await self.db.execute(
            f"UPDATE items SET {set_clause} WHERE id = ?",
            tuple(update_data.values()) + (item_id,)
        )
        await self.db.commit()

    async def get_must_read_items(self, target_date: date) -> list[dict[str, Any]]:
        """Get must-read items for a specific date.

        Args:
            target_date: Date to get must-read items for

        Returns:
            List of must-read item dictionaries
        """
        cursor = await self.db.execute(
            """
            SELECT i.* FROM items i
            INNER JOIN must_read_queue q ON i.id = q.item_id
            WHERE q.report_date = ?
            ORDER BY q.rank
            """,
            (target_date.isoformat(),)
        )
        rows = await cursor.fetchall()

        return [dict(row) for row in rows]

    async def save_trend_snapshot(
        self, snapshot_data: dict[str, Any]
    ) -> int:
        """Save trend snapshot to database.

        Args:
            snapshot_data: Dictionary containing snapshot fields

        Returns:
            Snapshot ID (integer)
        """
        prepared_data = snapshot_data.copy()

        # Convert date to ISO format
        if "snapshot_date" in prepared_data and isinstance(prepared_data["snapshot_date"], date):
            prepared_data["snapshot_date"] = prepared_data["snapshot_date"].isoformat()

        # Convert dicts to JSON strings
        for field in ["category_counts", "keyword_frequencies"]:
            if field in prepared_data and isinstance(prepared_data[field], dict):
                prepared_data[field] = json.dumps(prepared_data[field])

        columns = ", ".join(prepared_data.keys())
        placeholders = ", ".join("?" * len(prepared_data))

        cursor = await self.db.execute(
            f"INSERT OR REPLACE INTO trend_snapshots ({columns}) VALUES ({placeholders})",
            tuple(prepared_data.values())
        )
        await self.db.commit()

        return cursor.lastrowid  # type: ignore

    async def get_trend_history(self, days: int) -> list[dict[str, Any]]:
        """Get trend snapshots for the last N days.

        Args:
            days: Number of days to retrieve

        Returns:
            List of trend snapshot dictionaries, ordered by date descending
        """
        cursor = await self.db.execute(
            """
            SELECT * FROM trend_snapshots
            ORDER BY snapshot_date DESC, created_at DESC
            LIMIT ?
            """,
            (days,)
        )
        rows = await cursor.fetchall()

        return [dict(row) for row in rows]

    async def mark_as_sent(self, item_id: int, platform: str) -> None:
        """Mark item as sent to a specific platform.

        Args:
            item_id: Item ID to mark
            platform: Platform name ('telegram' or 'slack')
        """
        if platform == "telegram":
            field = "sent_telegram"
        elif platform == "slack":
            field = "sent_slack"
        else:
            raise ValueError(f"Unknown platform: {platform}")

        await self.db.execute(
            f"UPDATE items SET {field} = 1, sent_at = ? WHERE id = ?",
            (datetime.now().isoformat(), item_id)
        )
        await self.db.commit()

    # ============================================================
    # Analysis History Methods (for Flash analysis context)
    # ============================================================

    async def save_analysis_history(
        self,
        source: str,
        source_id: str,
        flash_summary: str,
        keywords: list[str] | None = None,
    ) -> None:
        """Save Flash analysis result to history for future context.

        Args:
            source: Source name (e.g., 'github', 'arxiv')
            source_id: Unique identifier for the item
            flash_summary: Flash analysis summary
            keywords: List of keywords from analysis
        """
        keywords_json = json.dumps(keywords) if keywords else None

        await self.db.execute(
            """
            INSERT OR REPLACE INTO analysis_history
            (source, source_id, flash_summary, keywords, analyzed_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (source, source_id, flash_summary, keywords_json, datetime.now().isoformat())
        )
        await self.db.commit()

    async def get_recent_analysis_summaries(
        self,
        source: str,
        days: int = 7,
        limit: int = 5,
    ) -> list[str]:
        """Get recent Flash summaries for a source to provide context.

        Args:
            source: Source name to filter by
            days: Number of days to look back
            limit: Maximum number of summaries to return

        Returns:
            List of recent flash_summary strings
        """
        from datetime import timedelta

        cutoff = (datetime.now() - timedelta(days=days)).isoformat()

        cursor = await self.db.execute(
            """
            SELECT flash_summary FROM analysis_history
            WHERE source = ? AND analyzed_at > ?
            ORDER BY analyzed_at DESC
            LIMIT ?
            """,
            (source, cutoff, limit)
        )
        rows = await cursor.fetchall()

        return [row[0] for row in rows if row[0]]

    # ============================================================
    # Report History Methods (for Pro report context)
    # ============================================================

    async def save_report_history(
        self,
        report_date: date,
        report_type: str,
        executive_summary: str,
        key_insights: list[str] | None = None,
    ) -> None:
        """Save Pro report summary to history for future context.

        Args:
            report_date: Date of the report
            report_type: Type of report ('morning' or 'evening')
            executive_summary: Executive summary from the report
            key_insights: List of key insight titles
        """
        insights_json = json.dumps(key_insights) if key_insights else None
        date_str = report_date.isoformat() if isinstance(report_date, date) else report_date

        await self.db.execute(
            """
            INSERT OR REPLACE INTO report_history
            (report_date, report_type, executive_summary, key_insights, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (date_str, report_type, executive_summary, insights_json, datetime.now().isoformat())
        )
        await self.db.commit()

    async def get_recent_report_summaries(
        self,
        days: int = 3,
    ) -> list[str]:
        """Get recent report executive summaries to avoid repetition.

        Args:
            days: Number of days to look back

        Returns:
            List of recent executive_summary strings
        """
        from datetime import timedelta

        cutoff = (date.today() - timedelta(days=days)).isoformat()

        cursor = await self.db.execute(
            """
            SELECT executive_summary FROM report_history
            WHERE report_date > ?
            ORDER BY report_date DESC, created_at DESC
            LIMIT ?
            """,
            (cutoff, days * 2)  # morning + evening per day
        )
        rows = await cursor.fetchall()

        return [row[0] for row in rows if row[0]]
