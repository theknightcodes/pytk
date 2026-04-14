"""Tests for hooks/installer.py — install(), uninstall(), _has_pytk()."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

import pytk.hooks.installer as installer_module
from pytk.hooks.installer import install, uninstall, _has_pytk, HOOK_ENTRY


@pytest.fixture()
def settings_path(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(installer_module, "SETTINGS_PATH", path)
    return path


class TestInstall:
    def test_creates_settings_if_missing(self, settings_path):
        install()
        assert settings_path.exists()
        data = json.loads(settings_path.read_text())
        pre_tool = data["hooks"]["PreToolUse"]
        assert any(_has_pytk(h) for h in pre_tool)

    def test_adds_hook_to_existing_settings(self, settings_path):
        settings_path.write_text(json.dumps({"other": "value"}))
        install()
        data = json.loads(settings_path.read_text())
        assert "other" in data  # existing key preserved
        assert any(_has_pytk(h) for h in data["hooks"]["PreToolUse"])

    def test_no_duplicate_install(self, settings_path):
        install()
        install()  # second call — should be idempotent
        data = json.loads(settings_path.read_text())
        hooks = data["hooks"]["PreToolUse"]
        pytk_hooks = [h for h in hooks if _has_pytk(h)]
        assert len(pytk_hooks) == 1

    def test_invalid_json_exits(self, settings_path):
        settings_path.write_text("{ bad json }")
        with pytest.raises(SystemExit):
            install()


class TestUninstall:
    def test_removes_hook(self, settings_path):
        install()
        uninstall()
        data = json.loads(settings_path.read_text())
        pre_tool = data["hooks"]["PreToolUse"]
        assert not any(_has_pytk(h) for h in pre_tool)

    def test_no_settings_file_is_safe(self, settings_path):
        # file doesn't exist — should not raise
        uninstall()

    def test_hook_not_present_is_safe(self, settings_path):
        settings_path.write_text(json.dumps({"hooks": {"PreToolUse": []}}))
        uninstall()  # should not raise


class TestHasPytk:
    def test_true_when_pytk_in_command(self):
        entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": "pytk rewrite"}]}
        assert _has_pytk(entry) is True

    def test_false_when_no_pytk(self):
        entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": "other tool"}]}
        assert _has_pytk(entry) is False

    def test_false_on_empty_hooks(self):
        assert _has_pytk({"hooks": []}) is False
