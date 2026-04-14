"""
Installs PyTK's PreToolUse hook into ~/.claude/settings.json.
Running `pytk init` calls this.
"""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console

console = Console()

SETTINGS_PATH = Path.home() / ".claude" / "settings.json"

HOOK_ENTRY = {
    "matcher": "Bash",
    "hooks": [{"type": "command", "command": "pytk rewrite"}],
}


def install() -> None:
    # Load existing settings or start fresh
    if SETTINGS_PATH.exists():
        try:
            settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            console.print(f"[red]Could not parse {SETTINGS_PATH}. Fix it first.[/red]")
            raise SystemExit(1)
    else:
        settings = {}

    hooks = settings.setdefault("hooks", {})
    pre_tool = hooks.setdefault("PreToolUse", [])

    # Check if already installed
    if any(h.get("matcher") == "Bash" and _has_pytk(h) for h in pre_tool):
        console.print("[yellow]PyTK hook already installed — nothing to do.[/yellow]")
        return

    pre_tool.append(HOOK_ENTRY)
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    console.print(f"[green]✓ PyTK hook installed → {SETTINGS_PATH}[/green]")
    console.print("[dim]Every Bash command Claude runs will now be token-compressed.[/dim]")


def uninstall() -> None:
    if not SETTINGS_PATH.exists():
        console.print("[yellow]No settings file found — nothing to remove.[/yellow]")
        return

    settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    pre_tool = settings.get("hooks", {}).get("PreToolUse", [])
    before = len(pre_tool)
    settings["hooks"]["PreToolUse"] = [h for h in pre_tool if not _has_pytk(h)]

    if len(settings["hooks"]["PreToolUse"]) == before:
        console.print("[yellow]PyTK hook not found — nothing removed.[/yellow]")
        return

    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    console.print("[green]✓ PyTK hook removed.[/green]")


def _has_pytk(hook_entry: dict) -> bool:
    return any(
        "pytk" in h.get("command", "")
        for h in hook_entry.get("hooks", [])
    )
