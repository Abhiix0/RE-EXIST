"""Unit tests for versioned SQLite database initialization and migrations."""

from pathlib import Path

import pytest

from reexist.memory import SQLiteDatabase


@pytest.mark.unit
def test_sqlite_database_applies_migrations_idempotently(tmp_path: Path) -> None:
    """Database initializes schema tables and reapplies migrations idempotently."""
    db_path = tmp_path / "reexist.sqlite3"
    db = SQLiteDatabase(db_path)
    try:
        v1 = db.initialize()
        v2 = db.initialize()
        assert v1 == 4
        assert v2 == 4
        conn = db.connect()
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        assert {
            "schema_migrations",
            "investigations",
            "evidence_records",
            "candidates",
            "provider_cache",
            "feedback",
            "developer_profile",
        }.issubset(tables)
    finally:
        db.close()
