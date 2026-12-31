"""Tests for paths configured in project files."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from picno.cli_main import app


@pytest.mark.parametrize('absolute_paths', [False, True])
def test_cli_resolves_project_paths_from_project_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    absolute_paths: bool,
) -> None:
    """Resolve project paths independently of the working directory."""
    project_directory = tmp_path / 'project'
    data_directory = project_directory / 'media'
    working_directory = tmp_path / 'working'
    data_directory.mkdir(parents=True)
    working_directory.mkdir()
    shutil.copyfile(
        Path(__file__).parent / 'unmanaged_project' / 'image_001.jpg',
        data_directory / 'image_001.jpg',
    )
    shutil.copyfile(
        Path(__file__).parent
        / 'unmanaged_project'
        / 'sub_folder'
        / 'example-video-001.mp4',
        data_directory / 'example-video-001.mp4',
    )
    project_file = project_directory / 'picno.json'
    data_folder = data_directory if absolute_paths else Path('media')
    database_path = (
        project_directory / 'catalog.db'
        if absolute_paths
        else Path('catalog.db')
    )
    project_file.write_text(
        json.dumps(
            {
                'name': 'Test project',
                'data_folder': str(data_folder),
                'project_type': 'unmanaged',
                'database_str': f'sqlite:///{database_path}',
            }
        ),
        encoding='utf-8',
    )
    monkeypatch.chdir(working_directory)

    result = CliRunner().invoke(
        app,
        ['--project-file', str(project_file), 'media', 'sync'],
    )

    assert result.exit_code == 0, result.output
    assert 'Added 2 images' in result.output
    assert (project_directory / 'catalog.db').is_file()
    assert not (working_directory / 'catalog.db').exists()

    result = CliRunner().invoke(
        app,
        ['--project-file', str(project_file), 'images', 'update-metadata'],
    )

    assert result.exit_code == 0, result.output
    assert 'Update metadata for 1 images' in result.output

    result = CliRunner().invoke(
        app,
        ['--project-file', str(project_file), 'videos', 'update-metadata'],
    )

    assert result.exit_code == 0, result.output
    assert 'Update metadata for 1 images' in result.output
