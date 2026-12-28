"""Tests for scene database queries."""

from picno.database import RetrieveOption, SortField, SortOrder
from picno.database_sql import DatabaseSql
from picno.model import Scene, Video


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
