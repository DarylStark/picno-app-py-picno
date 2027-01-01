"""Module with the ExecutorRunCommandList."""

import subprocess
from pathlib import Path
from typing import override

from rich.console import Console

from picno.executor import Executor
from picno.model import FileResource, Image, Scene, Video


class Run(Executor):
    """Executor to run a command with the media list."""

    def __init__(
        self,
        base_path: Path,
        options: dict[str, str] | None = None,
        console: Console | None = None,
    ) -> None:
        """Set the options."""
        super().__init__(base_path=base_path, options=options, console=console)
        self._files: list[Path] = []

    @override
    def options_are_valid(self) -> bool:
        """Check if the options are valid."""
        return 'command' in self._options

    @override
    def start(self) -> None:
        """Start method doesn't do anything."""

    def _show_command(self, cmd_args: list[str]) -> None:
        """Display the command that is going to be ran."""
        show = self._options.get('show', 'false')
        if show.lower() in ('false', 'no'):
            return

        if self._console:
            self._console.print('\n  [yellow]Starting command:[/yellow]\n')
            self._console.print(f'  [b]{cmd_args[0]}[/b]')
            for arg in cmd_args[1:]:
                if ' ' in arg:
                    self._console.print(f'   [i]"{arg}"[/i]')
                else:
                    self._console.print(f'   [i]{arg}[/i]')
            self._console.print()

    def _run_in_foreground(self, cmd_args: list[str]) -> None:
        """Run the process in the foreground."""
        self._show_command(cmd_args)
        subprocess.run(cmd_args, check=True)

    def _run_in_background(self, cmd_args: list[str]) -> None:
        """Run the process in the foreground."""
        show_output = self._options.get('show_output', 'false')
        self._show_command(cmd_args)
        if show_output.lower() in ('false', 'no'):
            subprocess.Popen(
                cmd_args,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            subprocess.Popen(cmd_args)

    @override
    def done(self) -> None:
        """Execute the command with the file list."""
        cmd: str = self._options['command']
        args: list[str] = [cmd]
        foreground = self._options.get('fg', 'False')

        if 'prearg' in self._options:
            args.append(self._options['prearg'])

        for file in self._files:
            args.append(f'{str(file.resolve())}')

        if 'postarg' in self._options:
            args.append(self._options['postarg'])

        if foreground.lower() not in ('false', 'no'):
            self._run_in_foreground(args)
        else:
            self._run_in_background(args)

    def _process_file_resource(self, resource: FileResource) -> None:
        path = self._base_path / resource.physical_file
        self._files.append(path.resolve())

    @override
    def process_image(self, image: Image) -> None:
        """Process a given image."""
        self._process_file_resource(image)

    @override
    def process_video(self, video: Video) -> None:
        """Process a given video."""
        self._process_file_resource(video)

    @override
    def process_scene(self, scene: Scene) -> None:
        """Process a given scene."""
        self._process_file_resource(scene.video)
