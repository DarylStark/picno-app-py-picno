"""Module with a Runner for Executors."""

from collections.abc import Callable, Sequence
from importlib.metadata import entry_points
from pathlib import Path

from rich.console import Console

from picno.model import Image, Scene, TableResource, Video

from .exceptions import ExecutorNotFoundError, ExecutorProfileNotFoundError
from .executor import Executor
from .project import Project

ExecutorFactory = Callable[
    [Path, dict[str, str] | None, Console | None], Executor
]


class ExecutorRunner:
    """Runner for executors."""

    def __init__(self, structure: Project) -> None:
        """Set the options."""
        self._structure = structure

    def _find_executor_factory(self, name: str) -> ExecutorFactory | None:
        """Find the executor for the given string."""
        registered_execs = entry_points(group='picno.executors')
        for executor_obj in registered_execs:
            if executor_obj.name == name:
                factory = executor_obj.load()
                if callable(factory):
                    return factory

        return None

    def _get_executor(
        self,
        name: str,
        options: dict[str, str] | None = None,
        console: Console | None = None,
    ) -> Executor:
        """Configure a executor or give a error when it's not found."""
        executor_factory = self._find_executor_factory(name)
        if not executor_factory:
            raise ExecutorNotFoundError(f'Executor "{name}" is not registered.')
        return executor_factory(self._structure.data_folder, options, console)

    def get_options_for_executor(
        self,
        name: str,
        *,
        profile: str | None = None,
        options: dict[str, str] | None = None,
    ) -> dict[str, str]:
        """Get the options for a runner.

        This combines the given options with the default options or the options
        for the profile.
        """
        if profile:
            executor_name = name
            name = f'{executor_name}:{profile}'
            if name not in self._structure.executors:
                raise ExecutorProfileNotFoundError(
                    f'Profile "{profile}" is not configured for executor '
                    f'"{executor_name}".'
                )

        default_options = self._structure.executors.get(name, {})
        merged_options = {**default_options, **(options or {})}
        return merged_options

    def run_executor(
        self,
        name: str,
        resources: Sequence[TableResource],
        *,
        profile: str | None = None,
        options: dict[str, str] | None = None,
        console: Console | None = None,
    ) -> None:
        """Run a executor for the given items."""
        merged_options = self.get_options_for_executor(
            name, options=options, profile=profile
        )

        executor = self._get_executor(name, merged_options, console=console)
        executor.start()

        for resource in resources:
            if isinstance(resource, Image):
                executor.process_image(resource)
            if isinstance(resource, Video):
                executor.process_video(resource)
            if isinstance(resource, Scene):
                executor.process_scene(resource)

        executor.done()
