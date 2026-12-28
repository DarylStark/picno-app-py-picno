"""Module with the project manager."""

import hashlib
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from enum import Enum
from fractions import Fraction
from importlib.metadata import entry_points
from pathlib import Path

from PIL import ExifTags
from PIL import Image as PilImage
from PIL.TiffImagePlugin import IFDRational

from picno.executor import Executor
from picno.specs_videos import (
    NameIsVideoSpec,
    PathNameIsVideoSpec,
    Sha256IsVideoSpec,
)

from .database import Database
from .database_sql import DatabaseSql
from .exceptions import (
    FileNotInDataDirectoryError,
    ImageFileNotFoundError,
    NotAvailableForManagedError,
    VideoFileNotFoundError,
)
from .model import Image, ResourceStatus, Video
from .project import Project, ProjectType
from .specs_images import (
    NameIsImageSpec,
    PathNameIsImageSpec,
    Sha256IsImageSpec,
)

ProgressCallbackStartScanning = Callable[[], None]
ProgressCallbackDoneScanning = Callable[[list[tuple[Path, 'MediaType']]], None]
ProgressCallbackProcessingImage = Callable[[int, int], None]
ProgressCallbackSyncAddingStarting = Callable[[list[Image | Video]], None]
ProgressCallbackSyncAddingDone = Callable[[list[Image | Video]], None]


class MediaType(Enum):
    """The type of media that is found."""

    IMAGE = 'image'
    VIDEO = 'video'


def _to_float(value: Fraction | tuple | IFDRational | None) -> float | None:
    if value is None:
        return None
    if isinstance(value, Fraction):
        return float(value)
    if isinstance(value, tuple) and len(value) == 2:
        num, den = value
        if den:
            return num / den
        return None
    if isinstance(value, IFDRational):
        return float(value)
    return None


def _dms_to_decimal(
    dms: tuple[IFDRational, IFDRational, IFDRational] | None, ref: str | None
) -> float | None:
    if not dms or ref is None:
        return None

    degrees = _to_float(dms[0])
    minutes = _to_float(dms[1])
    seconds = _to_float(dms[2])
    if degrees is None or minutes is None or seconds is None:
        return None

    decimal = degrees + minutes / 60.0 + seconds / 3600.0
    if ref in ('S', 'W'):
        decimal = -decimal
    return decimal


def _parse_exif_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.strptime(value, '%Y:%m:%d %H:%M:%S')
        return dt.replace(tzinfo=UTC)
    except ValueError:
        return None


class ProjectManager:
    """Project class represents a project."""

    def __init__(self, structure: Project) -> None:
        """Set the project."""
        self._structure = structure
        self._database: Database = DatabaseSql(self._structure.database_str)
        self._structure.set_sync_ignore_list_to_path()

    @property
    def database(self) -> Database:
        """Property to retrieve the database object."""
        return self._database

    def get_video_object_from_file(self, file: Path) -> Video:
        """Create a video object from a file."""
        if not file.is_file():
            raise VideoFileNotFoundError(
                f'Video "{file.resolve()}" is not found'
            )

        video_obj = Video(physical_path=str(file), title=file.stem)

        # Get file details
        filestat = file.stat()
        video_obj.file_size = filestat.st_size
        video_obj.modified_datetime = datetime.fromtimestamp(
            filestat.st_mtime, tz=UTC
        )
        video_obj.first_index = datetime.now(tz=UTC)

        sha256 = hashlib.sha256()
        with file.open('rb') as in_file:
            for chunk in iter(lambda: in_file.read(1024 * 1024), b''):
                sha256.update(chunk)
        sha256_hex = sha256.hexdigest()
        video_obj.sha256 = sha256_hex

        return video_obj

    def get_image_object_from_file(self, file: Path) -> Image:
        """Create a image object from a file."""
        if not file.is_file():
            raise ImageFileNotFoundError(
                f'Image "{file.resolve()}" is not found'
            )

        image_obj = Image(physical_path=str(file), title=file.stem)

        # Get file details
        filestat = file.stat()
        image_obj.file_size = filestat.st_size
        image_obj.modified_datetime = datetime.fromtimestamp(
            filestat.st_mtime, tz=UTC
        )
        image_obj.first_index = datetime.now(tz=UTC)

        sha256 = hashlib.sha256()
        with file.open('rb') as in_file:
            for chunk in iter(lambda: in_file.read(1024 * 1024), b''):
                sha256.update(chunk)
        sha256_hex = sha256.hexdigest()
        image_obj.sha256 = sha256_hex

        with PilImage.open(file) as img:
            image_obj.width, image_obj.height = img.size
            exif = img.getexif()
            extended = exif.get_ifd(ExifTags.Base.ExifOffset)

            # Basic tags
            image_obj.date = _parse_exif_datetime(
                exif.get(306) or exif.get(36867)
            )
            image_obj.camera_make = exif.get(271)
            image_obj.camera_model = exif.get(272)
            image_obj.lens_model = exif.get(42036)
            image_obj.orientation = exif.get(274)

            # Numeric tags
            image_obj.focal_length = _to_float(extended.get(37386))
            image_obj.f_number = _to_float(extended.get(33437))
            image_obj.exposure_time = _to_float(extended.get(33434))
            iso_val = extended.get(34855)
            image_obj.iso = int(iso_val) if iso_val is not None else None

            # Location
            gps = exif.get_ifd(34853) if exif else {}
            lat = gps.get(2)
            lat_ref = gps.get(1)
            lon = gps.get(4)
            lon_ref = gps.get(3)
            alt = gps.get(6)
            image_obj.latitude = _dms_to_decimal(lat, lat_ref)
            image_obj.longitude = _dms_to_decimal(lon, lon_ref)
            image_obj.altitude = _to_float(alt)

        return image_obj

    def scan_directory(
        self,
        directory: Path,
        *,
        callback_scanning_starting: ProgressCallbackStartScanning | None = None,
        callback_scanning_done: ProgressCallbackDoneScanning | None = None,
    ) -> list[tuple[Path, MediaType]]:
        """Scan the data directory for the project.

        Returns a list of images and videos in the directory.
        """
        if callback_scanning_starting:
            callback_scanning_starting()

        extensions: dict[str, MediaType] = {
            '.jpg': MediaType.IMAGE,
            '.jpeg': MediaType.IMAGE,
            '.png': MediaType.IMAGE,
            '.webp': MediaType.IMAGE,
            '.asf': MediaType.VIDEO,
            '.avi': MediaType.VIDEO,
            '.divx': MediaType.VIDEO,
            '.flv': MediaType.VIDEO,
            '.m4v': MediaType.VIDEO,
            '.mkv': MediaType.VIDEO,
            '.mov': MediaType.VIDEO,
            '.mp4': MediaType.VIDEO,
            '.mpeg': MediaType.VIDEO,
            '.mpg': MediaType.VIDEO,
            '.webm': MediaType.VIDEO,
            '.wmv': MediaType.VIDEO,
        }

        found_files: list[tuple[Path, MediaType]] = []
        for file_path in directory.rglob('*'):
            extension = file_path.suffix.lower()
            if (
                file_path.is_file()
                and extension in extensions
                and not any(
                    file_path.is_relative_to(ignore_path)
                    for ignore_path in self._structure.sync_ignore
                )
            ):
                found_files.append((file_path, extensions[extension]))

        if callback_scanning_done:
            callback_scanning_done(found_files)

        found_files.sort(key=lambda f: str(f[0].resolve()))

        return found_files

    def _get_relative_path(self, file_path: Path) -> Path:
        """Retrieve the relative path for a file."""
        data_folder = self._structure.data_folder
        try:
            return file_path.relative_to(data_folder)
        except ValueError as exc:
            raise FileNotInDataDirectoryError(
                f'File "{file_path}" is not in directory {data_folder}'
            ) from exc

    def _is_new_image(self, image_path: Path) -> bool:
        """Check if a image is new."""
        return (
            len(
                self._database.get_images(
                    specification=PathNameIsImageSpec(
                        str(self._get_relative_path(image_path)), False
                    )
                )
            )
            == 0
        )

    def _is_new_video(self, image_path: Path) -> bool:
        """Check if a video is new."""
        return (
            len(
                self._database.get_videos(
                    specification=PathNameIsVideoSpec(
                        str(self._get_relative_path(image_path)), False
                    )
                )
            )
            == 0
        )

    def _is_existing_image_title(self, image: Image) -> bool:
        """Check if a image title is already in the database."""
        if image.title is None:
            return False
        return (
            len(
                self.database.get_images(
                    specification=NameIsImageSpec(name=image.title)
                )
            )
            > 0
        )

    def _is_existing_video_title(self, video: Video) -> bool:
        """Check if a video title is already in the database."""
        if video.title is None:
            return False
        return (
            len(
                self.database.get_videos(
                    specification=NameIsVideoSpec(name=video.title)
                )
            )
            > 0
        )

    def _is_double_image_checksum(self, image: Image) -> bool:
        """Check if a checksum is already in the database."""
        # TODO: Make a generic method for this so we can use one function for
        #       both images and videos.
        if image.sha256 is None:
            return False
        return (
            len(
                self.database.get_images(
                    specification=Sha256IsImageSpec(sha256=image.sha256)
                )
            )
            > 0
        )

    def _is_double_video_checksum(self, video: Video) -> bool:
        """Check if a checksum is already in the database."""
        # TODO: Make a generic method for this so we can use one function for
        #       both images and videos.
        if video.sha256 is None:
            return False
        return (
            len(
                self.database.get_videos(
                    specification=Sha256IsVideoSpec(sha256=video.sha256)
                )
            )
            > 0
        )

    def _get_new_files_in_data_directory(
        self,
        *,
        callback_scanning_starting: ProgressCallbackStartScanning | None = None,
        callback_scanning_done: ProgressCallbackDoneScanning | None = None,
        callback_processing_image: ProgressCallbackProcessingImage
        | None = None,
    ) -> list[Image | Video]:
        """Sync the media directory.

        Returns a list of new media items.
        """
        new_data: list[Image | Video] = []
        all_media = self.scan_directory(
            self._structure.data_folder,
            callback_scanning_done=callback_scanning_done,
            callback_scanning_starting=callback_scanning_starting,
        )

        if callback_processing_image:
            callback_processing_image(len(all_media), 0)
        added_image_titles: list[str] = []
        added_video_titles: list[str] = []
        added_image_sha256: list[str] = []
        added_video_sha256: list[str] = []
        for idx, media in enumerate(all_media):
            media_path = media[0]
            media_type = media[1]

            if media_type == MediaType.IMAGE and self._is_new_image(media_path):
                image_obj = self.get_image_object_from_file(media_path)
                image_obj.physical_file = self._get_relative_path(media_path)

                if (
                    self._is_existing_image_title(image_obj)
                    or image_obj.title in added_image_titles
                ):
                    name_extension = (
                        f' - {datetime.now().strftime("%Y%m%d_%H%M%S")}-{idx}'
                    )
                    image_obj.title = f'{media_path.stem}{name_extension}'

                if (
                    self._is_double_image_checksum(image_obj)
                    or image_obj.sha256 in added_image_sha256
                ):
                    image_obj.status = ResourceStatus.DOUBLE

                added_image_titles.append(image_obj.title or '')
                added_image_sha256.append(image_obj.sha256 or '')
                new_data.append(image_obj)

            if media_type == MediaType.VIDEO and self._is_new_video(media_path):
                video_obj = self.get_video_object_from_file(media_path)
                video_obj.physical_file = self._get_relative_path(media_path)

                if (
                    self._is_existing_video_title(video_obj)
                    or video_obj.title in added_video_titles
                ):
                    name_extension = (
                        f' - {datetime.now().strftime("%Y%m%d_%H%M%S")}-{idx}'
                    )
                    video_obj.title = f'{media_path.stem}{name_extension}'

                if (
                    self._is_double_video_checksum(video_obj)
                    or video_obj.sha256 in added_video_sha256
                ):
                    video_obj.status = ResourceStatus.DOUBLE

                added_video_titles.append(video_obj.title or '')
                added_video_sha256.append(video_obj.sha256 or '')
                new_data.append(video_obj)

            if callback_processing_image:
                callback_processing_image(len(all_media), idx + 1)
        return new_data

    def sync_data_directory(
        self,
        callback_scanning_starting: ProgressCallbackStartScanning | None = None,
        callback_scanning_done: ProgressCallbackDoneScanning | None = None,
        callback_processing_image: ProgressCallbackProcessingImage
        | None = None,
        callback_sync_adding_starting: ProgressCallbackSyncAddingStarting
        | None = None,
        callback_sync_adding_done: ProgressCallbackSyncAddingDone | None = None,
    ) -> None:
        """Sync the media directory.

        Returns a list of new media items.
        """
        if self._structure.project_type != ProjectType.UNMANAGED:
            raise NotAvailableForManagedError(
                'Sync is only possible for unmanaged projects'
            )

        files = self._get_new_files_in_data_directory(
            callback_scanning_done=callback_scanning_done,
            callback_scanning_starting=callback_scanning_starting,
            callback_processing_image=callback_processing_image,
        )

        if callback_sync_adding_starting:
            callback_sync_adding_starting(files)

        image_objects = self._database.create_images_from_objects(
            [image for image in files if isinstance(image, Image)]
        )

        video_objects = self._database.create_videos_from_objects(
            [video for video in files if isinstance(video, Video)]
        )

        objects: list[Image | Video] = image_objects + video_objects

        if callback_sync_adding_done:
            callback_sync_adding_done(objects)

    def _find_executor(
        self, executor: str
    ) -> Callable[[Path, dict[str, str] | None], Executor] | None:
        """Find the executor for the given string."""
        registered_execs = entry_points(group='picno.executors')
        for executor_obj in registered_execs:
            if executor_obj.name == executor:
                factory = executor_obj.load()
                if callable(factory):
                    return factory

        return None

    def exec_for_images(
        self,
        executor: str,
        images: Sequence[Image],
        *,
        options: dict[str, str] | None = None,
    ) -> None:
        """Run a executor for images."""
        executor_ep = self._find_executor(executor=executor)
        if executor_ep:
            executor_obj = executor_ep(self._structure.data_folder, options)
            executor_obj.start()
            for image in images:
                executor_obj.process_image(image)
            executor_obj.done()

        pass
