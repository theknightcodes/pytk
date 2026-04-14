#!/usr/bin/env python3
"""
PyTK Benchmark — session-level token savings simulation.

Methodology (same as rtk):
  1. Run each command once to get real raw output
  2. Apply the pytk filter pipeline to get real filtered output
  3. Multiply by typical frequency per 30-min Claude Code session
  4. Report: per-command and total session savings

Usage:
    python benchmark.py          # table output
    python benchmark.py --json   # machine-readable
    python benchmark.py --raw    # show raw vs filtered sample for each command
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pytk.core.config import load_filter
from pytk.core.pipeline import FilterConfig, run_pipeline

CHARS_PER_TOKEN = 4


# ── Locate a real git repo for realistic git output ───────────────────────────

def _find_git_repo() -> str | None:
    candidates = [
        Path.home() / "projects" / "linkedin-autoposter",
        Path.home() / "projects" / "zenithconnect",
        Path.home() / "projects" / "youtube-shorts-SaaS",
        Path.home() / "projects" / "stock-alert-system",
    ]
    for p in candidates:
        if (p / ".git").exists():
            return str(p)
    return None


GIT_REPO  = _find_git_repo()
PYTK_DIR  = str(Path(__file__).parent)
PROJ_DIR  = str(Path.home() / "projects")


# ── Benchmark suite ───────────────────────────────────────────────────────────
# (label, cmd, filter_name, cwd, typical_frequency_per_30min_session)

SUITE = [
    ("git status",          ["git", "status"],                        "git-status",  GIT_REPO,  10),
    ("git diff",            ["git", "diff", "HEAD~1"],                "git-diff",    GIT_REPO,   5),
    ("git log",             ["git", "log", "--oneline", "-20"],       "git-log",     GIT_REPO,   5),
    ("git branch -v",       ["git", "branch", "-v"],                  "git-branch",  GIT_REPO,   3),
    ("pytest -v",           [sys.executable, "-m", "pytest",
                             "tests/", "-v", "--tb=short",
                             "--no-header"],                           "pytest",      PYTK_DIR,   4),
    ("pip install",         None,  # uses synthetic output (see below)
                            "pip-install",                             None,           3),
    ("npm install",         None,  # uses synthetic output
                            "npm-install",                             None,           3),
    ("ls -la",              ["ls", "-la"],                            "ls",          PROJ_DIR,  10),
    ("find . -type f",      ["find", ".", "-type", "f",
                             "-not", "-path", "./.git/*",
                             "-not", "-path", "./__pycache__/*"],     "find",        PYTK_DIR,   8),
    ("docker ps",           ["docker", "ps"],                         "docker-ps",   None,        3),
]

# Synthetic outputs for commands that need real noise to show compression
SYNTHETIC = {
    "pip-install": (
        "Collecting requests==2.31.0\n"
        "  Downloading requests-2.31.0-py3-none-any.whl (62 kB)\n"
        "     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 62.6/62.6 kB 1.2 MB/s eta 0:00:00\n"
        "Collecting charset-normalizer<4,>=2 (from requests)\n"
        "  Downloading charset_normalizer-3.3.2-cp311-cp311-macosx_10_9_arm64.whl (119 kB)\n"
        "     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 119.0/119.0 kB 3.1 MB/s eta 0:00:00\n"
        "Collecting idna<4,>=2.5 (from requests)\n"
        "  Downloading idna-3.6-py3-none-any.whl (61 kB)\n"
        "Collecting urllib3<3,>=1.21.1 (from requests)\n"
        "  Downloading urllib3-2.2.1-py3-none-any.whl (54 kB)\n"
        "Collecting certifi>=2017.4.17 (from requests)\n"
        "  Downloading certifi-2024.2.2-py3-none-any.whl (163 kB)\n"
        "Installing collected packages: certifi, idna, urllib3, charset-normalizer, requests\n"
        "Successfully installed certifi-2024.2.2 charset-normalizer-3.3.2 "
        "idna-3.6 requests-2.31.0 urllib3-2.2.1"
    ),
    "npm-install": (
        "npm warn deprecated inflight@1.0.6: This module is not supported\n"
        "npm warn deprecated glob@7.2.3: Glob versions prior to v9 are no longer supported\n"
        "npm warn deprecated rimraf@3.0.2: Rimraf versions prior to v4 are no longer supported\n"
        "\n"
        "added 237 packages, and audited 238 packages in 8s\n"
        "\n"
        "35 packages are looking for funding\n"
        "  run `npm fund` for details\n"
        "\n"
        "found 0 vulnerabilities\n"
    ),
}


@dataclass
class BenchResult:
    label:       str
    filter_name: str
    frequency:   int
    raw_chars:   int
    filt_chars:  int
    elapsed_ms:  float
    raw_sample:  str = ""
    filt_sample: str = ""
    error:       str | None = None

    @property
    def reduction_pct(self) -> float:
        return (1 - self.filt_chars / self.raw_chars) * 100 if self.raw_chars else 0.0

    @property
    def raw_tokens(self) -> int:
        return max(1, self.raw_chars // CHARS_PER_TOKEN)

    @property
    def filt_tokens(self) -> int:
        return max(1, self.filt_chars // CHARS_PER_TOKEN)

    # Session-level (multiplied by frequency)
    @property
    def session_raw_tokens(self) -> int:
        return self.raw_tokens * self.frequency

    @property
    def session_filt_tokens(self) -> int:
        return self.filt_tokens * self.frequency

    @property
    def session_saved_tokens(self) -> int:
        return self.session_raw_tokens - self.session_filt_tokens

    @property
    def session_reduction_pct(self) -> float:
        if self.session_raw_tokens == 0:
            return 0.0
        return (1 - self.session_filt_tokens / self.session_raw_tokens) * 100


def _run(label, cmd, filter_name, cwd, freq) -> BenchResult:
    t0 = time.perf_counter()

    # Get raw output
    if cmd is None:
        # Synthetic
        raw = SYNTHETIC.get(filter_name, "")
        elapsed = 0.0
    else:
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=30, cwd=cwd
            )
            raw = (proc.stdout + proc.stderr).rstrip()
            if not raw and proc.returncode != 0:
                raise RuntimeError(f"exit {proc.returncode}")
        except Exception as exc:
            elapsed = (time.perf_counter() - t0) * 1000
            return BenchResult(label, filter_name, freq, 0, 0, elapsed, error=str(exc))
        elapsed = (time.perf_counter() - t0) * 1000

    config: FilterConfig | None = load_filter(filter_name)
    filtered = run_pipeline(raw, config) if config else raw

    return BenchResult(
        label=label,
        filter_name=filter_name,
        frequency=freq,
        raw_chars=len(raw),
        filt_chars=len(filtered),
        elapsed_ms=elapsed,
        raw_sample=raw[:300],
        filt_sample=filtered[:300],
    )


BOLD  = "\033[1m"
GREEN = "\033[32m"
CYAN  = "\033[36m"
DIM   = "\033[2m"
RED   = "\033[31m"
RESET = "\033[0m"


def _pct_color(pct: float) -> str:
    if pct >= 70:
        return GREEN
    if pct >= 30:
        return CYAN
    return DIM


def print_table(results: list[BenchResult]) -> None:
    C_LBL  = 22
    C_FREQ =  6
    C_RAW  = 12
    C_FILT = 12
    C_PCT  = 11
    C_STOK = 14
    C_SFLT = 14
    C_SAVE = 14

    header = (
        f"{'Operation':<{C_LBL}}"
        f"{'Freq':>{C_FREQ}}"
        f"{'Raw/run':>{C_RAW}}"
        f"{'Filtered':>{C_FILT}}"
        f"{'Reduction':>{C_PCT}}"
        f"{'Session raw':>{C_STOK}}"
        f"{'Session filt':>{C_SFLT}}"
        f"{'Saved tok':>{C_SAVE}}"
    )
    sep = "─" * len(header)

    print(f"\n{BOLD}{'PyTK Session Benchmark — 30-min Claude Code session':^{len(header)}}{RESET}")
    print(sep)
    print(f"{BOLD}{header}{RESET}")
    print(sep)

    tot_sraw = tot_sflt = 0

    for r in results:
        if r.error:
            print(f"{r.label:<{C_LBL}}{r.frequency:>{C_FREQ}}   {RED}[skip: {r.error[:40]}]{RESET}")
            continue

        pct = r.reduction_pct
        col = _pct_color(pct)
        pct_str = f"{col}{pct:.0f}%{RESET}"

        print(
            f"{r.label:<{C_LBL}}"
            f"{r.frequency:>{C_FREQ}}x"
            f"{r.raw_tokens:>{C_RAW},}"
            f"{r.filt_tokens:>{C_FILT},}"
            f"  {pct_str:<{C_PCT + len(col) + len(RESET)}}"
            f"{r.session_raw_tokens:>{C_STOK},}"
            f"{r.session_filt_tokens:>{C_SFLT},}"
            f"{r.session_saved_tokens:>{C_SAVE},}"
        )
        tot_sraw += r.session_raw_tokens
        tot_sflt += r.session_filt_tokens

    tot_pct  = (1 - tot_sflt / tot_sraw) * 100 if tot_sraw else 0
    tot_save = tot_sraw - tot_sflt
    col = _pct_color(tot_pct)

    print(sep)
    print(
        f"{BOLD}{'SESSION TOTAL':<{C_LBL}}"
        f"{'':>{C_FREQ + C_RAW + C_FILT + 2}}"
        f"  {col}{tot_pct:.0f}%{RESET}"
        f"{BOLD}{tot_sraw:>{C_STOK},}"
        f"{tot_sflt:>{C_SFLT},}"
        f"{tot_save:>{C_SAVE},}{RESET}"
    )

    print(f"""
{BOLD}Summary (30-min session){RESET}
  Without pytk : {tot_sraw:,} tokens
  With pytk    : {tot_sflt:,} tokens
  Saved        : {tot_save:,} tokens  [{col}{tot_pct:.0f}% reduction{RESET}]
  Token ratio  : {tot_sflt/tot_sraw:.2f}x  (lower = better compression)
""")


def print_raw_samples(results: list[BenchResult]) -> None:
    for r in results:
        if r.error or not r.raw_sample:
            continue
        print(f"\n{'─'*60}")
        print(f"{BOLD}{r.label}{RESET}  ({r.reduction_pct:.0f}% reduction)")
        print(f"\n  {BOLD}Without pytk{RESET} ({r.raw_tokens} tokens/run):")
        for line in r.raw_sample.splitlines()[:8]:
            print(f"    {DIM}{line}{RESET}")
        print(f"\n  {BOLD}With pytk{RESET} ({r.filt_tokens} tokens/run):")
        for line in r.filt_sample.splitlines()[:8]:
            print(f"    {line}")


def print_json(results: list[BenchResult]) -> None:
    out = []
    for r in results:
        out.append({
            "operation": r.label,
            "filter": r.filter_name,
            "frequency_per_session": r.frequency,
            "raw_tokens_per_run": r.raw_tokens,
            "filtered_tokens_per_run": r.filt_tokens,
            "reduction_pct": round(r.reduction_pct, 1),
            "session_raw_tokens": r.session_raw_tokens,
            "session_filtered_tokens": r.session_filt_tokens,
            "session_saved_tokens": r.session_saved_tokens,
            "elapsed_ms": round(r.elapsed_ms, 1),
            "error": r.error,
        })
    tot_sraw = sum(r.session_raw_tokens for r in results if not r.error)
    tot_sflt = sum(r.session_filt_tokens for r in results if not r.error)
    print(json.dumps({
        "results": out,
        "session_total": {
            "raw_tokens": tot_sraw,
            "filtered_tokens": tot_sflt,
            "saved_tokens": tot_sraw - tot_sflt,
            "reduction_pct": round((1 - tot_sflt / tot_sraw) * 100, 1) if tot_sraw else 0,
        }
    }, indent=2))


def main():
    parser = argparse.ArgumentParser(description="PyTK session benchmark")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--raw",  action="store_true", help="Show raw vs filtered samples")
    args = parser.parse_args()

    if not args.json:
        print("Running benchmark...", end=" ", flush=True)

    results = []
    for label, cmd, fname, cwd, freq in SUITE:
        results.append(_run(label, cmd, fname, cwd, freq))

    if not args.json:
        print("done.")
        print_table(results)
        if args.raw:
            print_raw_samples(results)
    else:
        print_json(results)


if __name__ == "__main__":
    main()
