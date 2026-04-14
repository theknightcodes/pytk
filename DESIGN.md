# PyTK — Python Token Killer
## Design Document (Review Before Build)

> Python re-implementation of RTK concept.
> Goal: reduce LLM token consumption by 60–90% on common dev commands,
> with a codebase you can read, extend, and customize in Python.

---

## 1. What We Are Building

A Python CLI tool called **`pytk`** that:
- Intercepts shell commands via Claude Code's `PreToolUse` hook
- Runs the real command, captures output
- Compresses the output through a filter pipeline
- Returns the compressed version to the LLM

**One-time setup:**
```bash
pytk init      # installs hook into ~/.claude/settings.json
```

**After that — fully automatic. You type nothing extra.**

---

## 2. CLI Framework Choice

**Typer** (built on Click, uses Python type hints)

Why Typer over Click / argparse:
- Clean, readable code — `def cmd(arg: str):` is the whole definition
- Auto-generates `--help` for every command
- Type hints = self-documenting
- Easy to add new subcommands — just add a new function

```python
import typer
app = typer.Typer()

@app.command()
def git(args: list[str]):
    """Run git commands with token-efficient output."""
    ...
```

---

## 3. Project Structure

```
pytk/
├── pytk/                        ← main package
│   ├── __init__.py
│   ├── main.py                  ← CLI entry point (Typer app)
│   ├── core/
│   │   ├── runner.py            ← executes real commands, calls filter
│   │   ├── pipeline.py          ← 8-stage filter pipeline
│   │   ├── tee.py               ← saves full output on failure
│   │   ├── tracking.py          ← SQLite token metrics
│   │   └── config.py            ← loads TOML filter files
│   ├── cmds/
│   │   ├── git.py               ← git subcommands
│   │   ├── python_cmd.py        ← pytest, ruff, pip
│   │   ├── js.py                ← npm, pnpm, vitest
│   │   ├── docker.py            ← docker commands
│   │   ├── system.py            ← ls, find, grep, df, ps
│   │   └── aws.py               ← aws cli commands
│   ├── hooks/
│   │   ├── installer.py         ← writes PreToolUse hook to settings.json
│   │   ├── rewriter.py          ← reads stdin JSON, rewrites command
│   │   └── verify.py            ← checks hook is installed correctly
│   └── filters/                 ← TOML filter rule files (one per tool)
│       ├── git-status.toml
│       ├── git-log.toml
│       ├── pytest.toml
│       ├── npm-install.toml
│       ├── docker-ps.toml
│       ├── ls.toml
│       └── ...                  ← you add more here
├── tests/
│   ├── test_pipeline.py
│   ├── test_filters.py
│   └── test_cmds.py
├── pyproject.toml               ← package config, entry point
└── README.md
```

---

## 4. Core Architecture

### 4.1 Entry Point — `pytk/main.py`

```python
import typer
from pytk.cmds import git, python_cmd, js, docker, system, aws
from pytk.hooks import installer, verify as verify_cmd
from pytk.core import tracking

app = typer.Typer(help="PyTK — Python Token Killer for LLM dev sessions")

# Tool subcommands
app.add_typer(git.app,        name="git")
app.add_typer(python_cmd.app, name="python")
app.add_typer(docker.app,     name="docker")
app.add_typer(js.app,         name="js")
app.add_typer(system.app,     name="sys")
app.add_typer(aws.app,        name="aws")

# Meta commands
@app.command()
def init():
    """Install PreToolUse hook into ~/.claude/settings.json"""
    installer.install()

@app.command()
def gain():
    """Show token savings statistics"""
    tracking.show_gain()

@app.command()
def verify():
    """Verify hook is installed and working"""
    verify_cmd.check()

@app.command()
def rewrite():
    """[Internal] Called by hook — reads stdin JSON, rewrites command"""
    from pytk.hooks.rewriter import rewrite_command
    rewrite_command()
```

---

### 4.2 The Filter Pipeline — `pytk/core/pipeline.py`

8 stages, applied sequentially. Each stage is optional — TOML config controls which stages run.

```python
@dataclass
class FilterConfig:
    strip_ansi:           bool       = True
    replace:              list[dict] = field(default_factory=list)  # [{pattern, replacement}]
    match_output:         list[dict] = field(default_factory=list)  # [{pattern, output, unless?}]
    strip_lines_matching: str | None = None
    keep_lines_matching:  str | None = None
    truncate_lines_at:    int | None = None
    head_lines:           int | None = None
    tail_lines:           int | None = None
    max_lines:            int | None = None
    on_empty:             str | None = None

def run_pipeline(text: str, config: FilterConfig) -> str:
    text = stage_strip_ansi(text, config)
    text = stage_replace(text, config)
    text = stage_match_output(text, config)   # may short-circuit
    text = stage_line_filter(text, config)
    text = stage_truncate(text, config)
    text = stage_head_tail(text, config)
    text = stage_max_lines(text, config)
    text = stage_on_empty(text, config)
    return text
```

**Stage details:**

| Stage | What it does | Config key |
|---|---|---|
| `strip_ansi` | Removes `\033[...m` color codes | `strip_ansi: true` |
| `replace` | Regex find/replace, chainable | `replace: [{pattern, repl}]` |
| `match_output` | If full output matches pattern → return fixed string | `match_output: [{pattern, output}]` |
| `strip_lines` | Remove lines matching regex | `strip_lines_matching: "^PASSED"` |
| `keep_lines` | Keep only lines matching regex | `keep_lines_matching: "FAILED\|ERROR"` |
| `truncate_lines` | Cut each line to N chars | `truncate_lines_at: 120` |
| `head/tail` | Keep first/last N lines | `head_lines: 20` |
| `max_lines` | Hard cap | `max_lines: 50` |
| `on_empty` | Message if result is empty | `on_empty: "✓ All tests passed"` |

---

### 4.3 TOML Filter Files — `pytk/filters/*.toml`

One file per tool. **You add a new tool by just writing a new TOML file — no Python code needed.**

**`pytk/filters/pytest.toml`:**
```toml
[filter]
strip_ansi           = true
strip_lines_matching = "^(PASSED|collecting|platform|rootdir|cachedir|plugins)"
keep_lines_matching  = "(FAILED|ERROR|short test summary|warnings summary)"
head_lines           = 30
on_empty             = "✓ All tests passed — no failures"

[[tests]]
name   = "strips passing tests"
input  = "PASSED test_foo.py::test_one\nFAILED test_bar.py::test_two\nPASSED test_baz.py::test_three"
output = "FAILED test_bar.py::test_two"
```

**`pytk/filters/git-status.toml`:**
```toml
[filter]
strip_ansi           = true
strip_lines_matching = "^(nothing to commit|working tree clean|Your branch is up to date)"
max_lines            = 30
on_empty             = "✓ Working tree clean"

[[tests]]
name   = "shows only changes"
input  = "On branch main\nYour branch is up to date with 'origin/main'.\n\nnothing to commit, working tree clean"
output = "On branch main"
```

**`pytk/filters/docker-ps.toml`:**
```toml
[filter]
strip_ansi        = true
truncate_lines_at = 100
max_lines         = 20
```

---

### 4.4 Command Module — `pytk/cmds/git.py`

```python
import typer
from pytk.core.runner import run_filtered

app = typer.Typer()

@app.command()
def status(args: list[str] = typer.Argument(default=[])):
    """Compact git status"""
    run_filtered(["git", "status"] + args, filter_name="git-status")

@app.command()
def log(args: list[str] = typer.Argument(default=[])):
    """Compact git log"""
    run_filtered(["git", "log", "--oneline"] + args, filter_name="git-log")

@app.command()
def diff(args: list[str] = typer.Argument(default=[])):
    """Compact git diff"""
    run_filtered(["git", "diff"] + args, filter_name="git-diff")
```

---

### 4.5 Runner — `pytk/core/runner.py`

```python
import subprocess
from pytk.core.pipeline import run_pipeline
from pytk.core.config   import load_filter
from pytk.core.tee      import save_tee
from pytk.core.tracking import record

def run_filtered(cmd: list[str], filter_name: str) -> int:
    result = subprocess.run(cmd, capture_output=True, text=True)

    raw_output = result.stdout + result.stderr
    exit_code  = result.returncode

    if exit_code != 0:
        save_tee(filter_name, raw_output)        # save full output on failure
        print(raw_output)                        # return unfiltered on error
        return exit_code

    config   = load_filter(filter_name)          # load TOML rules
    filtered = run_pipeline(raw_output, config)  # apply 8-stage pipeline

    record(filter_name, raw_output, filtered)    # track token savings
    print(filtered)
    return 0
```

---

### 4.6 Hook Installer — `pytk/hooks/installer.py`

```python
import json
from pathlib import Path

SETTINGS_PATH = Path.home() / ".claude" / "settings.json"

HOOK_ENTRY = {
    "matcher": "Bash",
    "hooks": [{"type": "command", "command": "pytk rewrite"}]
}

def install():
    settings = json.loads(SETTINGS_PATH.read_text()) if SETTINGS_PATH.exists() else {}
    hooks = settings.setdefault("hooks", {})
    pre_tool = hooks.setdefault("PreToolUse", [])

    # avoid duplicate
    if not any(h.get("matcher") == "Bash" for h in pre_tool):
        pre_tool.append(HOOK_ENTRY)
        SETTINGS_PATH.write_text(json.dumps(settings, indent=2))
        print("✓ PyTK hook installed → ~/.claude/settings.json")
    else:
        print("Hook already installed.")
```

---

### 4.7 Command Rewriter — `pytk/hooks/rewriter.py`

This is the function that Claude Code's PreToolUse hook calls for every Bash command:

```python
import json, sys

# Commands pytk knows how to compress
SUPPORTED = {
    "git status":       "pytk git status",
    "git log":          "pytk git log",
    "git diff":         "pytk git diff",
    "pytest":           "pytk python pytest",
    "npm install":      "pytk js npm-install",
    "docker ps":        "pytk docker ps",
    "ls":               "pytk sys ls",
    # ... extend this dict to add more
}

def rewrite_command():
    payload  = json.load(sys.stdin)
    command  = payload.get("tool_input", {}).get("command", "")

    for pattern, replacement in SUPPORTED.items():
        if command.startswith(pattern):
            payload["tool_input"]["command"] = command.replace(pattern, replacement, 1)
            break  # first match wins

    print(json.dumps(payload))
```

---

### 4.8 Tee Recovery — `pytk/core/tee.py`

```python
from pathlib import Path
from datetime import datetime

TEE_DIR = Path.home() / ".pytk" / "tee"

def save_tee(name: str, output: str):
    TEE_DIR.mkdir(parents=True, exist_ok=True)
    ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = TEE_DIR / f"{name}-{ts}.txt"
    path.write_text(output)
    print(f"\n[pytk] Full output saved → {path}")
```

---

### 4.9 Token Tracking — `pytk/core/tracking.py`

```python
import sqlite3
from pathlib import Path

DB_PATH = Path.home() / ".pytk" / "metrics.db"

def record(cmd: str, raw: str, filtered: str):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS savings (
                id        INTEGER PRIMARY KEY,
                command   TEXT,
                raw_chars INTEGER,
                filt_chars INTEGER,
                ts        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute(
            "INSERT INTO savings (command, raw_chars, filt_chars) VALUES (?,?,?)",
            (cmd, len(raw), len(filtered))
        )

def show_gain():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("""
            SELECT command,
                   SUM(raw_chars)  as raw,
                   SUM(filt_chars) as filt
            FROM savings
            GROUP BY command
            ORDER BY raw DESC
        """).fetchall()

    print(f"\n{'Command':<25} {'Raw':>10} {'Filtered':>10} {'Saved':>8}")
    print("─" * 60)
    total_raw = total_filt = 0
    for cmd, raw, filt in rows:
        pct = round((1 - filt/raw) * 100) if raw else 0
        print(f"{cmd:<25} {raw:>10,} {filt:>10,} {pct:>7}%")
        total_raw  += raw
        total_filt += filt

    if total_raw:
        pct = round((1 - total_filt/total_raw) * 100)
        print("─" * 60)
        print(f"{'TOTAL':<25} {total_raw:>10,} {total_filt:>10,} {pct:>7}%")
```

---

## 5. How to Add Your Own Filter (The Extensibility Point)

This is the part designed for you to customize. **You never need to touch Python code to add a new filter.**

### Step 1 — Create a TOML file
```bash
# example: add a filter for "terraform plan"
touch pytk/filters/terraform-plan.toml
```

### Step 2 — Write the filter rules
```toml
[filter]
strip_ansi           = true
strip_lines_matching = "^(Refreshing state|Reading|Terraform will|Note:)"
keep_lines_matching  = "(will be created|will be destroyed|must be replaced|Plan:)"
max_lines            = 40
on_empty             = "No infrastructure changes planned."

[[tests]]
name   = "keeps only changes"
input  = "Refreshing state...\n  + aws_s3_bucket.my_bucket will be created\nTerraform will perform the following actions"
output = "  + aws_s3_bucket.my_bucket will be created"
```

### Step 3 — Register the command in rewriter.py
```python
SUPPORTED = {
    ...
    "terraform plan": "pytk terraform plan",   # ← add this line
}
```

### Step 4 — Add the command handler
```python
# pytk/cmds/terraform.py
@app.command()
def plan(args: list[str] = typer.Argument(default=[])):
    run_filtered(["terraform", "plan"] + args, filter_name="terraform-plan")
```

That's it. 4 steps to add any new tool.

---

## 6. Dependencies

```toml
# pyproject.toml
[project]
name = "pytk"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    "typer>=0.12",       # CLI framework
    "tomllib",           # TOML parsing (built-in Python 3.11+)
    "rich>=13",          # pretty terminal output (optional but nice)
]

[project.scripts]
pytk = "pytk.main:app"   # makes `pytk` available as a CLI command
```

---

## 7. Installation Flow (After Build)

```bash
# Option A — pip install from local folder
pip install -e .

# Option B — pipx (recommended, isolated)
pipx install .

# Then one-time setup
pytk init

# Verify it's working
pytk verify
pytk gain
```

---

## 8. Commands Supported (Phase 1)

| Command | pytk equivalent | Filter file |
|---|---|---|
| `git status` | `pytk git status` | `git-status.toml` |
| `git log` | `pytk git log` | `git-log.toml` |
| `git diff` | `pytk git diff` | `git-diff.toml` |
| `pytest` | `pytk python pytest` | `pytest.toml` |
| `pip install` | `pytk python pip-install` | `pip-install.toml` |
| `npm install` | `pytk js npm-install` | `npm-install.toml` |
| `docker ps` | `pytk docker ps` | `docker-ps.toml` |
| `docker logs` | `pytk docker logs` | `docker-logs.toml` |
| `ls` | `pytk sys ls` | `ls.toml` |
| `find` | `pytk sys find` | `find.toml` |

> Phase 2 — you add more by following the 4-step pattern above.

---

## 9. What Is NOT in Scope (Keeping It Simple)

- No SHA-256 hook integrity checks (RTK does this, overkill for personal use)
- No telemetry / anonymous usage tracking
- No multi-AI-tool support (Claude Code only, Phase 1)
- No auto-update mechanism

These can be added later if needed.

---

## Review Checklist

Before I build, please confirm:

- [ ] **CLI tool name:** `pytk` — OK? or prefer something else?
- [ ] **CLI framework:** Typer — OK? or prefer Click / argparse?
- [ ] **Install method:** `pipx install .` — OK?
- [ ] **Phase 1 commands list** — any additions or removals?
- [ ] **Anything to change in the architecture?**

Reply with your feedback and I'll implement it exactly as you specify.

---

## 10. Full Architecture Summary Table

> Quick reference — covers every layer of the system. Share this with anyone onboarding to the project.

| Layer | File(s) | Language | What It Does | When It Runs |
|---|---|---|---|---|
| **Entry Point** | `pytk/main.py` | Python / Typer | Registers all subcommands and meta-commands (`init`, `gain`, `verify`, `rewrite`) | Every `pytk` invocation |
| **Hook Installer** | `pytk/hooks/installer.py` | Python | Writes `PreToolUse` hook into `~/.claude/settings.json` | Once — `pytk init` |
| **Command Rewriter** | `pytk/hooks/rewriter.py` | Python | Reads Claude's Bash command from stdin (JSON), rewrites to `pytk ...` if supported | Every Bash tool call Claude makes |
| **Hook Verifier** | `pytk/hooks/verify.py` | Python | Confirms hook is present and correctly wired | `pytk verify` |
| **Command Modules** | `pytk/cmds/*.py` | Python / Typer | One file per ecosystem — builds the real CLI call and calls `run_filtered()` | When a matched command runs |
| **Runner** | `pytk/core/runner.py` | Python | Executes the real command via `subprocess`, decides whether to filter or passthrough | Every command execution |
| **Filter Pipeline** | `pytk/core/pipeline.py` | Python | 8-stage compression: strip ANSI → regex replace → match → line filter → truncate → head/tail → max lines → on_empty | Every successful command |
| **TOML Config Loader** | `pytk/core/config.py` | Python | Loads `pytk/filters/<name>.toml`, returns `FilterConfig` dataclass | Once per command (cached) |
| **Filter Rules** | `pytk/filters/*.toml` | TOML | Declarative rules — one file per tool, includes inline tests | Loaded by config loader |
| **Tee Recovery** | `pytk/core/tee.py` | Python | On command failure — saves full raw output to `~/.pytk/tee/` and prints the path | Failed commands only |
| **Token Tracking** | `pytk/core/tracking.py` | Python / SQLite | Records raw vs filtered char counts per command in `~/.pytk/metrics.db` | Every successful command |
| **Gain Reporter** | `pytk/core/tracking.py` | Python | Reads SQLite, prints per-command and total token savings table | `pytk gain` |

---

## 11. Component Interaction Diagram

```
Claude Code
    │
    │  triggers Bash("git status")
    ▼
PreToolUse Hook  ──────────────────────────────────────────────────────────────────
    │                                                                              │
    │  pytk rewrite  (hooks/rewriter.py)                                          │
    │    reads stdin JSON                                                          │
    │    matches "git status" → rewrites to "pytk git status"                     │
    │    writes updated JSON to stdout                                             │
    │                                                                              │
    ▼                                                                              │
Claude Code runs: pytk git status                                                  │
    │                                                                              │
    ▼                                                                              │
main.py → routes to cmds/git.py::status()                                         │
    │                                                                              │
    ▼                                                                              │
core/runner.py::run_filtered(["git","status"], "git-status")                       │
    │                                                                              │
    ├─── subprocess.run(["git", "status"])                                         │
    │         └─ captures stdout + stderr + exit code                             │
    │                                                                              │
    ├─── exit code != 0?                                                           │
    │         └─ core/tee.py  → saves full output to ~/.pytk/tee/                 │
    │         └─ prints raw, exits                                                 │
    │                                                                              │
    ├─── core/config.py  → loads pytk/filters/git-status.toml                    │
    │                                                                              │
    ├─── core/pipeline.py → runs 8-stage filter                                   │
    │         Stage 1: strip ANSI codes                                            │
    │         Stage 2: regex replace                                               │
    │         Stage 3: match_output short-circuit                                  │
    │         Stage 4: strip/keep lines by regex                                   │
    │         Stage 5: truncate each line to N chars                               │
    │         Stage 6: head / tail N lines                                         │
    │         Stage 7: max_lines hard cap                                          │
    │         Stage 8: on_empty fallback message                                   │
    │                                                                              │
    ├─── core/tracking.py → records raw_chars vs filt_chars in SQLite             │
    │                                                                              │
    └─── prints compressed output  ───────────────────────────────────────────────┘
              │
              ▼
         Claude sees compact output  (60–90% fewer tokens)
```

---

## 12. Glossary — Key Terms for Sharing

| Term | Plain English |
|---|---|
| **PreToolUse hook** | A Claude Code feature that runs a shell command before every tool call. RTK/PyTK use this to intercept Bash commands transparently. |
| **Command rewriter** | A small script that reads the incoming command as JSON from stdin, optionally changes it, and writes it back to stdout. Claude then runs the (possibly rewritten) version. |
| **Filter pipeline** | A series of text transformation steps applied to command output to reduce its size before it reaches the LLM. |
| **TOML filter file** | A plain text config file (no Python needed) that defines which lines to keep, remove, truncate, or replace for a specific command. |
| **Tee recovery** | When a command fails, the full output is saved to disk so the LLM can access it without re-running the command. |
| **Token savings** | LLMs charge by tokens (roughly 1 token ≈ 4 characters). Smaller output = fewer tokens = faster responses + lower API cost. |
| **pipx** | A Python tool that installs CLI apps in isolated environments — the clean way to install `pytk` globally without polluting your system Python. |
| **Typer** | A Python library for building CLIs using type hints. `def cmd(name: str):` is the whole command definition — very readable. |
| **Passthrough** | If a command is not in PyTK's supported list, it runs unchanged. Nothing breaks for unknown commands. |
| **Phase 1 / Phase 2** | Phase 1 = the 10 built-in commands. Phase 2 = anything you add using the 4-step extension pattern (TOML + one-line dict entry + one function). |
