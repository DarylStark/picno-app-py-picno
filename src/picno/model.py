"""The database model."""

from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel, ConfigDict, computed_field, model_validator
from sqlalchemy import UniqueConstraint, case, func, literal, select
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import Field, Relationship, SQLModel, col


class ResourceStatus(Enum):
    """Enum for the status of a resource."""

    NEW = 'new'
    ARCHIVED = 'archived'
    DOUBLE = 'double'


class TableResource(SQLModel):
    """Base class for resources that get a SQL table."""

    id: int | None = Field(default=None, primary_key=True, unique=True)


class MediaResource(BaseModel):
    """Base class for media items."""

    status: ResourceStatus = ResourceStatus.NEW
    favorite: bool = False


class LabelLinkTable(SQLModel):
    """Base class for tables that link to labels."""

    label_id: int | None = Field(
        default=None,
        foreign_key='label.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class PersonLinkTable(SQLModel):
    """Base class for tables that link to persons."""

    person_id: int | None = Field(
        default=None,
        foreign_key='person.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class PersonLabelLink(LabelLinkTable, SQLModel, table=True):
    """Link model for Persons and Labels."""

    __tablename__ = 'person_label_link'

    person_id: int | None = Field(
        default=None,
        foreign_key='person.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class ImageLabelLink(LabelLinkTable, SQLModel, table=True):
    """Link model for Images and Labels."""

    __tablename__ = 'image_label_link'

    image_id: int | None = Field(
        default=None,
        foreign_key='image.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class ImagePersonLink(PersonLinkTable, SQLModel, table=True):
    """Link model for Images and Persons."""

    __tablename__ = 'image_person_link'

    image_id: int | None = Field(
        default=None,
        foreign_key='image.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class VideoLabelLink(LabelLinkTable, SQLModel, table=True):
    """Link model for Videos and Labels."""

    __tablename__ = 'video_label_link'

    video_id: int | None = Field(
        default=None,
        foreign_key='video.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class SceneLabelLink(LabelLinkTable, SQLModel, table=True):
    """Link model for Scenes and Labels."""

    __tablename__ = 'scene_label_link'

    scene_id: int | None = Field(
        default=None,
        foreign_key='scene.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class ScenePersonLink(PersonLinkTable, SQLModel, table=True):
    """Link model for Scenes and Persons."""

    __tablename__ = 'scene_person_link'

    scene_id: int | None = Field(
        default=None,
        foreign_key='scene.id',
        primary_key=True,
        ondelete='CASCADE',
    )


class Label(TableResource, table=True):
    """Model for a label.

    A label can contain a group and a name. This should be seperated with a
    colon. If there is no colon, only a name is given.
    """

    name: str = Field(unique=True)

    people: list[Person] = Relationship(
        back_populates='labels',
        link_model=PersonLabelLink,
    )

    images: list[Image] = Relationship(
        back_populates='labels',
        link_model=ImageLabelLink,
    )

    scenes: list[Scene] = Relationship(
        back_populates='labels',
        link_model=SceneLabelLink,
    )

    videos: list[Video] = Relationship(
        back_populates='labels',
        link_model=VideoLabelLink,
    )

    @computed_field
    @property
    def group(self) -> str | None:
        """Returns the groupname, if set."""
        if ':' in self.name:
            return self.name.split(':')[0]
        return None

    @computed_field
    @property
    def label_name(self) -> str | None:
        """Returns the name of the label.

        If a group is set, it returns the name of the label without the
        groupname. Otherwise, it returns the complete name.
        """
        if ':' in self.name:
            return ':'.join(self.name.split(':')[1:])
        return None


class Person(TableResource, table=True):
    """Model for persons."""

    name: str = Field(unique=True)
    birthdate: date | None = Field(default=None)

    labels: list[Label] = Relationship(
        back_populates='people',
        link_model=PersonLabelLink,
    )

    images: list[Image] = Relationship(
        back_populates='persons',
        link_model=ImagePersonLink,
    )

    scenes: list[Scene] = Relationship(
        back_populates='persons',
        link_model=ScenePersonLink,
    )


class Scene(MediaResource, TableResource, table=True):
    """Model for a scene in a video."""

    model_config = cast(Any, ConfigDict(ignored_types=(hybrid_property,)))

    __table_args__ = (UniqueConstraint('video_id', 'title'),)

    video_id: int | None = Field(
        default=None,
        foreign_key='video.id',
        ondelete='CASCADE',
        nullable=False,
    )
    title: str | None = None
    start: float | None = None
    end: float | None = None

    video: Video = Relationship(back_populates='scenes')

    labels: list[Label] = Relationship(
        back_populates='scenes',
        link_model=SceneLabelLink,
    )

    persons: list[Person] = Relationship(
        back_populates='scenes',
        link_model=ScenePersonLink,
    )

    @hybrid_property
    def effective_title(self) -> str:
        """Get the effective title for the scene."""
        if self.title:
            return f'{self.video.title} - {self.title}'
        return self.video.title or '<no title>'

    @hybrid_property
    def video_title(self) -> str:
        """Get the video title for the scene."""
        return self.video.title or '<no title>'

    @hybrid_property
    def physical_path(self) -> str:
        """Get the physical path for the video of the scene."""
        return self.video.physical_path

    @effective_title.inplace.expression
    @classmethod
    def _effective_title_expression(cls) -> ColumnElement[str]:
        scene_title = col(cls.title)
        video_title = (
            select(col(Video.title))
            .where(col(Video.id) == col(cls.video_id))
            .scalar_subquery()
        )
        return case(
            (
                scene_title.is_not(None) & (scene_title != ''),
                func.coalesce(video_title, literal('None'))
                + literal(' - ')
                + scene_title,
            ),
            else_=func.coalesce(
                func.nullif(video_title, ''),
                literal('<no title>'),
            ),
        )

    @video_title.inplace.expression
    @classmethod
    def _video_title_expression(cls) -> ColumnElement[str]:
        video_title = (
            select(col(Video.title))
            .where(col(Video.id) == col(cls.video_id))
            .scalar_subquery()
        )
        return func.coalesce(
            func.nullif(video_title, ''),
            literal('<no title>'),
        )

    @physical_path.inplace.expression
    @classmethod
    def _physical_path_expression(cls) -> ColumnElement[str]:
        return (
            select(col(Video.physical_path))
            .where(col(Video.id) == col(cls.video_id))
            .scalar_subquery()
        )


class FileResource(SQLModel):
    """Base class for resources for files.

    Contains all the fields and methods for file-based resources. These types of
    resources can have a title, but if that isn't filled in, the filename will
    be used as title.
    """

    physical_path: str
    title: str | None = Field(default=None, unique=True)
    file_size: int | None = None
    modified_datetime: datetime | None = None
    sha256: str | None = None
    first_index: datetime | None = None

    @model_validator(mode='after')
    def set_title_from_path(self) -> FileResource:
        """Automatically fill the title."""
        if not self.title:
            self.title = Path(self.physical_path).name
        return self

    @property
    def physical_file(self) -> Path:
        """Get the `Path` object for the file."""
        return Path(self.physical_path)

    @physical_file.setter
    def physical_file(self, value: Path) -> None:
        """Setter for the phycal file."""
        self.physical_path = str(value)


class Dimensions(SQLModel):
    """Model for dimensions.

    Can be used for images and videofiles to specify how big the frames for the
    video are or how big the image is.
    """

    width: int = 0
    height: int = 0

    @computed_field
    @property
    def aspect_ratio(self) -> float:
        """Returns the aspect ration for the dimensions."""
        return self.width / self.height

    @computed_field
    @property
    def megapixels(self) -> float:
        """Returns the amount of megapixels for the dimensions."""
        return (self.width * self.height) / 1_000_000


class BaseMetaData(BaseModel):
    """Base models for exif data.

    Contains generic field that are used for video and images.
    """

    date: datetime | None = None
    camera_make: str | None = None
    camera_model: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    altitude: float | None = None


class ImageExifData(BaseMetaData):
    """Base model for Exif Data for images."""

    lens_model: str | None = None
    focal_length: float | None = None
    f_number: float | None = None
    exposure_time: float | None = None
    iso: int | None = None
    orientation: int | None = 1


class Image(
    ImageExifData,
    Dimensions,
    FileResource,
    MediaResource,
    TableResource,
    table=True,
):
    """Model for a image file."""

    color_space: str | None = None
    has_alpha: bool = False

    labels: list[Label] = Relationship(
        back_populates='images',
        link_model=ImageLabelLink,
    )

    persons: list[Person] = Relationship(
        back_populates='images',
        link_model=ImagePersonLink,
    )


class VideoQuality(Enum):
    """Enum for the possible qualities for videos."""

    LOW = 'low'
    AVERAGE = 'average'
    HIGH = 'high'
    VERY_HIGH = 'very_high'


class Video(
    BaseMetaData,
    Dimensions,
    FileResource,
    MediaResource,
    TableResource,
    table=True,
):
    """Model for a video file."""

    duration: float | None = None
    bitrate_in_bps: int | None = None
    format_name: str | None = None
    format_long_name: str | None = None

    video_streams: int = 0
    audio_streams: int = 0
    data_streams: int = 0
    other_streams: int = 0

    primary_video_fps: float | None = None
    primary_video_codec: str | None = None
    primary_video_codec_long: str | None = None

    primary_audio_channels: int | None = None
    primary_audio_codec: str | None = None
    primary_audio_codec_long: str | None = None

    scenes: list[Scene] = Relationship(
        back_populates='video',
        cascade_delete=True,
    )

    labels: list[Label] = Relationship(
        back_populates='videos',
        link_model=VideoLabelLink,
    )

    @computed_field
    @property
    def pixel_density(self) -> float | None:
        """Calculate the "pixel density" for the video.

        Values:
        -      < 0.05 = low quality
        - 0.05 - 0.10 = acceptable / average quality
        - 0.10 - 0.20 = high quality
        -      > 0.20 = very high quality
        """
        if (
            not self.bitrate_in_bps
            or not self.primary_video_fps
            or not self.width
            or not self.height
        ):
            return None
        return self.bitrate_in_bps / (
            self.width * self.height * self.primary_video_fps
        )

    @computed_field
    @property
    def quality(self) -> VideoQuality | None:
        """Returns the video quality based on pixel density."""
        pdd = self.pixel_density
        if pdd is None:
            return None
        if pdd < 0.05:
            return VideoQuality.LOW
        elif pdd < 0.10:
            return VideoQuality.AVERAGE
        elif pdd < 0.20:
            return VideoQuality.HIGH
        return VideoQuality.VERY_HIGH
