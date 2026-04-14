"""
Tee recovery — saves full unfiltered output to disk when a command fails.

The LLM can then read the file path without re-running the command.
Files are stored in ~/.pytk/tee/ and capped at MAX_FILES to avoid disk bloat.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

TEE_DIR = Path.home() / ".pytk" / "tee"
MAX_FILES = 20


def save_tee(name: str, output: str) -> Path:
    TEE_DIR.mkdir(parents=True, exist_ok=True)
    _rotate()

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = TEE_DIR / f"{name}-{ts}.txt"
    path.write_text(output, encoding="utf-8")

    print(f"\n[pytk] Command failed. Full output saved → {path}", file=sys.stderr)
    return path


def _rotate() -> None:
    """Remove oldest files when we exceed MAX_FILES."""
    files = sorted(TEE_DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime)
    while len(files) >= MAX_FILES:
        files.pop(0).unlink(missing_ok=True)
