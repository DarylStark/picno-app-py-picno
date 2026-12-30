"""Tests for the model."""

from pytest import approx, raises
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, SQLModel, create_engine

from picno.model import Dimensions, Label, Scene, Video, VideoQuality


def test_scene_title_is_unique_per_video() -> None:
    """Test that scene titles are unique within each video."""
    engine = create_engine('sqlite://')
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        first_video = Video(physical_path='first.mp4')
        second_video = Video(physical_path='second.mp4')
        session.add_all([first_video, second_video])
        session.commit()

        session.add_all(
            [
                Scene(video_id=first_video.id, title='Intro'),
                Scene(video_id=second_video.id, title='Intro'),
            ]
        )
        session.commit()

        session.add(Scene(video_id=first_video.id, title='Intro'))
        with raises(IntegrityError):
            session.commit()


def test_label_no_group() -> None:
    """Test the `group` method of a label that has no group."""
    label = Label(name='test_label')
    assert label.group is None
    assert label.label_name is None


def test_label_with_group() -> None:
    """Test the `group` method of a label that has a group."""
    label = Label(name='group:test_label')
    assert label.group == 'group'
    assert label.label_name == 'test_label'


def test_dimensions_aspect_ratio() -> None:
    """Test the `aspect_ratio` method of the `Dimensions` model.

    Tests if the `aspect_ratio` gives the correct value.
    """
    dimensions = Dimensions(width=3456, height=2160)
    assert dimensions.aspect_ratio == 1.6


def test_dimensions_megapixels() -> None:
    """Test the `megapixel` method of the `Dimensions` model.

    Tests if the `megapixel` gives the correct value.
    """
    dimensions = Dimensions(width=3456, height=2160)
    assert dimensions.megapixels == 7.46496


def test_video_pixel_density_no_bitrate() -> None:
    """Test the `pixel_density` method of the `Video` model.

    Test that it doesn't give a value back when there is no bitrate.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
    )
    assert video.pixel_density is None


def test_video_pixel_density_no_fps() -> None:
    """Test the `pixel_density` method of the `Video` model.

    Test that it doesn't give a value back when there is no fps.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        bitrate_in_bps=8_000_000,
    )
    assert video.pixel_density is None


def test_video_pixel_density_bitrate_and_fps() -> None:
    """Test the `pixel_density` method of the `Video` model.

    Test that it gives the correct value when a bitrate and fps is given.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
        bitrate_in_bps=8_000_000,
    )
    assert video.pixel_density == approx(0.1286, rel=1e-3, abs=1e-6)


def test_video_quality_no_bitrate() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it doesn't give a value back when there is no bitrate.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
    )
    assert video.quality is None


def test_video_quality_no_fps() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it doesn't give a value back when there is no fps.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        bitrate_in_bps=8_000_000,
    )
    assert video.quality is None


def test_video_quality_bitrate_and_fps_low() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it gives the correct value when a bitrate and fps is given.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
        bitrate_in_bps=3_000_000,
    )
    assert video.quality is VideoQuality.LOW


def test_video_quality_bitrate_and_fps_average() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it gives the correct value when a bitrate and fps is given.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
        bitrate_in_bps=4_000_000,
    )
    assert video.quality is VideoQuality.AVERAGE


def test_video_quality_bitrate_and_fps_high() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it gives the correct value when a bitrate and fps is given.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
        bitrate_in_bps=8_000_000,
    )
    assert video.quality is VideoQuality.HIGH


def test_video_quality_bitrate_and_fps_very_high() -> None:
    """Test the `quality` method of the `Video` model.

    Test that it gives the correct value when a bitrate and fps is given.
    """
    video = Video(
        id=1,
        physical_path=__file__,
        width=1920,
        height=1080,
        duration=10,
        primary_video_fps=30,
        bitrate_in_bps=15_000_000,
    )
    assert video.quality is VideoQuality.VERY_HIGH
