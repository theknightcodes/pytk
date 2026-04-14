"""Verify that the PyTK hook is correctly installed."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console

console = Console()
SETTINGS_PATH = Path.home() / ".claude" / "settings.json"


def check() -> None:
    if not SETTINGS_PATH.exists():
        console.print(f"[red]✗ Settings file not found: {SETTINGS_PATH}[/red]")
        console.print("  Run [bold]pytk init[/bold] to install.")
        raise SystemExit(1)

    try:
        settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        console.print(f"[red]✗ Settings file is not valid JSON: {SETTINGS_PATH}[/red]")
        raise SystemExit(1)

    pre_tool = settings.get("hooks", {}).get("PreToolUse", [])
    found = any(
        "pytk" in h.get("command", "")
        for entry in pre_tool
        for h in entry.get("hooks", [])
    )

    if found:
        console.print("[green]✓ PyTK hook is installed and active.[/green]")
        console.print(f"  Settings: {SETTINGS_PATH}")
    else:
        console.print("[red]✗ PyTK hook not found in settings.[/red]")
        console.print("  Run [bold]pytk init[/bold] to install.")
        raise SystemExit(1)
