"""Tests for CLI output formatting."""

from rich.console import Console

from picno.cli_output import OutputFormatScene, _format_timepoint
from picno.model import Scene, Video


def test_format_timepoint() -> None:
    """Render seconds as hh:mm:ss without wrapping after 24 hours."""
    assert _format_timepoint(3723) == '01:02:03'
    assert _format_timepoint(90061) == '25:01:01'
    assert _format_timepoint(61.9) == '00:01:01'
    assert _format_timepoint(None) is None


def test_scene_table_formats_start_and_end_timepoints() -> None:
    """Format the scene start and end values in table output."""
    console = Console(record=True, force_terminal=False)
    formatter = OutputFormatScene(console)
    scene = Scene(
        video=Video(physical_path='video.mp4', title='Video'),
        title='Scene',
        start=3723,
        end=90061,
    )

    formatter.as_table([scene])

    output = console.export_text()
    assert '01:02:03' in output
    assert '25:01:01' in output
