"""Module with the `pico scenes` options."""

from typer import Argument, BadParameter, Context, Option, Typer

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.cli_helpers import (
    OutputFormat,
    create_delete_confirm_callback,
    create_executor_confirm_callback,
    create_label_confirm_callback,
    create_unlabel_confirm_callback,
    create_update_confirm_callback,
    get_executor_configuration,
    with_filters,
    with_force_flag,
    with_sort_field,
)
from picno.cli_output import OutputFormatScene
from picno.database import UNSET, RetrieveOption, SortField, UnsetType
from picno.model import (
    ResourceStatus,
    Scene,
)
from picno.resource_filter import (
    ResourceFilter,
    ResourceFilterBuilderScene,
)

from .cli_context import get_initialized_project

scenes = Typer(name='scenes', help='Scene management')
filter_gen = CliFilterArgGenerator(ResourceFilterBuilderScene())


def _timepoint_to_seconds(value: str | None) -> float | None:
    if value is None:
        return None

    parts = value.split(':')
    if len(parts) != 3 or any(
        len(part) != 2 or not part.isascii() or not part.isdigit()
        for part in parts
    ):
        raise BadParameter('Timepoint must be in hh:mm:ss format')

    hours, minutes, seconds = (int(part) for part in parts)
    if minutes > 59 or seconds > 59:
        raise BadParameter('Minutes and seconds must be between 00 and 59')

    return float(hours * 3600 + minutes * 60 + seconds)


@scenes.command(name='ls', help='List scenes')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='effective_title,start,id')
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
        options=[
            RetrieveOption.LOAD_SCENE_VIDEO,
            RetrieveOption.LOAD_SCENE_LABELS,
            RetrieveOption.LOAD_SCENE_PERSONS,
        ],
    )

    formatter = OutputFormatScene(console)

    if scenes:
        if output_format == OutputFormat.TABLE:
            formatter.as_table(scenes, title='Scenes')
        elif output_format == OutputFormat.DETAILS:
            formatter.as_details(scenes)
    else:
        console.print('[yellow]No scenes match the filter[/yellow]')


@scenes.command(name='add', help='Add scenes')
def add(
    ctx: Context,
    video_id: int = Argument(
        help='The ID of the video to attach the scene too'
    ),
    titles: list[str] = Argument(help='The titles for the scene'),
    starttime: str | None = Option(
        default=None, help='The start timepoint in hh:mm:ss format'
    ),
    endtime: str | None = Option(
        default=None, help='The end timepoint in hh:mm:ss format'
    ),
) -> None:
    """Add a scene to the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    scenes = db.create_scenes(
        video_id=video_id,
        titles=titles,
        starttime=_timepoint_to_seconds(starttime),
        endtime=_timepoint_to_seconds(endtime),
    )
    console.print(f'Created {len(scenes)} scenes')


@scenes.command(name='set-status', help='Set the status for scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def set_status(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    new_status: ResourceStatus = Argument(help='The status to set'),
) -> None:
    """Update scene status."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.set_scene_status(
        status=new_status,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated {len(scenes)} scenes')


@scenes.command(name='favorite', help='Favorite specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def favorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
) -> None:
    """List the scenes in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.set_favorite_for_scenes(
        favorite=True,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Set {len(scenes)} scenes as favorite')


@scenes.command(name='unfavorite', help='Unfavorite specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def unfavorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
) -> None:
    """List the scenes in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.set_favorite_for_scenes(
        favorite=False,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed the favorite flag for {len(scenes)} scenes')


@scenes.command(
    name='set-time',
    help='Set a specific time for the scene. At least one of --starttime '
    'and --endtime has to be given. With the remove flags you can remove a '
    'specific time.',
)
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def set_time(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    starttime: str | None = Option(
        default=None, help='The start timepoint in hh:mm:ss format'
    ),
    endtime: str | None = Option(
        default=None, help='The end timepoint in hh:mm:ss format'
    ),
    remove_starttime: bool = Option(
        default=False, help='Remove the starttime.'
    ),
    remove_endtime: bool = Option(default=False, help='Remove the endtime.'),
) -> None:
    """Set the timestamp for scenes."""
    if starttime is not None and remove_starttime:
        raise BadParameter(
            '--starttime cannot be combined with --remove-starttime'
        )
    if endtime is not None and remove_endtime:
        raise BadParameter('--endtime cannot be combined with --remove-endtime')

    starttime_value: float | None | UnsetType = UNSET
    if remove_starttime:
        starttime_value = None
    elif starttime is not None:
        starttime_value = _timepoint_to_seconds(starttime)

    endtime_value: float | None | UnsetType = UNSET
    if remove_endtime:
        endtime_value = None
    elif endtime is not None:
        endtime_value = _timepoint_to_seconds(endtime)

    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.set_timestamp_for_scenes(
        starttime=starttime_value,
        endtime=endtime_value,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated the timestamp for {len(scenes)} scenes')


@scenes.command(name='rm', help='Delete a scene')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def rm(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
) -> None:
    """Delete a scene."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_delete_confirm_callback(
        _force, console, 'effective_title'
    )
    labels = db.delete_scenes(
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Deleted {labels} labels')


@scenes.command(name='mv', help='Rename scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def mv(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    new_title: str = Argument(help='The title to set'),
) -> None:
    """Delete a scene."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    labels = db.set_scene_title(
        title=new_title,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated {len(labels)} labels')


@scenes.command(name='remove-title', help='Remove the title for a scene')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def remove_title(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
) -> None:
    """Delete a scene."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    labels = db.set_scene_title(
        title=None,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated {len(labels)} labels')


@scenes.command(name='label', help='Label specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def label(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to add'),
) -> None:
    """Add a label to scenes."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_label_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.add_label_to_scenes(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Added label "{label_name}" to {len(scenes)} scenes')


@scenes.command(name='unlabel', help='Unlabel specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def unlabel(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to remove'),
) -> None:
    """Remove a label from scenes."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_unlabel_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.remove_label_from_scenes(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed label "{label_name}" from {len(scenes)} scenes')


@scenes.command(name='tag-person', help='Tag a person for specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def tag_person(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    person_name: str = Argument(help='The name of the person to tag'),
) -> None:
    """Add a person to images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.add_person_to_scenes(
        person_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Added person "{person_name}" to {len(scenes)} scenes')


@scenes.command(name='untag-person', help='Untag a person from specific scenes')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='effective_title,start,id')
def untag_person(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    person_name: str = Argument(help='The name of the person to untag'),
) -> None:
    """Remove a person from images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(
        _force, console, 'effective_title'
    )
    scenes = db.remove_person_from_scenes(
        person_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed person "{person_name}" from {len(scenes)} scenes')


@scenes.command(name='exec', help='Execute a command for specific scenes')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
@with_force_flag()
def exec(
    _force: bool,
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Scene],
    ctx: Context,
    executor: str = Argument(help='The executor to run'),
    options: list[str] | None = Option(
        default=None, help='Give options for the executor'
    ),
) -> None:
    """Execute a specific command for specific videos."""
    (_, pm, db, console) = get_initialized_project(ctx)

    executor, profile, option_dict = get_executor_configuration(
        executor, options
    )

    scenes = db.get_scenes(
        specification=_filter.as_spec(),
        sorting=_sort,
        options=[
            RetrieveOption.LOAD_SCENE_VIDEO,
            RetrieveOption.LOAD_SCENE_LABELS,
            RetrieveOption.LOAD_SCENE_PERSONS,
        ],
    )

    run_callback = create_executor_confirm_callback(
        _force, console, 'effective_title'
    )

    pm.run_executor(
        executor=executor,
        resources=scenes,
        profile=profile,
        options=option_dict,
        run_callback=run_callback,
    )
