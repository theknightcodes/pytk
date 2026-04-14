"""Tests for the 8-stage filter pipeline."""

import pytest
from pytk.core.pipeline import FilterConfig, ReplaceRule, MatchOutputRule, run_pipeline


def test_strip_ansi():
    cfg = FilterConfig(strip_ansi=True)
    assert run_pipeline("\033[32mGreen\033[0m text", cfg) == "Green text"


def test_strip_ansi_disabled():
    cfg = FilterConfig(strip_ansi=False)
    result = run_pipeline("\033[32mGreen\033[0m", cfg)
    assert "\033[32m" in result


def test_replace_single():
    cfg = FilterConfig(replace=[ReplaceRule(pattern=r"foo", replacement="bar")])
    assert run_pipeline("foo baz foo", cfg) == "bar baz bar"


def test_replace_chained():
    cfg = FilterConfig(replace=[
        ReplaceRule(pattern=r"hello", replacement="hi"),
        ReplaceRule(pattern=r"hi",    replacement="hey"),
    ])
    assert run_pipeline("hello world", cfg) == "hey world"


def test_match_output_short_circuits():
    cfg = FilterConfig(
        match_output=[MatchOutputRule(pattern=r"clean", output="✓ Clean")],
        strip_lines_matching=r".*",  # would erase everything if reached
    )
    assert run_pipeline("working tree clean", cfg) == "✓ Clean"


def test_match_output_unless_skips():
    cfg = FilterConfig(
        match_output=[
            MatchOutputRule(pattern=r"clean", output="✓ Clean", unless=r"error")
        ]
    )
    # "unless" matches → rule skipped
    assert run_pipeline("clean but error present", cfg) == "clean but error present"


def test_strip_lines_matching():
    cfg = FilterConfig(strip_lines_matching=r"^PASSED")
    text = "PASSED test_a\nFAILED test_b\nPASSED test_c"
    assert run_pipeline(text, cfg) == "FAILED test_b"


def test_keep_lines_matching():
    cfg = FilterConfig(keep_lines_matching=r"FAILED")
    text = "PASSED test_a\nFAILED test_b\nPASSED test_c"
    assert run_pipeline(text, cfg) == "FAILED test_b"


def test_truncate_lines_at():
    cfg = FilterConfig(truncate_lines_at=10)
    result = run_pipeline("short\n" + "a" * 20, cfg)
    lines = result.splitlines()
    assert lines[0] == "short"
    assert lines[1].endswith(" …")
    assert len(lines[1]) <= 13  # 10 chars + " …"


def test_head_lines():
    cfg = FilterConfig(head_lines=2)
    text = "\n".join([f"line{i}" for i in range(5)])
    result = run_pipeline(text, cfg)
    assert "line0" in result
    assert "line1" in result
    assert "3 more lines omitted" in result


def test_tail_lines():
    cfg = FilterConfig(tail_lines=2)
    text = "\n".join([f"line{i}" for i in range(5)])
    result = run_pipeline(text, cfg)
    assert "line3" in result
    assert "line4" in result
    assert "3 earlier lines omitted" in result


def test_max_lines():
    cfg = FilterConfig(max_lines=3)
    text = "\n".join([f"line{i}" for i in range(6)])
    result = run_pipeline(text, cfg)
    assert result.count("\n") == 3  # 3 lines + truncation message
    assert "3 lines truncated" in result


def test_on_empty_triggered():
    cfg = FilterConfig(
        strip_lines_matching=r".*",
        on_empty="Nothing here.",
    )
    assert run_pipeline("remove me", cfg) == "Nothing here."


def test_on_empty_not_triggered():
    cfg = FilterConfig(on_empty="Nothing here.")
    assert run_pipeline("keep me", cfg) == "keep me"


def test_strip_and_keep_both_apply():
    # strip removes PASSED lines, keep then removes everything except FAILED
    cfg = FilterConfig(
        strip_ansi=True,
        strip_lines_matching=r"\bPASSED\b",
        keep_lines_matching=r"FAILED",
    )
    text = "test_a PASSED          [ 1%]\ntest_b FAILED          [ 2%]\ntest_c PASSED          [ 3%]"
    assert run_pipeline(text, cfg) == "test_b FAILED          [ 2%]"


def test_pipeline_order_strip_then_filter():
    # ANSI stripped before line filter so regex works cleanly
    cfg = FilterConfig(
        strip_ansi=True,
        strip_lines_matching=r"^PASSED",
    )
    text = "\033[32mPASSED\033[0m test_a\nFAILED test_b"
    assert run_pipeline(text, cfg) == "FAILED test_b"
