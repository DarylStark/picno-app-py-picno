"""Module with the `pico scenes` options."""

from typer import Context, Option, Typer

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.cli_helpers import (
    OutputFormat,
    with_filters,
    with_sort_field,
)
from picno.cli_output import OutputFormatScene
from picno.database import RetrieveOption, SortField
from picno.model import (
    Scene,
)
from picno.resource_filter import (
    ResourceFilter,
    ResourceFilterBuilderScene,
)

from .cli_context import get_initialized_project

scenes = Typer(name='scenes', help='Scene management')
filter_gen = CliFilterArgGenerator(ResourceFilterBuilderScene())


@scenes.command(name='ls', help='List scenes')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
def ls(
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    output_format: OutputFormat = Option(
        default=OutputFormat.TABLE, help='The way to output data'
    ),
) -> None:
    """List the scenes in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    # Retrieve the scenes
    scenes = db.get_scenes(
        specification=_filter.as_spec(),
        sorting=_sort,
        options=[RetrieveOption.LOAD_SCENE_VIDEO],
    )

    formatter = OutputFormatScene(console)

    if scenes:
        if output_format == OutputFormat.TABLE:
            formatter.as_table(scenes, title='Scenes')
        elif output_format == OutputFormat.DETAILS:
            formatter.as_details(scenes)
    else:
        console.print('[yellow]No scenes match the filter[/yellow]')
