"""Tests for the command rewriter."""

from pytk.hooks.rewriter import _rewrite


def test_rewrites_git_status():
    assert _rewrite("git status") == "pytk git status"


def test_rewrites_git_status_with_flags():
    assert _rewrite("git status -s") == "pytk git status -s"


def test_rewrites_pytest():
    assert _rewrite("pytest tests/") == "pytk python pytest tests/"


def test_rewrites_npm_install():
    assert _rewrite("npm install") == "pytk js npm install"


def test_rewrites_docker_ps():
    assert _rewrite("docker ps") == "pytk docker ps"


def test_passthrough_unknown():
    assert _rewrite("echo hello") == "echo hello"
    assert _rewrite("cat file.txt") == "cat file.txt"
    assert _rewrite("python script.py") == "python script.py"


def test_passthrough_partial_match():
    # "git" alone should NOT be rewritten (no trailing space match)
    result = _rewrite("git")
    assert result == "git"
