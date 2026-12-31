"""Module with the database abstraction."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum

from picno.specs_scenes import SceneSpecification
from picno.specs_videos import VideoSpecification

from .model import Image, Label, Person, ResourceStatus, Scene, Video
from .specs_images import ImageSpecification
from .specs_labels import LabelSpecification
from .specs_persons import PersonSpecification

SelectCallbackLabel = Callable[[Sequence[Label]], bool]
SelectCallbackPerson = Callable[[Sequence[Person]], bool]
SelectCallbackImage = Callable[[Sequence[Image]], bool]
SelectCallbackVideo = Callable[[Sequence[Video]], bool]
SelectCallbackScene = Callable[[Sequence[Scene]], bool]


class UnsetType:
    """Sentinal type."""

    __slots__ = ()


UNSET = UnsetType()


class SortOrder(Enum):
    """Specify a sorting order."""

    ASC = 1
    DESC = 2


@dataclass
class SortField:
    """Class to specify a sorting."""

    field: str
    order: SortOrder
    case_sensitive_sort: bool = True


class RetrieveOption(Enum):
    """Options for retrieving resources."""

    LOAD_PERSON_LABELS = 1
    LOAD_IMAGE_LABELS = 2
    LOAD_IMAGE_PERSONS = 3
    LOAD_VIDEO_SCENES = 4
    LOAD_VIDEO_LABELS = 5
    LOAD_SCENE_VIDEO = 6
    LOAD_SCENE_LABELS = 7
    LOAD_SCENE_PERSONS = 8


class Database(ABC):
    """Abstract class for databases."""

    @abstractmethod
    def close(self) -> None:
        """Close the database."""

    @abstractmethod
    def create_labels(self, names: list[str]) -> list[Label]:
        """Method to add multiple labels to the database."""

    @abstractmethod
    def get_labels(
        self,
        *,
        specification: LabelSpecification | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Label]:
        """Method to retrieve (a subset of) the labels in the database."""

    @abstractmethod
    def rename_label(
        self,
        label_name: str,
        new_name: str,
        *,
        select_callback: SelectCallbackLabel | None = None,
    ) -> Label:
        """Rename a label."""

    @abstractmethod
    def delete_labels(
        self,
        *,
        specification: LabelSpecification | None = None,
        select_callback: SelectCallbackLabel | None = None,
    ) -> int:
        """Delete labels matching a specification.

        Returns:
            The number of labels deleted.
        """

    @abstractmethod
    def create_persons(
        self, names: list[str], *, birthdate: date | None = None
    ) -> list[Person]:
        """Method to add multiple persons to the database."""

    @abstractmethod
    def get_persons(
        self,
        *,
        specification: PersonSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Person]:
        """Method to retrieve (a subset of) the persons in the database."""

    @abstractmethod
    def rename_person(
        self,
        person_name: str,
        new_name: str,
        *,
        select_callback: SelectCallbackPerson | None = None,
    ) -> Person:
        """Rename a person."""

    @abstractmethod
    def set_birthdate_for_persons(
        self,
        new_birthdate: date | None = None,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Set the birthdate for persons."""

    @abstractmethod
    def delete_persons(
        self,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> int:
        """Delete persons matching a specification.

        Returns:
            The number of persons deleted.
        """

    @abstractmethod
    def add_label_to_persons(
        self,
        label: str,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Method to add a label to a persons."""

    @abstractmethod
    def remove_label_from_persons(
        self,
        label: str,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Method to remove a label from persons."""

    @abstractmethod
    def create_images_from_objects(
        self, images: Sequence[Image]
    ) -> list[Image]:
        """Create multiple images from mulitple image objects."""

    @abstractmethod
    def create_videos_from_objects(
        self, videos: Sequence[Video]
    ) -> list[Video]:
        """Create multiple videos from mulitple image objects."""

    @abstractmethod
    def delete_scenes(
        self,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> int:
        """Delete scenes matching a specification."""

    @abstractmethod
    def create_scenes_from_objects(
        self, scenes: Sequence[Scene]
    ) -> list[Scene]:
        """Create multiple scenes from mulitple scene objects."""

    @abstractmethod
    def create_scenes(
        self,
        video_id: int,
        titles: Sequence[str],
        starttime: float | None = None,
        endtime: float | None = None,
    ) -> list[Scene]:
        """Create multiple scenes from multiple titles."""

    @abstractmethod
    def get_images(
        self,
        *,
        specification: ImageSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Image]:
        """Method to retrieve (a subset of) the images in the database."""

    @abstractmethod
    def get_videos(
        self,
        *,
        specification: VideoSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Video]:
        """Method to retrieve (a subset of) the videos in the database."""

    @abstractmethod
    def get_scenes(
        self,
        *,
        specification: SceneSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Scene]:
        """Method to retrieve (a subset of) the scenes in the database."""

    @abstractmethod
    def set_image_status(
        self,
        status: ResourceStatus,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to set the status of specific images."""

    @abstractmethod
    def set_scene_status(
        self,
        status: ResourceStatus,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to set the status of specific scenes."""

    @abstractmethod
    def set_scene_title(
        self,
        title: str | None,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to set the title of specific scenes."""

    @abstractmethod
    def set_video_status(
        self,
        status: ResourceStatus,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to set the status of specific videos."""

    @abstractmethod
    def add_label_to_images(
        self,
        label: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to add a label to a images."""

    @abstractmethod
    def add_person_to_images(
        self,
        person: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to add a person to a images."""

    @abstractmethod
    def remove_label_from_images(
        self,
        label: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to remove a label from images."""

    @abstractmethod
    def remove_person_from_images(
        self,
        person: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to remove a person from images."""

    @abstractmethod
    def set_favorite_for_images(
        self,
        favorite: bool,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Set the favorite flag for specific images."""

    @abstractmethod
    def set_favorite_for_videos(
        self,
        favorite: bool,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Set the favorite flag for specific videos."""

    @abstractmethod
    def set_favorite_for_scenes(
        self,
        favorite: bool,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Set the favorite flag for specific scenes."""

    @abstractmethod
    def set_timestamp_for_scenes(
        self,
        starttime: float | None | UnsetType = UNSET,
        endtime: float | None | UnsetType = UNSET,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Set the timestamp for scenes."""

    @abstractmethod
    def rename_image(
        self,
        image_title: str,
        new_title: str,
        *,
        select_callback: SelectCallbackImage | None = None,
    ) -> Image:
        """Rename a image."""

    @abstractmethod
    def rename_video(
        self,
        video_title: str,
        new_title: str,
        *,
        select_callback: SelectCallbackVideo | None = None,
    ) -> Video:
        """Rename a video."""

    @abstractmethod
    def add_label_to_scenes(
        self,
        label: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to add a label to a scenes."""

    @abstractmethod
    def add_person_to_scenes(
        self,
        person: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to add a person to a scene."""

    @abstractmethod
    def remove_label_from_scenes(
        self,
        label: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to remove a label from scenes."""

    @abstractmethod
    def remove_person_from_scenes(
        self,
        person: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to remove a person from scenes."""

    @abstractmethod
    def add_label_to_videos(
        self,
        label: str,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to add a label to videos."""

    @abstractmethod
    def remove_label_from_videos(
        self,
        label: str,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to remove a label from videos."""

    @abstractmethod
    def transform_images(
        self,
        transform_fn: Callable[[Image], None],
        *,
        specification: ImageSpecification | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Transform one or more images."""

    @abstractmethod
    def transform_videos(
        self,
        transform_fn: Callable[[Video], None],
        *,
        specification: VideoSpecification | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Transform one or more videos."""
