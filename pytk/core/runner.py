"""
Executes real shell commands, applies the filter pipeline, tracks savings.

Flow:
  1. subprocess.run → capture stdout + stderr
  2. Non-zero exit → save tee, print raw, return exit code
  3. Load TOML filter config
  4. Run 8-stage pipeline
  5. Track token savings in SQLite
  6. Print filtered output
"""

from __future__ import annotations

import subprocess
import sys

from pytk.core.config import load_filter
from pytk.core.pipeline import FilterConfig, run_pipeline
from pytk.core.tee import save_tee
from pytk.core import tracking


def run_filtered(cmd: list[str], filter_name: str) -> int:
    """Run cmd, filter output, return exit code."""
    result = subprocess.run(cmd, capture_output=True, text=True)
    raw_output = (result.stdout + result.stderr).rstrip()
    exit_code = result.returncode

    if exit_code != 0:
        # On failure: save full output for LLM recovery, print raw
        save_tee(filter_name, raw_output)
        print(raw_output, file=sys.stderr)
        return exit_code

    config: FilterConfig | None = load_filter(filter_name)

    if config is None:
        # No filter defined → passthrough
        print(raw_output)
        return 0

    filtered = run_pipeline(raw_output, config)
    tracking.record(filter_name, raw_output, filtered)
    print(filtered)
    return 0


def run_passthrough(cmd: list[str]) -> int:
    """Run cmd with no filtering at all."""
    result = subprocess.run(cmd)
    return result.returncode
