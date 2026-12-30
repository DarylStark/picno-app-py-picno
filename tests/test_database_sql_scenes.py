"""Tests for scene database queries."""

import pytest

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.database import RetrieveOption, SortField, SortOrder
from picno.database_sql import DatabaseSql
from picno.exceptions import (
    FilterError,
    InvalidFilterFieldError,
    InvalidFilterValueError,
    VideoAlreadyExistsError,
    VideoNotFoundError,
)
from picno.model import Scene, Video
from picno.resource_filter import ResourceFilterBuilder


def test_renaming_video_uses_video_specific_errors(
    empty_db: DatabaseSql,
) -> None:
    """Report a missing or duplicate video with the matching exception."""
    empty_db.create_videos_from_objects(
        [
            Video(physical_path='first.mp4', title='First'),
            Video(physical_path='second.mp4', title='Second'),
        ]
    )

    with pytest.raises(VideoAlreadyExistsError, match='Second'):
        empty_db.rename_video('First', 'Second')

    with pytest.raises(VideoNotFoundError, match='Missing'):
        empty_db.rename_video('Missing', 'Third')


def test_missing_video_error_reports_the_requested_id(
    empty_db: DatabaseSql,
) -> None:
    """Include the requested video ID in the missing-video message."""
    with pytest.raises(VideoNotFoundError, match='999'):
        empty_db.create_scenes(video_id=999, titles=['Opening'])


def test_invalid_filter_input_raises_filter_errors() -> None:
    """Use filter-specific errors for invalid values and fields."""
    builder = ResourceFilterBuilder(Scene)

    with pytest.raises(InvalidFilterValueError, match='integer'):
        builder.convert_arguments_to_filter_objects({'id': 'not-an-integer'})

    with pytest.raises(InvalidFilterFieldError, match='unknown'):
        builder.convert_arguments_to_filter_objects({'unknown': 'value'})

    assert issubclass(InvalidFilterValueError, FilterError)
    assert issubclass(InvalidFilterFieldError, FilterError)


def test_scenes_can_be_sorted_by_effective_title(
    empty_db: DatabaseSql,
) -> None:
    """Sort scenes by their displayed title, including the video title."""
    empty_db.create_videos_from_objects(
        [
            Video(
                physical_path='beta.mp4',
                title='Beta',
                scenes=[Scene(title='A scene')],
            ),
            Video(
                physical_path='alpha.mp4',
                title='Alpha',
                scenes=[Scene(title='Z scene')],
            ),
            Video(
                physical_path='middle.mp4',
                title='Middle',
                scenes=[Scene()],
            ),
        ]
    )

    scenes = empty_db.get_scenes(
        sorting=[SortField('effective_title', SortOrder.ASC)],
        options=[RetrieveOption.LOAD_SCENE_VIDEO],
    )

    assert [scene.effective_title for scene in scenes] == [
        'Alpha - Z scene',
        'Beta - A scene',
        'Middle',
    ]


def test_scenes_can_be_filtered_by_video_title(
    empty_db: DatabaseSql,
) -> None:
    """Filter scenes by the title of their related video."""
    empty_db.create_videos_from_objects(
        [
            Video(
                physical_path='alpha.mp4',
                title='Alpha',
                scenes=[Scene(title='Opening')],
            ),
            Video(
                physical_path='beta.mp4',
                title='Beta',
                scenes=[Scene(title='Opening')],
            ),
        ]
    )
    filter_builder = ResourceFilterBuilder(Scene)
    specification = filter_builder.convert_arguments_to_filter_objects(
        {'video_title': '=Alpha'}
    ).as_spec()
    scenes = empty_db.get_scenes(
        specification=specification,
        options=[RetrieveOption.LOAD_SCENE_VIDEO],
    )

    assert [scene.video_title for scene in scenes] == ['Alpha']


def test_scenes_can_be_filtered_by_effective_title(
    empty_db: DatabaseSql,
) -> None:
    """Filter scenes by a hybrid title through the generic filter builder."""
    empty_db.create_videos_from_objects(
        [
            Video(
                physical_path='feature.mp4',
                title='Feature Film',
                scenes=[Scene(title='Opening')],
            ),
            Video(
                physical_path='documentary.mp4',
                title='Documentary',
                scenes=[Scene(title='Opening')],
            ),
        ]
    )
    filter_builder = ResourceFilterBuilder(Scene)

    assert filter_builder.fields['effective_title'].type is str
    assert '_effective_title_expression' not in filter_builder.fields
    argument_names = {
        parameter.name
        for parameter in CliFilterArgGenerator(
            filter_builder
        ).signature_parameters
    }
    assert 'effective_title' in argument_names
    assert '_effective_title_expression' not in argument_names

    specification = filter_builder.convert_arguments_to_filter_objects(
        {'effective_title': '=Feature Film - Opening'}
    ).as_spec()
    scenes = empty_db.get_scenes(
        specification=specification,
        options=[RetrieveOption.LOAD_SCENE_VIDEO],
    )

    assert [scene.effective_title for scene in scenes] == [
        'Feature Film - Opening'
    ]
