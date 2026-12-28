"""Module with the specifications for labels."""

from typing import override

from sqlalchemy import ColumnElement, and_
from sqlmodel import col, exists, select

from .model import (
    Label,
    Person,
    Scene,
    SceneLabelLink,
    ScenePersonLink,
)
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


class HasLabelSceneSpec(SceneSpecification):
    """Filter on scens with a specific label."""

    def __init__(self, label_name: str) -> None:
        """Set the label name to search for."""
        self._label_name = label_name

    @override
    def as_sql(self) -> ColumnElement[bool]:
        """Create the SQL commands for this object."""
        return exists(
            select(1)
            .select_from(SceneLabelLink)
            .join(Label, col(Label.id) == SceneLabelLink.label_id)
            .where(
                and_(
                    col(SceneLabelLink.scene_id) == Scene.id,
                    col(Label.name) == self._label_name,
                )
            )
        )


class HasPersonSceneSpec(SceneSpecification):
    """Filter on scenes with a specific person."""

    def __init__(self, person_name: str) -> None:
        """Set the person name to search for."""
        self._person_name = person_name

    @override
    def as_sql(self) -> ColumnElement[bool]:
        """Create the SQL commands for this object."""
        return exists(
            select(1)
            .select_from(ScenePersonLink)
            .join(Person, col(Person.id) == ScenePersonLink.person_id)
            .where(
                and_(
                    col(ScenePersonLink.scene_id) == Scene.id,
                    col(Person.name) == self._person_name,
                )
            )
        )
