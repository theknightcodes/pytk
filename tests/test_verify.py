"""Tests for hooks/verify.py — check()."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import pytk.hooks.verify as verify_module
from pytk.hooks.verify import check


@pytest.fixture()
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(verify_module, "SETTINGS_PATH", path)
    return path


def _write_settings(path: Path, has_pytk: bool) -> None:
    if has_pytk:
        data = {
            "hooks": {
                "PreToolUse": [
                    {"matcher": "Bash", "hooks": [{"type": "command", "command": "pytk rewrite"}]}
                ]
            }
        }
    else:
        data = {"hooks": {"PreToolUse": []}}
    path.write_text(json.dumps(data))


class TestCheck:
    def test_exits_when_no_settings_file(self, settings_path):
        with pytest.raises(SystemExit) as exc:
            check()
        assert exc.value.code == 1

    def test_exits_on_invalid_json(self, settings_path):
        settings_path.write_text("{ broken")
        with pytest.raises(SystemExit):
            check()

    def test_exits_when_hook_missing(self, settings_path):
        _write_settings(settings_path, has_pytk=False)
        with pytest.raises(SystemExit) as exc:
            check()
        assert exc.value.code == 1

    def test_passes_when_hook_installed(self, settings_path):
        _write_settings(settings_path, has_pytk=True)
        # Should not raise
        check()
