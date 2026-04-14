"""Docker commands."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="Docker commands with compact output.")


@app.command()
def ps(args: list[str] = typer.Argument(default=None)):
    """Compact docker ps."""
    raise SystemExit(run_filtered(["docker", "ps"] + (args or []), "docker-ps"))


@app.command()
def logs(
    container: str = typer.Argument(..., help="Container name or ID"),
    tail: int = typer.Option(50, help="Number of lines from end"),
    args: list[str] = typer.Argument(default=None),
):
    """Compact docker logs."""
    raise SystemExit(
        run_filtered(
            ["docker", "logs", "--tail", str(tail), container] + (args or []),
            "docker-logs",
        )
    )


@app.command()
def images(args: list[str] = typer.Argument(default=None)):
    """Compact docker images list."""
    raise SystemExit(run_filtered(["docker", "images"] + (args or []), "docker-images"))
