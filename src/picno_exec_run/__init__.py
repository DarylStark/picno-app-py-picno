"""Package for a Run Command List executor for Picno."""

from pathlib import Path

from rich.console import Console

from picno.executor import Executor

from .executor_run_command_list import Run


def create_executor(
    base_path: Path,
    options: dict[str, str] | None = None,
    console: Console | None = None,
) -> Executor:
    """Create the executor."""
    return Run(base_path=base_path, options=options, console=console)
