"""Module with the project manager."""

import hashlib
import json
import subprocess
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from enum import Enum
from fractions import Fraction
from pathlib import Path

from PIL import ExifTags
from PIL import Image as PilImage
from PIL.TiffImagePlugin import IFDRational
from rich.console import Console
from sqlalchemy.engine import make_url

from picno.executor_runner import ExecutorRunner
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
from .model import FileResource, Image, ResourceStatus, TableResource, Video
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

    def __init__(
        self, structure: Project, project_directory: Path | None = None
    ) -> None:
        """Set the project."""
        self._structure = structure
        path_base = (project_directory or Path.cwd()).resolve()
        if not self._structure.data_folder.is_absolute():
            self._structure.data_folder = (
                path_base / self._structure.data_folder
            ).resolve()

        database_url = make_url(self._structure.database_str)
        if (
            database_url.drivername.startswith('sqlite')
            and database_url.database
            and database_url.database != ':memory:'
        ):
            database_path = Path(database_url.database)
            if not database_path.is_absolute():
                self._structure.database_str = str(
                    database_url.set(
                        database=str((path_base / database_path).resolve())
                    )
                )

        self._database: Database = DatabaseSql(self._structure.database_str)
        self._structure.set_sync_ignore_list_to_path()
        self._runner = ExecutorRunner(self._structure)
        self._ffprobe_installed: bool | None = None

    @property
    def database(self) -> Database:
        """Property to retrieve the database object."""
        return self._database

    def _resolve_project_file(self, file: Path) -> Path:
        """Resolve a file path relative to the project's data directory."""
        if file.is_absolute():
            return file
        return self._structure.data_folder / file

    def _set_file_metadata(self, resource: FileResource) -> None:
        """Set the metadata for files."""
        file = self._resolve_project_file(resource.physical_file)
        filestat = file.stat()
        resource.file_size = filestat.st_size
        resource.modified_datetime = datetime.fromtimestamp(
            filestat.st_mtime, tz=UTC
        )
        resource.first_index = datetime.now(tz=UTC)

        sha256 = hashlib.sha256()
        with file.open('rb') as in_file:
            for chunk in iter(lambda: in_file.read(1024 * 1024), b''):
                sha256.update(chunk)
        sha256_hex = sha256.hexdigest()
        resource.sha256 = sha256_hex

    def _check_if_ffprobe_is_installed(self) -> None:
        """Check if `ffprobe` is installed."""
        self._ffprobe_installed = True
        try:
            subprocess.run(
                ['ffprobe'],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except FileNotFoundError:
            self._ffprobe_installed = False

    def _set_video_format_and_stream_information(self, video: Video) -> None:  # noqa: PLR0912, PLR0915
        """Set the stream information for the video."""
        if self._ffprobe_installed is None:
            self._check_if_ffprobe_is_installed()

        if not self._ffprobe_installed:
            # FFProbe is not installed, we skip this check
            # TODO: Give a warning somehow
            return

        result = subprocess.run(
            [
                'ffprobe',
                '-v',
                'quiet',
                '-print_format',
                'json',
                '-show_format',
                '-show_streams',
                self._resolve_project_file(video.physical_file),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        data = json.loads(result.stdout)

        if 'format' in data:
            format: dict = data.get('format', {})
            bitrate = format.get('bit_rate')
            if bitrate:
                bitrate = int(bitrate)
            video.duration = format.get('duration')
            video.bitrate_in_bps = bitrate
            video.format_name = format.get('format_name')
            video.format_long_name = format.get('format_long_name')

            if 'tags' in data['format']:
                tags = data['format'].get('tags', {})
                creation_time = tags.get('creation_time')
                if creation_time:
                    video_date = datetime.fromisoformat(creation_time)
                    if video_date.tzinfo is None:
                        video_date = video_date.replace(tzinfo=UTC)
                    video.date = video_date
                video.camera_make = tags.get('com.android.model')
                location = tags.get('location')
                if location:
                    splitted = [
                        field.replace('/', '') for field in location.split('+')
                    ]
                    if len(splitted) == 3:
                        try:
                            video.latitude = float(splitted[1])
                            video.longitude = float(splitted[2])
                        except ValueError:
                            video.latitude = None
                            video.longitude = None

        if 'streams' in data:
            video_streams = data.get('streams', [])
            streams = {'video': [], 'audio': [], 'data': []}
            for stream_name in streams:
                streams[stream_name] = [
                    stream
                    for stream in video_streams
                    if stream.get('codec_type') == stream_name
                ]
            streams['other'] = streams[stream_name] = [
                stream
                for stream in video_streams
                if stream.get('codec_type') not in streams
            ]

            video.video_streams = len(streams['video'])
            video.audio_streams = len(streams['audio'])
            video.data_streams = len(streams['data'])
            video.other_streams = len(streams['other'])

            if len(streams['video']) > 0:
                primary_streams = [
                    stream
                    for stream in streams['video']
                    if 'disposition' in stream
                    and stream['disposition'].get('default') == 1
                ] or [streams['video'][0]]

                primary_stream = primary_streams[0]

                frame_rate = primary_stream.get('r_frame_rate')
                if frame_rate:
                    frame_rate = float(frame_rate.split('/')[0])

                video.primary_video_fps = frame_rate
                video.primary_video_codec = primary_stream.get('codec_name')
                video.primary_video_codec_long = primary_stream.get(
                    'codec_long_name'
                )

                video.width = primary_stream.get('width', 0)
                video.height = primary_stream.get('height', 0)

            if len(streams['audio']) > 0:
                primary_streams = [
                    stream
                    for stream in streams['audio']
                    if 'disposition' in stream
                    and stream['disposition'].get('default') == 1
                ] or [streams['audio'][0]]

                primary_stream = primary_streams[0]

                video.primary_audio_channels = primary_stream.get('channels')
                video.primary_audio_codec = primary_stream.get('codec_name')
                video.primary_audio_codec_long = primary_stream.get(
                    'codec_long_name'
                )

    def set_video_metadata(self, video: Video) -> None:
        """Set the metadata for a Video object."""
        self._set_file_metadata(video)
        self._set_video_format_and_stream_information(video)

    def create_video_object_from_file(self, file: Path) -> Video:
        """Create a video object from a file."""
        if not file.is_file():
            raise VideoFileNotFoundError(
                f'Video "{file.resolve()}" is not found'
            )

        video_obj = Video(physical_path=str(file.resolve()), title=file.stem)

        # Update metadata
        self.set_video_metadata(video=video_obj)
        video_obj.physical_file = file

        return video_obj

    def _set_image_exif_data(self, image: Image) -> None:
        """Set the Exif information for a Image object."""
        with PilImage.open(
            self._resolve_project_file(image.physical_file)
        ) as img:
            image.width, image.height = img.size
            exif = img.getexif()
            extended = exif.get_ifd(ExifTags.Base.ExifOffset)

            # Basic tags
            image.date = _parse_exif_datetime(exif.get(306) or exif.get(36867))
            image.camera_make = exif.get(271)
            image.camera_model = exif.get(272)
            image.lens_model = exif.get(42036)
            image.orientation = exif.get(274)

            # Numeric tags
            image.focal_length = _to_float(extended.get(37386))
            image.f_number = _to_float(extended.get(33437))
            image.exposure_time = _to_float(extended.get(33434))
            iso_val = extended.get(34855)
            image.iso = int(iso_val) if iso_val is not None else None

            # Location
            gps = exif.get_ifd(34853) if exif else {}
            lat = gps.get(2)
            lat_ref = gps.get(1)
            lon = gps.get(4)
            lon_ref = gps.get(3)
            alt = gps.get(6)
            image.latitude = _dms_to_decimal(lat, lat_ref)
            image.longitude = _dms_to_decimal(lon, lon_ref)
            image.altitude = _to_float(alt)

    def set_image_metadata(self, image: Image) -> None:
        """Set the metadata for a Image object."""
        self._set_file_metadata(image)
        self._set_image_exif_data(image)

    def create_image_object_from_file(self, file: Path) -> Image:
        """Create a image object from a file."""
        if not file.is_file():
            raise ImageFileNotFoundError(
                f'Image "{file.resolve()}" is not found'
            )

        image_obj = Image(physical_path=str(file.resolve()), title=file.stem)

        # Update metadata
        self.set_image_metadata(image=image_obj)
        image_obj.physical_file = file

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
                image_obj = self.create_image_object_from_file(media_path)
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
                video_obj = self.create_video_object_from_file(media_path)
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

    def run_executor(
        self,
        executor: str,
        resources: Sequence[TableResource],
        *,
        profile: str | None = None,
        options: dict[str, str] | None = None,
        run_callback: Callable[
            [Sequence[TableResource], str, dict[str, str] | None], bool
        ]
        | None = None,
        console: Console | None = None,
    ) -> None:
        """Run a executor for images."""
        run = True

        if run_callback:
            run = run_callback(
                resources,
                executor,
                self._runner.get_options_for_executor(
                    executor, options=options, profile=profile
                ),
            )

        if run:
            self._runner.run_executor(
                executor,
                resources=resources,
                options=options,
                profile=profile,
                console=console,
            )
