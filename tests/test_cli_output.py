"""Tests for CLI output formatting."""

from picno.cli_output import _format_timepoint


def test_format_timepoint() -> None:
    """Render seconds as hh:mm:ss without wrapping after 24 hours."""
    assert _format_timepoint(3723) == '01:02:03'
    assert _format_timepoint(90061) == '25:01:01'
    assert _format_timepoint(61.9) == '00:01:01'
    assert _format_timepoint(None) is None
