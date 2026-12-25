"""Tests for data/politician_seeding.py and the politicians seeded_from scaffold."""

import sqlite3

from data.politician_seeding import seed_politicians


class TestSeedPoliticiansStub:
    def test_stub_returns_zero(self, tmp_db):
        assert seed_politicians("quiver_leaderboard") == 0
        assert seed_politicians("local_activity") == 0


class TestSeededFromColumn:
    def test_column_exists_in_fresh_db(self, tmp_db):
        conn = sqlite3.connect(str(tmp_db))
        cols = [row[1] for row in conn.execute("PRAGMA table_info(politicians)")]
        conn.close()
        assert "seeded_from" in cols

    def test_migration_shim_adds_column_to_existing_db(self, tmp_path, monkeypatch):
        """init_db idempotently adds new columns to legacy DBs that predate them."""
        from data.database import init_db

        db_path = tmp_path / "legacy.db"
        monkeypatch.setattr("data.database.DB_PATH", db_path)

        # Build a "legacy" politicians table without the new column
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            """CREATE TABLE politicians (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                total_trades_tracked INTEGER DEFAULT 0
            )""",
        )
        conn.execute("INSERT INTO politicians (name) VALUES (?)", ("Pre-Existing",))
        conn.commit()
        conn.close()

        init_db()

        conn = sqlite3.connect(str(db_path))
        cols = [row[1] for row in conn.execute("PRAGMA table_info(politicians)")]
        existing = conn.execute("SELECT name FROM politicians").fetchall()
        conn.close()

        assert "seeded_from" in cols
        assert ("Pre-Existing",) in existing, "pre-existing row must be preserved"
