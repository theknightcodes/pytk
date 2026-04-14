"""
Runs inline [[tests]] defined inside each TOML filter file.
Validates that every filter behaves as documented.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from pytk.core.config import _parse_config
from pytk.core.pipeline import run_pipeline

FILTERS_DIR = Path(__file__).parent.parent / "pytk" / "filters"


def _collect_filter_tests():
    cases = []
    for toml_path in sorted(FILTERS_DIR.glob("*.toml")):
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)
        for test in data.get("tests", []):
            cases.append((toml_path.stem, test, data.get("filter", {})))
    return cases


@pytest.mark.parametrize("filter_name,test,raw_filter", _collect_filter_tests())
def test_filter_inline(filter_name: str, test: dict, raw_filter: dict):
    config = _parse_config(raw_filter)
    result = run_pipeline(test["input"], config)
    assert result == test["output"], (
        f"Filter [{filter_name}] test '{test.get('name', '?')}' failed:\n"
        f"  Input:    {test['input']!r}\n"
        f"  Expected: {test['output']!r}\n"
        f"  Got:      {result!r}"
    )


def test_all_filter_files_loadable():
    """Every .toml in filters/ must be parseable."""
    for toml_path in FILTERS_DIR.glob("*.toml"):
        with open(toml_path, "rb") as f:
            data = tomllib.load(f)
        assert "filter" in data, f"{toml_path.name} missing [filter] section"
