"""Module with the specifications for videos."""

from .model import (
    Video,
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
