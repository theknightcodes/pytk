"""
Loads TOML filter files and returns a FilterConfig.

Priority (first match wins):
  1. .pytk/filters/<name>.toml   — project-local
  2. ~/.config/pytk/<name>.toml  — user-global
  3. pytk/filters/<name>.toml    — built-in (shipped with package)
  4. None                         — passthrough, no filtering
"""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path

from pytk.core.pipeline import FilterConfig, MatchOutputRule, ReplaceRule

# Built-in filters ship alongside the package
_BUILTIN_DIR = Path(__file__).parent.parent / "filters"
_USER_DIR = Path.home() / ".config" / "pytk"
_PROJECT_DIR = Path(".pytk") / "filters"


def _filter_paths(name: str) -> list[Path]:
    return [
        _PROJECT_DIR / f"{name}.toml",
        _USER_DIR / f"{name}.toml",
        _BUILTIN_DIR / f"{name}.toml",
    ]


@lru_cache(maxsize=128)
def load_filter(name: str) -> FilterConfig | None:
    """Load filter config for a named command. Returns None if not found."""
    for path in _filter_paths(name):
        if path.exists():
            with open(path, "rb") as f:
                data = tomllib.load(f)
            return _parse_config(data.get("filter", {}))
    return None


def _parse_config(raw: dict) -> FilterConfig:
    replace_rules = [
        ReplaceRule(pattern=r["pattern"], replacement=r.get("replacement", ""))
        for r in raw.get("replace", [])
    ]
    match_rules = [
        MatchOutputRule(
            pattern=r["pattern"],
            output=r["output"],
            unless=r.get("unless"),
        )
        for r in raw.get("match_output", [])
    ]
    return FilterConfig(
        strip_ansi=raw.get("strip_ansi", True),
        replace=replace_rules,
        match_output=match_rules,
        strip_lines_matching=raw.get("strip_lines_matching"),
        keep_lines_matching=raw.get("keep_lines_matching"),
        truncate_lines_at=raw.get("truncate_lines_at"),
        head_lines=raw.get("head_lines"),
        tail_lines=raw.get("tail_lines"),
        max_lines=raw.get("max_lines"),
        on_empty=raw.get("on_empty"),
    )
