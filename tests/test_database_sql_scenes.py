"""Tests for scene database queries."""

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.database import RetrieveOption, SortField, SortOrder
from picno.database_sql import DatabaseSql
from picno.model import Scene, Video
from picno.resource_filter import ResourceFilterBuilder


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
