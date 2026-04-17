"""SQLite database connection and initialization helpers.

Provides:
- get_db() — returns sqlite3 connection with Row factory and WAL mode
- init_db() — executes schema.sql
- close_db() — closes database connection
- Connection stored in Flask's g object for request-scoped lifecycle
"""
import os
import sqlite3
from flask import g


def get_db():
    """Get database connection, stored in Flask g object."""
    if 'db' not in g:
        from flask import current_app
        # Try app config first, then environment variable, then default
        db_path = current_app.config.get('DATABASE_PATH') or os.getenv('DATABASE_PATH', 'openhouse.db')
        g.db = sqlite3.connect(db_path)
        g.db.row_factory = sqlite3.Row
        # Enable WAL mode for better concurrency (skip for in-memory databases)
        if db_path != ':memory:':
            g.db.execute('PRAGMA journal_mode=WAL')
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


def close_db(e=None):
    """Close database connection when Flask app context ends."""
    db = g.pop('db', None)
    if db is not None:
        db.close()


def _column_exists(conn, table, column):
    """Check if a column exists on a table (SQLite)."""
    cursor = conn.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def _apply_migrations(conn):
    """Idempotent schema migrations + backfill. Safe to run multiple times."""
    if not _column_exists(conn, 'guests', 'is_existing_client'):
        conn.execute("ALTER TABLE guests ADD COLUMN is_existing_client INTEGER NOT NULL DEFAULT 0")
    if not _column_exists(conn, 'guests', 'brought_friend'):
        conn.execute("ALTER TABLE guests ADD COLUMN brought_friend INTEGER NOT NULL DEFAULT 0")
    # Backfill existing Zula clients based on legacy referral_source value
    conn.execute("""
        UPDATE guests
        SET is_existing_client = 1
        WHERE referral_source = 'I''m a Zula Client'
          AND is_existing_client = 0
    """)
    conn.commit()


def init_db():
    """Initialize database schema from schema.sql, then apply migrations."""
    db = get_db()
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r') as f:
        db.executescript(f.read())
    db.commit()
    _apply_migrations(db)
