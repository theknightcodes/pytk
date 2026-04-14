"""Git command module."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="Git commands with compact output.")


@app.command()
def status(args: list[str] = typer.Argument(default=None)):
    """Compact git status."""
    raise SystemExit(run_filtered(["git", "status"] + (args or []), "git-status"))


@app.command()
def log(
    n: int = typer.Option(20, "-n", help="Number of commits to show"),
    args: list[str] = typer.Argument(default=None),
):
    """Compact git log (oneline)."""
    raise SystemExit(
        run_filtered(["git", "log", "--oneline", f"-{n}"] + (args or []), "git-log")
    )


@app.command()
def diff(args: list[str] = typer.Argument(default=None)):
    """Compact git diff."""
    raise SystemExit(run_filtered(["git", "diff"] + (args or []), "git-diff"))


@app.command()
def branch(args: list[str] = typer.Argument(default=None)):
    """List branches."""
    raise SystemExit(run_filtered(["git", "branch", "-v"] + (args or []), "git-branch"))
