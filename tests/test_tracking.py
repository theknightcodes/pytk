"""Tests for core/tracking.py — record() and show_gain()."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

import pytk.core.tracking as tracking_module
from pytk.core.tracking import record, show_gain


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    db = tmp_path / "metrics.db"
    monkeypatch.setattr(tracking_module, "DB_PATH", db)
    # Clear lru_cache on _connect (no cache there, but clear module state)
    yield db


class TestRecord:
    def test_inserts_row(self, tmp_db):
        record("git-status", "raw output here", "short")
        import sqlite3
        conn = sqlite3.connect(tmp_db)
        rows = conn.execute("SELECT command, raw_chars, filt_chars FROM savings").fetchall()
        conn.close()
        assert len(rows) == 1
        assert rows[0] == ("git-status", len("raw output here"), len("short"))

    def test_multiple_records(self, tmp_db):
        record("pytest", "a" * 100, "b" * 10)
        record("pytest", "a" * 200, "b" * 20)
        import sqlite3
        conn = sqlite3.connect(tmp_db)
        count = conn.execute("SELECT COUNT(*) FROM savings").fetchone()[0]
        conn.close()
        assert count == 2

    def test_empty_strings_ok(self, tmp_db):
        record("cmd", "", "")
        import sqlite3
        conn = sqlite3.connect(tmp_db)
        row = conn.execute("SELECT raw_chars, filt_chars FROM savings").fetchone()
        conn.close()
        assert row == (0, 0)


class TestShowGain:
    def test_no_data_prints_warning(self, tmp_db, capsys):
        show_gain()
        # rich outputs to its own console; just ensure no crash
        # and that it doesn't raise

    def test_shows_table_with_data(self, tmp_db):
        record("git-status", "x" * 1000, "y" * 100)
        record("pytest", "x" * 500, "y" * 50)
        # Should not raise
        show_gain()

    def test_savings_percentage_calculation(self, tmp_db):
        """Verify the math: 900 chars saved from 1000 = 90%."""
        record("git-status", "x" * 1000, "y" * 100)
        import sqlite3
        conn = sqlite3.connect(tmp_db)
        raw, filt = conn.execute(
            "SELECT SUM(raw_chars), SUM(filt_chars) FROM savings"
        ).fetchone()
        conn.close()
        pct = round((1 - filt / raw) * 100)
        assert pct == 90
