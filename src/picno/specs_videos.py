"""Module with the specifications for videos."""

from typing import override

from sqlalchemy import ColumnElement, and_
from sqlmodel import col, exists, select

from .model import (
    Label,
    Video,
    VideoLabelLink,
)
from .specs import (
    AllSpecification,
    NumercFieldSpecification,
    ParentSpecification,
    Specification,
    StrIsSpecification,
)

VideoSpecification = Specification[Video]
VideoAllSpecification = AllSpecification[Video]


class NameIsVideoSpec(ParentSpecification[Video]):
    """Specification for when the name should be the same."""

    def __init__(self, name: str, case_insensitive: bool = True) -> None:
        """Set the given values."""
        super().__init__(
            StrIsSpecification(Video, 'title', name, case_insensitive)
        )


class IdIsVideoSpec(ParentSpecification[Video]):
    """Specification for when the id should be the same."""

    def __init__(self, id: int) -> None:
        """Set the given values."""
        super().__init__(NumercFieldSpecification(Video, 'id', id))


class Sha256IsVideoSpec(ParentSpecification[Video]):
    """Specification for when the sha256 should be the same."""

    def __init__(self, sha256: str) -> None:
        """Set the given values."""
        super().__init__(
            StrIsSpecification(Video, 'sha256', sha256, case_insensitive=False)
        )


class PathNameIsVideoSpec(ParentSpecification[Video]):
    """Specification for when the path should be the same."""

    def __init__(self, path: str, case_insensitive: bool = True) -> None:
        """Set the given values."""
        super().__init__(
            StrIsSpecification(Video, 'physical_path', path, case_insensitive)
        )


class HasLabelVideoSpec(VideoSpecification):
    """Filter on videos with a specific label."""

    def __init__(self, label_name: str) -> None:
        """Set the label name to search for."""
        self._label_name = label_name

    @override
    def as_sql(self) -> ColumnElement[bool]:
        """Create the SQL commands for this object."""
        return exists(
            select(1)
            .select_from(VideoLabelLink)
            .join(Label, col(Label.id) == VideoLabelLink.label_id)
            .where(
                and_(
                    col(VideoLabelLink.video_id) == Video.id,
                    col(Label.name) == self._label_name,
                )
            )
        )
