"""AWS CLI commands."""

from __future__ import annotations

import typer
from pytk.core.runner import run_filtered

app = typer.Typer(help="AWS CLI commands with compact output.")


@app.command()
def s3(args: list[str] = typer.Argument(default=None)):
    """Compact aws s3 output."""
    raise SystemExit(run_filtered(["aws", "s3"] + (args or []), "aws-s3"))


@app.command()
def ec2(args: list[str] = typer.Argument(default=None)):
    """Compact aws ec2 describe-instances."""
    raise SystemExit(
        run_filtered(["aws", "ec2", "describe-instances"] + (args or []), "aws-ec2")
    )


@app.command()
def lambda_(args: list[str] = typer.Argument(default=None)):
    """Compact aws lambda list-functions."""
    raise SystemExit(
        run_filtered(["aws", "lambda", "list-functions"] + (args or []), "aws-lambda")
    )
