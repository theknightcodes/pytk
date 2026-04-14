"""JavaScript / Node.js ecosystem commands."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="JS/Node ecosystem with compact output.")


@app.command()
def npm(args: list[str] = typer.Argument(default=None)):
    """Run npm with compact output."""
    raise SystemExit(run_filtered(["npm"] + (args or []), "npm-install"))


@app.command()
def pnpm(args: list[str] = typer.Argument(default=None)):
    """Run pnpm with compact output."""
    raise SystemExit(run_filtered(["pnpm"] + (args or []), "npm-install"))


@app.command()
def vitest(args: list[str] = typer.Argument(default=None)):
    """Run vitest — show failures only."""
    raise SystemExit(run_filtered(["npx", "vitest"] + (args or []), "vitest"))
