# PyTK — Python Token Killer

> Reduces LLM token usage by **43–90%** on common dev commands in Claude Code.  
> Zero workflow change — install once, works automatically in the background.

---

## How It Works

PyTK hooks into Claude Code's `PreToolUse` event. Every time the AI runs a shell command (`git status`, `pytest`, `pip install`, etc.), PyTK intercepts the output, runs it through a filter pipeline, and returns a compressed version to the LLM — stripping noise like progress bars, ANSI colors, and boilerplate that waste tokens without adding signal.

```
 Claude Code
     │
     ▼  Bash("git status")
 PreToolUse hook
     │
     ▼  pytk rewrite
 [real command runs]
     │
     ▼  raw output → 8-stage filter pipeline → compressed output
     │
     ▼  LLM sees compressed version
```

**Without pytk:**
```
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```
*(24 tokens)*

**With pytk:**
```
✓ Working tree clean — nothing to commit.
```
*(10 tokens — 59% smaller)*

---

## Benchmark — Real Numbers

Measured on a real 30-minute Claude Code session (10 command categories, actual frequencies):

| Operation | Without pytk | With pytk | Reduction | Saved/session |
|---|---|---|---|---|
| pytest -v | 1,779 tok/run | 8 tok/run | **100%** | 7,084 tokens |
| pip install | 209 tok/run | 25 tok/run | **88%** | 552 tokens |
| npm install | 94 tok/run | 12 tok/run | **87%** | 246 tokens |
| git status | 24 tok/run | 10 tok/run | **59%** | 140 tokens |
| git diff | 158 tok/run | 132 tok/run | 17% | 130 tokens |
| find . -type f | 734 tok/run | 688 tok/run | 6% | 368 tokens |
| **SESSION TOTAL** | **20,108 tokens** | **11,562 tokens** | **43%** | **8,546 tokens** |

> Run `python benchmark.py` to reproduce these numbers on your machine.  
> Run `python benchmark.py --raw` to see raw vs filtered output side-by-side.

---

## Installation

```bash
pip install pytk
pytk init        # installs PreToolUse hook into ~/.claude/settings.json
pytk verify      # confirm the hook is active
```

That's it. No other changes needed.

### Uninstall

```bash
pytk uninstall   # removes the hook
pip uninstall pytk
```

---

## Commands

### Tool subcommands (run with compression)

```bash
pytk git status
pytk git diff
pytk git log --oneline -20
pytk git branch -v

pytk python pytest tests/ -v
pytk python pip install requests
pytk python ruff check .

pytk js npm install
pytk js npm run build

pytk docker ps
pytk docker logs my-container

pytk sys ls -la
pytk sys find . -type f

pytk aws s3 ls
```

### Meta commands

| Command | Description |
|---|---|
| `pytk init` | Install PreToolUse hook (run once) |
| `pytk uninstall` | Remove the hook |
| `pytk verify` | Check hook is installed and active |
| `pytk gain` | Show cumulative token savings from your session history |

---

## Filter Pipeline

Each command type has a TOML filter file in `pytk/filters/`. Filters run through 8 stages in order:

| Stage | What it does |
|---|---|
| `strip_ansi` | Remove terminal color/escape codes |
| `replace` | Regex substitutions (collapse progress bars, etc.) |
| `match_output` | Short-circuit — replace entire output with a fixed string if pattern matches |
| `strip_lines_matching` | Drop lines matching a regex |
| `keep_lines_matching` | Keep only lines matching a regex |
| `truncate_lines_at` | Truncate long lines to N characters |
| `head_lines` / `tail_lines` | Keep first/last N lines |
| `max_lines` | Hard cap on total lines |
| `on_empty` | Fallback message when output is empty after filtering |

### Example: pip-install filter

```toml
# pytk/filters/pip-install.toml
strip_ansi = true

[[match_output]]
pattern = "Successfully installed"
output  = "✓ pip install complete."

[[replace]]
pattern     = "^\\s+━+.*$"          # progress bar lines
replacement = ""
```

### Add a custom filter

Create `pytk/filters/my-command.toml` and add entries for any stage you need. The filter is automatically picked up when running `pytk sys my-command`.

---

## Project Structure

```
pytk/
├── pytk/
│   ├── main.py              # CLI entry point (Typer)
│   ├── core/
│   │   ├── pipeline.py      # 8-stage filter pipeline
│   │   ├── runner.py        # executes real command, applies filter
│   │   ├── config.py        # loads TOML filter files
│   │   ├── tracking.py      # SQLite token metrics (pytk gain)
│   │   └── tee.py           # saves full output on failure
│   ├── cmds/
│   │   ├── git.py           # git subcommands
│   │   ├── python_cmd.py    # pytest, pip, ruff
│   │   ├── js.py            # npm, pnpm, vitest
│   │   ├── docker.py        # docker commands
│   │   ├── system.py        # ls, find, df, ps
│   │   └── aws.py           # aws cli commands
│   ├── hooks/
│   │   ├── installer.py     # pytk init / uninstall
│   │   ├── rewriter.py      # PreToolUse hook handler
│   │   └── verify.py        # pytk verify
│   └── filters/             # TOML filter configs (one per command type)
├── tests/                   # 85 tests, all passing
├── benchmark.py             # session-level token savings benchmark
└── DESIGN.md                # architecture decisions
```

---

## Development

```bash
git clone https://github.com/DamyTheKnightKing/pytk
cd pytk
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v        # 85 tests

# Run benchmark
python benchmark.py               # session summary
python benchmark.py --raw         # show raw vs filtered output
python benchmark.py --json        # machine-readable output
```

---

## Requirements

- Python 3.11+
- Claude Code CLI
- Dependencies: `typer`, `rich`

---

## License

MIT
