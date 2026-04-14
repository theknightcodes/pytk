"""Python ecosystem commands — pytest, pip, ruff."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="Python ecosystem with compact output.")


@app.command()
def pytest(args: list[str] = typer.Argument(default=None)):
    """Run pytest — show failures only."""
    raise SystemExit(run_filtered(["pytest"] + (args or []), "pytest"))


@app.command()
def pip(args: list[str] = typer.Argument(default=None)):
    """Run pip install with compact output."""
    raise SystemExit(run_filtered(["pip"] + (args or []), "pip-install"))


@app.command()
def ruff(args: list[str] = typer.Argument(default=None)):
    """Run ruff linter with compact output."""
    raise SystemExit(run_filtered(["ruff"] + (args or []), "ruff"))
