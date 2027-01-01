"""Module with the Executor base class."""

from abc import ABC, abstractmethod
from pathlib import Path

from rich.console import Console

from picno.exceptions import InvalidExecutorOptionsError
from picno.model import Image, Scene, Video


class Executor(ABC):
    """Base class for executors."""

    def __init__(
        self,
        base_path: Path,
        options: dict[str, str] | None = None,
        console: Console | None = None,
    ) -> None:
        """Initialize empty options."""
        self._base_path = base_path
        self._options: dict[str, str] = options or {}
        self._console = console
        if not self.options_are_valid():
            raise InvalidExecutorOptionsError('Invalid options for executor.')

    def options_are_valid(self) -> bool:
        """Method to validate options.

        This method does nothing by default. The implementing class can
        overwrite it if they want to validate the given options.
        """
        return True

    @abstractmethod
    def start(self) -> None:
        """Start method."""

    @abstractmethod
    def done(self) -> None:
        """Method run when done."""

    def process_image(self, image: Image) -> None:
        """Process a image."""
        return None

    def process_video(self, video: Video) -> None:
        """Process a image."""
        return None

    def process_scene(self, scene: Scene) -> None:
        """Process a scene."""
        return None
