"""Module with the specifications for labels."""

from .model import Scene
from .specs import (
    AllSpecification,
    ParentSpecification,
    Specification,
    StrIsSpecification,
)

SceneSpecification = Specification[Scene]
SceneAllSpecification = AllSpecification[Scene]


class NameIsSceneSpec(ParentSpecification[Scene]):
    """Specification for when the name should be the same."""

    def __init__(self, name: str, case_insensitive: bool = True) -> None:
        """Set the given values."""
        super().__init__(
            StrIsSpecification(Scene, 'title', name, case_insensitive)
        )
