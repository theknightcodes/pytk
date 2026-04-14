"""
Token savings tracking — stores per-command metrics in a local SQLite DB.

Uses character counts as a proxy for tokens (1 token ≈ 4 chars).
Surfaced via: pytk gain
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from rich.console import Console
from rich.table import Table

DB_PATH = Path.home() / ".pytk" / "metrics.db"
console = Console()


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS savings (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            command    TEXT    NOT NULL,
            raw_chars  INTEGER NOT NULL,
            filt_chars INTEGER NOT NULL,
            ts         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn


def record(command: str, raw: str, filtered: str) -> None:
    """Record one compression event."""
    conn = _connect()
    try:
        conn.execute(
            "INSERT INTO savings (command, raw_chars, filt_chars) VALUES (?, ?, ?)",
            (command, len(raw), len(filtered)),
        )
        conn.commit()
    finally:
        conn.close()


def show_gain() -> None:
    """Print per-command and total savings table."""
    conn = _connect()
    try:
        rows = conn.execute("""
            SELECT command,
                   SUM(raw_chars)   AS raw,
                   SUM(filt_chars)  AS filt,
                   COUNT(*)         AS runs
            FROM savings
            GROUP BY command
            ORDER BY raw DESC
        """).fetchall()
    finally:
        conn.close()

    if not rows:
        console.print("[yellow]No savings recorded yet. Run some commands first.[/yellow]")
        return

    table = Table(title="PyTK Token Savings", show_footer=True)
    table.add_column("Command",  style="cyan",  footer="TOTAL")
    table.add_column("Runs",     justify="right")
    table.add_column("Raw chars",  justify="right", style="red")
    table.add_column("Filtered",   justify="right", style="green")
    table.add_column("Saved %",    justify="right", style="bold green")

    total_raw = total_filt = total_runs = 0

    for command, raw, filt, runs in rows:
        pct = round((1 - filt / raw) * 100) if raw else 0
        table.add_row(command, str(runs), f"{raw:,}", f"{filt:,}", f"{pct}%")
        total_raw  += raw
        total_filt += filt
        total_runs += runs

    total_pct = round((1 - total_filt / total_raw) * 100) if total_raw else 0
    table.columns[1].footer = str(total_runs)
    table.columns[2].footer = f"{total_raw:,}"
    table.columns[3].footer = f"{total_filt:,}"
    table.columns[4].footer = f"{total_pct}%"

    console.print(table)
