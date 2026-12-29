"""Module with a Runner for Executors."""

from collections.abc import Callable, Sequence
from importlib.metadata import entry_points
from pathlib import Path

from picno.model import Image, TableResource

from .executor import Executor
from .project import Project

ExecutorFactory = Callable[[Path, dict[str, str] | None], Executor]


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
        self, name: str, options: dict[str, str] | None = None
    ) -> Executor:
        """Configure a executor or give a error when it's not found."""
        executor_factory = self._find_executor_factory(name)
        if not executor_factory:
            # TODO: Custom exception
            raise TypeError(f'Executor "{name}" not found')
        return executor_factory(self._structure.data_folder, options)

    def run_executor(
        self,
        name: str,
        resources: Sequence[TableResource],
        *,
        options: dict[str, str] | None = None,
    ) -> None:
        """Run a executor for the given items."""
        executor = self._get_executor(name, options)
        executor.start()

        for resource in resources:
            if isinstance(resource, Image):
                executor.process_image(resource)

        executor.done()
