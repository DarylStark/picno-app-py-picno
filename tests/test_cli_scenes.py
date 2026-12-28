"""Tests for scene CLI helpers."""

import pytest
from typer import BadParameter

from picno.cli_scenes import _timepoint_to_seconds


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('00:00:00', 0.0),
        ('01:02:03', 3723.0),
        ('12:34:56', 45296.0),
    ],
)
def test_timepoint_to_seconds(value: str, expected: float) -> None:
    """Convert an hh:mm:ss timepoint to seconds."""
    assert _timepoint_to_seconds(value) == expected


def test_timepoint_to_seconds_preserves_missing_value() -> None:
    """Keep an omitted timepoint unset."""
    assert _timepoint_to_seconds(None) is None


@pytest.mark.parametrize(
    'value',
    ['1:02:03', '01:60:03', '01:02:60', '01:02'],
)
def test_timepoint_to_seconds_rejects_invalid_format(value: str) -> None:
    """Reject malformed timepoints and out-of-range minutes or seconds."""
    with pytest.raises(BadParameter):
        _timepoint_to_seconds(value)
