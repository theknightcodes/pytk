"""Tests for CLI subcommands via CliRunner — git, python, js, docker, sys, aws."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from pytk.main import app

runner = CliRunner()


def _mock_run(code=0):
    """Patch run_filtered to return given exit code without running real subprocess."""
    return patch("pytk.core.runner.run_filtered", return_value=code)


class TestGitCommands:
    def test_status_invoked(self):
        with patch("pytk.cmds.git.run_filtered", return_value=0) as mock:
            result = runner.invoke(app, ["git", "status"])
            mock.assert_called_once()
            args = mock.call_args[0]
            assert "git" in args[0] and "status" in args[0]

    def test_log_invoked(self):
        with patch("pytk.cmds.git.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["git", "log"])
            mock.assert_called_once()
            cmd = mock.call_args[0][0]
            assert "log" in cmd and "--oneline" in cmd

    def test_log_n_option(self):
        with patch("pytk.cmds.git.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["git", "log", "-n", "5"])
            cmd = mock.call_args[0][0]
            assert "-5" in cmd

    def test_diff_invoked(self):
        with patch("pytk.cmds.git.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["git", "diff"])
            cmd = mock.call_args[0][0]
            assert "diff" in cmd

    def test_branch_invoked(self):
        with patch("pytk.cmds.git.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["git", "branch"])
            cmd = mock.call_args[0][0]
            assert "branch" in cmd


class TestPythonCommands:
    def test_pytest_invoked(self):
        with patch("pytk.cmds.python_cmd.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["python", "pytest"])
            cmd = mock.call_args[0][0]
            assert "pytest" in cmd

    def test_pip_invoked(self):
        with patch("pytk.cmds.python_cmd.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["python", "pip", "install", "requests"])
            cmd = mock.call_args[0][0]
            assert "pip" in cmd

    def test_ruff_invoked(self):
        with patch("pytk.cmds.python_cmd.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["python", "ruff", "check", "."])
            cmd = mock.call_args[0][0]
            assert "ruff" in cmd


class TestJsCommands:
    def test_npm_invoked(self):
        with patch("pytk.cmds.js.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["js", "npm", "install"])
            mock.assert_called_once()

    def test_pnpm_invoked(self):
        with patch("pytk.cmds.js.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["js", "pnpm", "install"])
            mock.assert_called_once()


class TestDockerCommands:
    def test_ps_invoked(self):
        with patch("pytk.cmds.docker.run_filtered", return_value=0) as mock:
            runner.invoke(app, ["docker", "ps"])
            cmd = mock.call_args[0][0]
            assert "docker" in cmd and "ps" in cmd


class TestMainMetaCommands:
    def test_init_calls_install(self):
        with patch("pytk.hooks.installer.install") as mock:
            runner.invoke(app, ["init"])
            mock.assert_called_once()

    def test_uninstall_calls_uninstall(self):
        with patch("pytk.hooks.installer.uninstall") as mock:
            runner.invoke(app, ["uninstall"])
            mock.assert_called_once()

    def test_verify_calls_check(self):
        with patch("pytk.hooks.verify.check") as mock:
            runner.invoke(app, ["verify"])
            mock.assert_called_once()

    def test_gain_calls_show_gain(self):
        with patch("pytk.core.tracking.show_gain") as mock:
            runner.invoke(app, ["gain"])
            mock.assert_called_once()
