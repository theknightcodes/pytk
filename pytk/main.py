"""
PyTK — Python Token Killer
CLI entry point. Registers all subcommands and meta-commands.
"""

from __future__ import annotations

import typer
from rich.console import Console

from pytk.cmds import git, python_cmd, js, docker, system, aws

app = typer.Typer(
    name="pytk",
    help="PyTK — reduces LLM token usage by 60-90% on common dev commands.",
    no_args_is_help=True,
)
console = Console()

# ── Tool subcommands ──────────────────────────────────────────────────────────
app.add_typer(git.app,        name="git",    help="Git commands")
app.add_typer(python_cmd.app, name="python", help="Python ecosystem (pytest, pip, ruff)")
app.add_typer(js.app,         name="js",     help="JS/Node ecosystem (npm, pnpm, vitest)")
app.add_typer(docker.app,     name="docker", help="Docker commands")
app.add_typer(system.app,     name="sys",    help="System commands (ls, find, df, ps)")
app.add_typer(aws.app,        name="aws",    help="AWS CLI commands")


# ── Meta commands ─────────────────────────────────────────────────────────────

@app.command()
def init():
    """Install PreToolUse hook into ~/.claude/settings.json (run once)."""
    from pytk.hooks.installer import install
    install()


@app.command()
def uninstall():
    """Remove PyTK hook from ~/.claude/settings.json."""
    from pytk.hooks.installer import uninstall
    uninstall()


@app.command()
def verify():
    """Verify the hook is installed and active."""
    from pytk.hooks.verify import check
    check()


@app.command()
def gain():
    """Show token savings statistics."""
    from pytk.core.tracking import show_gain
    show_gain()


@app.command(hidden=True)
def rewrite():
    """[Internal] Called by hook — reads stdin JSON, rewrites command."""
    from pytk.hooks.rewriter import rewrite_command
    rewrite_command()


if __name__ == "__main__":
    app()
