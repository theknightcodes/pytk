"""Tests for core/tee.py — save_tee and rotation."""

from __future__ import annotations

import time
from pathlib import Path
from unittest.mock import patch

import pytest

import pytk.core.tee as tee_module
from pytk.core.tee import save_tee, MAX_FILES


@pytest.fixture()
def tmp_tee_dir(tmp_path, monkeypatch):
    tee_dir = tmp_path / "tee"
    monkeypatch.setattr(tee_module, "TEE_DIR", tee_dir)
    return tee_dir


class TestSaveTee:
    def test_creates_file_with_output(self, tmp_tee_dir):
        path = save_tee("git-status", "fatal: not a repo")
        assert path.exists()
        assert "fatal: not a repo" in path.read_text()

    def test_filename_contains_name(self, tmp_tee_dir):
        path = save_tee("pytest", "FAILED 3")
        assert "pytest" in path.name

    def test_prints_path_to_stderr(self, tmp_tee_dir, capsys):
        path = save_tee("docker-ps", "error")
        captured = capsys.readouterr()
        assert str(path) in captured.err
        assert "pytk" in captured.err

    def test_creates_tee_dir_if_missing(self, tmp_tee_dir):
        assert not tmp_tee_dir.exists()
        save_tee("cmd", "out")
        assert tmp_tee_dir.exists()


class TestRotate:
    def test_rotates_when_over_limit(self, tmp_tee_dir):
        tmp_tee_dir.mkdir(parents=True)
        # Pre-create MAX_FILES files with different mtimes
        for i in range(MAX_FILES):
            f = tmp_tee_dir / f"old-{i:02d}.txt"
            f.write_text(f"file {i}")
            # stagger mtimes so sort is deterministic
            t = 1_000_000 + i
            import os
            os.utime(f, (t, t))

        # One more save should trigger rotation — oldest deleted
        save_tee("new-cmd", "new output")

        files = list(tmp_tee_dir.glob("*.txt"))
        assert len(files) <= MAX_FILES
        # The oldest file (old-00.txt) should be gone
        assert not (tmp_tee_dir / "old-00.txt").exists()

    def test_no_rotation_under_limit(self, tmp_tee_dir):
        tmp_tee_dir.mkdir(parents=True)
        for i in range(5):
            (tmp_tee_dir / f"f{i}.txt").write_text("x")

        save_tee("cmd", "out")
        files = list(tmp_tee_dir.glob("*.txt"))
        assert len(files) == 6
