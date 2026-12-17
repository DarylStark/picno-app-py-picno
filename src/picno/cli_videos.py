"""Module with the `pico videos` options."""

from typer import Context, Option, Typer

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.cli_helpers import (
    OutputFormat,
    with_filters,
    with_sort_field,
)
from picno.cli_output import OutputFormatVideo
from picno.database import SortField
from picno.model import (
    Video,
)
from picno.resource_filter import (
    ResourceFilter,
    ResourceFilterBuilderVideo,
)

from .cli_context import get_initialized_project

videos = Typer(name='videos', help='Video management')
filter_gen = CliFilterArgGenerator(ResourceFilterBuilderVideo())


@videos.command(name='ls', help='List videos')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
def ls(
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Video],
    ctx: Context,
    output_format: OutputFormat = Option(
        default=OutputFormat.TABLE, help='The way to output data'
    ),
) -> None:
    """List the videos in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    # Retrieve the videos
    videos = db.get_videos(
        specification=_filter.as_spec(),
        sorting=_sort,
    )

    formatter = OutputFormatVideo(console)

    if videos:
        if output_format == OutputFormat.TABLE:
            formatter.as_table(videos, title='Videos')
        elif output_format == OutputFormat.DETAILS:
            formatter.as_details(videos)
    else:
        console.print('[yellow]No videos match the filter[/yellow]')
