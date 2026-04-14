"""
8-stage filter pipeline.
Each stage is optional — controlled by FilterConfig loaded from TOML.
Stages run sequentially; each receives the output of the previous.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class ReplaceRule:
    pattern: str
    replacement: str


@dataclass
class MatchOutputRule:
    pattern: str
    output: str
    unless: str | None = None


@dataclass
class FilterConfig:
    strip_ansi: bool = True
    replace: list[ReplaceRule] = field(default_factory=list)
    match_output: list[MatchOutputRule] = field(default_factory=list)
    strip_lines_matching: str | None = None
    keep_lines_matching: str | None = None
    truncate_lines_at: int | None = None
    head_lines: int | None = None
    tail_lines: int | None = None
    max_lines: int | None = None
    on_empty: str | None = None


# ── ANSI escape sequence pattern ─────────────────────────────────────────────
_ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def _stage_strip_ansi(text: str, cfg: FilterConfig) -> str:
    if not cfg.strip_ansi:
        return text
    return _ANSI_RE.sub("", text)


def _stage_replace(text: str, cfg: FilterConfig) -> str:
    for rule in cfg.replace:
        text = re.sub(rule.pattern, rule.replacement, text, flags=re.MULTILINE)
    return text


def _stage_match_output(text: str, cfg: FilterConfig) -> str | None:
    """Short-circuit: if full blob matches a pattern, return fixed string."""
    for rule in cfg.match_output:
        if re.search(rule.pattern, text, re.MULTILINE):
            if rule.unless and re.search(rule.unless, text, re.MULTILINE):
                continue
            return rule.output
    return None


def _stage_line_filter(text: str, cfg: FilterConfig) -> str:
    lines = text.splitlines()

    if cfg.strip_lines_matching:
        pat = re.compile(cfg.strip_lines_matching)
        lines = [l for l in lines if not pat.search(l)]

    if cfg.keep_lines_matching:
        pat = re.compile(cfg.keep_lines_matching)
        lines = [l for l in lines if pat.search(l)]

    return "\n".join(lines)


def _stage_truncate(text: str, cfg: FilterConfig) -> str:
    if not cfg.truncate_lines_at:
        return text
    n = cfg.truncate_lines_at
    lines = text.splitlines()
    result = []
    for line in lines:
        result.append(line[:n] + " …" if len(line) > n else line)
    return "\n".join(result)


def _stage_head_tail(text: str, cfg: FilterConfig) -> str:
    lines = text.splitlines()

    if cfg.head_lines and len(lines) > cfg.head_lines:
        kept = lines[: cfg.head_lines]
        omitted = len(lines) - cfg.head_lines
        kept.append(f"… {omitted} more lines omitted …")
        lines = kept

    elif cfg.tail_lines and len(lines) > cfg.tail_lines:
        kept = lines[-cfg.tail_lines :]
        omitted = len(lines) - cfg.tail_lines
        lines = [f"… {omitted} earlier lines omitted …"] + kept

    return "\n".join(lines)


def _stage_max_lines(text: str, cfg: FilterConfig) -> str:
    if not cfg.max_lines:
        return text
    lines = text.splitlines()
    if len(lines) > cfg.max_lines:
        omitted = len(lines) - cfg.max_lines
        lines = lines[: cfg.max_lines] + [f"… {omitted} lines truncated …"]
    return "\n".join(lines)


def _stage_on_empty(text: str, cfg: FilterConfig) -> str:
    if not text.strip() and cfg.on_empty:
        return cfg.on_empty
    return text


def run_pipeline(text: str, config: FilterConfig) -> str:
    """Run all 8 stages in order. Returns compressed output."""
    text = _stage_strip_ansi(text, config)
    text = _stage_replace(text, config)

    # match_output may short-circuit the rest of the pipeline
    short = _stage_match_output(text, config)
    if short is not None:
        return short

    text = _stage_line_filter(text, config)
    text = _stage_truncate(text, config)
    text = _stage_head_tail(text, config)
    text = _stage_max_lines(text, config)
    text = _stage_on_empty(text, config)

    return text
