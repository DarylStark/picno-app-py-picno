"""Tests for the ProjectManager class."""

import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from picno.exceptions import ImageFileNotFoundError
from picno.model import Video
from picno.project import Project, ProjectType
from picno.project_manager import MediaType, ProjectManager


@pytest.mark.parametrize(
    ('creation_time', 'expected_date'),
    [
        ('2024-01-02T03:04:05', datetime(2024, 1, 2, 3, 4, 5, tzinfo=UTC)),
        (
            '2024-01-02T03:04:05+02:00',
            datetime(
                2024,
                1,
                2,
                3,
                4,
                5,
                tzinfo=timezone(timedelta(hours=2)),
            ),
        ),
    ],
)
def test_video_creation_time_is_timezone_aware(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    creation_time: str,
    expected_date: datetime,
) -> None:
    """Make video creation times aware while preserving existing offsets."""
    data_folder = tmp_path / 'media'
    data_folder.mkdir()
    video_file = data_folder / 'video.mp4'
    video_file.write_bytes(b'video')

    manager = ProjectManager(
        Project(
            name='Unmanaged project',
            data_folder=data_folder,
            project_type=ProjectType.UNMANAGED,
            database_str=f'sqlite:///{tmp_path / "test.db"}',
        )
    )
    probe_output = json.dumps(
        {'format': {'tags': {'creation_time': creation_time}}, 'streams': []}
    )
    monkeypatch.setattr(
        'picno.project_manager.subprocess.run',
        lambda *args, **kwargs: SimpleNamespace(stdout=probe_output),
    )

    video = Video(physical_path=str(video_file))
    manager.set_video_metadata(video)

    assert video.date == expected_date
    assert video.date is not None
    assert video.date.tzinfo is not None
    manager.database.close()


def test_get_image_object_from_file_invalid_file() -> None:
    """Test if we get an error when importing a non-existing file."""
    manager = ProjectManager(
        Project(
            name='Unmanaged project',
            data_folder='./tests/unmanaged_project',
            project_type=ProjectType.UNMANAGED,
            database_str='sqlite:///./picno.db',
        )
    )

    with pytest.raises(ImageFileNotFoundError):
        manager.create_image_object_from_file(
            Path('./tests/unmanaged_project/not_existing.jpg')
        )


def test_get_image_object_from_file_valid_file() -> None:
    """Test if we get the correct information from a real file."""
    manager = ProjectManager(
        Project(
            name='Unmanaged project',
            data_folder='./tests/unmanaged_project',
            project_type=ProjectType.UNMANAGED,
            database_str='sqlite:///./picno.db',
        )
    )

    filename = Path('./tests/unmanaged_project/image_001.jpg')
    image = manager.create_image_object_from_file(filename)

    assert image.physical_file == filename
    assert image.title == 'image_001'
    assert image.width == 100
    assert image.height == 68
    assert image.camera_make == 'Canon'
    assert image.camera_model == 'Canon EOS 40D'
    assert image.orientation == 1
    assert image.focal_length == 135.0
    assert image.f_number == 7.1
    assert image.exposure_time == 0.00625
    assert image.iso == 100


def test_scan_data_directory() -> None:
    """Test scanning the data directory."""
    manager = ProjectManager(
        Project(
            name='Unmanaged project',
            data_folder='./tests/unmanaged_project',
            project_type=ProjectType.UNMANAGED,
            database_str='sqlite:///./picno.db',
        )
    )
    new_files = manager.scan_directory(Path('./tests/unmanaged_project'))

    videos = [video for video in new_files if video[1] == MediaType.VIDEO]
    images = [image for image in new_files if image[1] == MediaType.IMAGE]

    assert len(new_files) == 8
    assert len(videos) == 2
    assert len(images) == 6
