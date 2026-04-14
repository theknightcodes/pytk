"""
Command rewriter — called by Claude Code's PreToolUse hook for every Bash call.

Reads JSON from stdin (Claude's tool_input), rewrites the command if supported,
writes updated JSON to stdout. Claude runs the (possibly rewritten) version.

To add a new command: just add a line to SUPPORTED dict below.
"""

from __future__ import annotations

import json
import sys

# ── Add new commands here ─────────────────────────────────────────────────────
# Key   = prefix to match in the incoming Bash command
# Value = what to replace that prefix with
SUPPORTED: dict[str, str] = {
    # Git
    "git status":       "pytk git status",
    "git log":          "pytk git log",
    "git diff":         "pytk git diff",
    "git branch":       "pytk git branch",
    # Python
    "pytest":           "pytk python pytest",
    "pip install":      "pytk python pip install",
    "ruff":             "pytk python ruff",
    # JavaScript
    "npm install":      "pytk js npm install",
    "npm run":          "pytk js npm run",
    "pnpm install":     "pytk js pnpm install",
    "vitest":           "pytk js vitest",
    # Docker
    "docker ps":        "pytk docker ps",
    "docker logs":      "pytk docker logs",
    "docker images":    "pytk docker images",
    # System
    "ls ":              "pytk sys ls ",
    "ls\n":             "pytk sys ls",
    "find ":            "pytk sys find ",
    "df":               "pytk sys df",
    # AWS
    "aws s3":           "pytk aws s3",
    "aws ec2":          "pytk aws ec2",
    "aws lambda":       "pytk aws lambda",
}
# ─────────────────────────────────────────────────────────────────────────────


def rewrite_command() -> None:
    """Read stdin JSON, optionally rewrite Bash command, print to stdout."""
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        # If we can't parse, pass through untouched
        sys.exit(0)

    tool_input = payload.get("tool_input", {})
    command: str = tool_input.get("command", "")

    rewritten = _rewrite(command)
    if rewritten != command:
        payload["tool_input"]["command"] = rewritten

    print(json.dumps(payload))


def _rewrite(command: str) -> str:
    """Return rewritten command or original if not matched."""
    stripped = command.strip()
    for pattern, replacement in SUPPORTED.items():
        if stripped == pattern.strip() or stripped.startswith(pattern):
            return command.replace(pattern, replacement, 1)
    return command
