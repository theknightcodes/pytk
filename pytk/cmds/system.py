"""System / shell utility commands."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="System commands with compact output.")


@app.command()
def ls(args: list[str] = typer.Argument(default=None)):
    """Compact directory listing."""
    raise SystemExit(run_filtered(["ls", "-la"] + (args or []), "ls"))


@app.command()
def find(args: list[str] = typer.Argument(default=None)):
    """Compact find output."""
    raise SystemExit(run_filtered(["find"] + (args or []), "find"))


@app.command()
def df(args: list[str] = typer.Argument(default=None)):
    """Compact disk usage."""
    raise SystemExit(run_filtered(["df", "-h"] + (args or []), "df"))


@app.command()
def ps(args: list[str] = typer.Argument(default=None)):
    """Compact process list."""
    raise SystemExit(run_filtered(["ps", "aux"] + (args or []), "ps"))
