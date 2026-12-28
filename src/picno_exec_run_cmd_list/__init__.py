"""Package for a Run Command List executor for Picno."""

from pathlib import Path

from picno.executor import Executor

from .executor_run_command_list import RunCommandList


def create_executor(
    base_path: Path, options: dict[str, str] | None = None
) -> Executor:
    """Create the executor."""
    return RunCommandList(base_path=base_path, options=options)
