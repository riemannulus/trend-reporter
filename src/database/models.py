"""Database models and schema initialization."""

import aiosqlite


async def init_database(db: aiosqlite.Connection) -> None:
    """Initialize database schema with all required tables and indexes.

    Args:
        db: Async SQLite database connection
    """
    await db.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            source_id TEXT UNIQUE,
            url TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            published_at DATETIME,
            raw_data JSON,
            collected_at DATETIME DEFAULT CURRENT_TIMESTAMP,

            -- Stage 1: Flash analysis results
            category TEXT,
            importance_score INTEGER,
            keywords JSON,
            is_must_read BOOLEAN DEFAULT 0,
            flash_summary TEXT,
            analyzed_at DATETIME,

            -- Stage 2: Pro analysis results (must-read items only)
            pro_summary_ko TEXT,
            reading_reason TEXT,
            action_items TEXT,

            -- Delivery status
            sent_telegram BOOLEAN DEFAULT 0,
            sent_slack BOOLEAN DEFAULT 0,
            sent_at DATETIME
        )
    """)

    await db.execute("""
        CREATE TABLE IF NOT EXISTS trend_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_date DATE NOT NULL,
            report_type TEXT NOT NULL,

            -- Category and keyword statistics
            category_counts JSON,
            keyword_frequencies JSON,

            -- Summary statistics
            total_items INTEGER,
            must_read_count INTEGER,
            avg_importance REAL,

            -- Pro-generated insights
            trend_insights TEXT,
            weekly_comparison TEXT,

            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    await db.execute("""
        CREATE TABLE IF NOT EXISTS must_read_queue (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            report_date DATE NOT NULL,
            rank INTEGER,

            -- Separate link delivery status
            link_sent_telegram BOOLEAN DEFAULT 0,
            link_sent_slack BOOLEAN DEFAULT 0,

            FOREIGN KEY (item_id) REFERENCES items(id)
        )
    """)

    # Analysis history for tracking previous Flash summaries per source
    await db.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            source_id TEXT NOT NULL,
            flash_summary TEXT,
            keywords JSON,
            analyzed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source_id)
        )
    """)

    # Report history for tracking previous Pro report summaries
    await db.execute("""
        CREATE TABLE IF NOT EXISTS report_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date DATE NOT NULL,
            report_type TEXT NOT NULL,
            executive_summary TEXT,
            key_insights JSON,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(report_date, report_type)
        )
    """)

    # Create indexes for performance
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_published ON items(published_at)"
    )
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_category ON items(category)"
    )
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_importance ON items(importance_score)"
    )
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_must_read ON items(is_must_read)"
    )
    await db.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_snapshot_date "
        "ON trend_snapshots(snapshot_date, report_type)"
    )

    # Indexes for analysis_history
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_analysis_source "
        "ON analysis_history(source)"
    )
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_analysis_analyzed_at "
        "ON analysis_history(analyzed_at)"
    )

    # Index for report_history
    await db.execute(
        "CREATE INDEX IF NOT EXISTS idx_report_date "
        "ON report_history(report_date)"
    )

    await db.commit()
