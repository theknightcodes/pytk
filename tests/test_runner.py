"""Tests for core/runner.py — run_filtered and run_passthrough."""

from __future__ import annotations

import sys
from unittest.mock import MagicMock, patch

import pytest

from pytk.core.runner import run_filtered, run_passthrough


def _fake_result(stdout="", stderr="", returncode=0):
    r = MagicMock()
    r.stdout = stdout
    r.stderr = stderr
    r.returncode = returncode
    return r


class TestRunFiltered:
    def test_success_with_filter(self, capsys):
        raw = "PASSED test_a\nFAILED test_b"
        with (
            patch("pytk.core.runner.subprocess.run", return_value=_fake_result(stdout=raw)),
            patch("pytk.core.runner.load_filter") as mock_load,
            patch("pytk.core.runner.tracking.record") as mock_record,
        ):
            from pytk.core.pipeline import FilterConfig
            mock_load.return_value = FilterConfig(keep_lines_matching=r"FAILED")
            code = run_filtered(["pytest"], "pytest")

        assert code == 0
        captured = capsys.readouterr()
        assert "FAILED test_b" in captured.out
        assert "PASSED" not in captured.out
        mock_record.assert_called_once()

    def test_success_no_filter_passthrough(self, capsys):
        raw = "some output"
        with (
            patch("pytk.core.runner.subprocess.run", return_value=_fake_result(stdout=raw)),
            patch("pytk.core.runner.load_filter", return_value=None),
            patch("pytk.core.runner.tracking.record") as mock_record,
        ):
            code = run_filtered(["echo", "hi"], "unknown-cmd")

        assert code == 0
        captured = capsys.readouterr()
        assert "some output" in captured.out
        mock_record.assert_not_called()

    def test_failure_prints_raw_to_stderr(self, capsys, tmp_path):
        raw = "fatal: not a git repository"
        with (
            patch("pytk.core.runner.subprocess.run", return_value=_fake_result(stdout=raw, returncode=128)),
            patch("pytk.core.runner.save_tee") as mock_tee,
        ):
            code = run_filtered(["git", "status"], "git-status")

        assert code == 128
        captured = capsys.readouterr()
        assert "fatal" in captured.err
        mock_tee.assert_called_once()

    def test_stderr_merged_into_raw(self, capsys):
        with (
            patch("pytk.core.runner.subprocess.run",
                  return_value=_fake_result(stdout="out\n", stderr="err\n", returncode=0)),
            patch("pytk.core.runner.load_filter", return_value=None),
            patch("pytk.core.runner.tracking.record"),
        ):
            run_filtered(["cmd"], "x")

        out = capsys.readouterr().out
        assert "out" in out
        assert "err" in out


class TestRunPassthrough:
    def test_returns_exit_code(self):
        with patch("pytk.core.runner.subprocess.run", return_value=_fake_result(returncode=42)):
            code = run_passthrough(["false"])
        assert code == 42

    def test_passes_cmd_directly(self):
        with patch("pytk.core.runner.subprocess.run") as mock_run:
            mock_run.return_value = _fake_result()
            run_passthrough(["ls", "-la"])
            mock_run.assert_called_once_with(["ls", "-la"])
