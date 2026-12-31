"""Module with the `pico videos` options."""

from rich.progress import Progress
from typer import Argument, Context, Option, Typer

from picno.cli_filter_arg_generator import CliFilterArgGenerator
from picno.cli_helpers import (
    OutputFormat,
    create_executor_confirm_callback,
    create_label_confirm_callback,
    create_unlabel_confirm_callback,
    create_update_confirm_callback,
    get_executor_configuration,
    with_filters,
    with_force_flag,
    with_sort_field,
)
from picno.cli_output import OutputFormatVideo
from picno.database import RetrieveOption, SortField
from picno.model import (
    ResourceStatus,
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
        options=[
            RetrieveOption.LOAD_VIDEO_SCENES,
            RetrieveOption.LOAD_VIDEO_LABELS,
        ],
    )

    formatter = OutputFormatVideo(console)

    if videos:
        if output_format == OutputFormat.TABLE:
            formatter.as_table(videos, title='Videos')
        elif output_format == OutputFormat.DETAILS:
            formatter.as_details(videos)
    else:
        console.print('[yellow]No videos match the filter[/yellow]')


@videos.command(name='set-status', help='Set the status for videos')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def set_status(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
    new_status: ResourceStatus = Argument(help='The status to set'),
) -> None:
    """Update video status."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    videos = db.set_video_status(
        status=new_status,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated {len(videos)} videos')


@videos.command(name='favorite', help='Favorite specific videos')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def favorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
) -> None:
    """Favourite specific videos."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    videos = db.set_favorite_for_videos(
        favorite=True,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Set {len(videos)} videos as favorite')


@videos.command(name='unfavorite', help='Unfavorite specific videos')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def unfavorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
) -> None:
    """Unfavourite specific videos."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    videos = db.set_favorite_for_videos(
        favorite=False,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed the favorite flag for {len(videos)} videos')


@videos.command(name='mv', help='Rename a video')
@with_force_flag()
@with_sort_field(default_sort='title,id')
def mv(
    _sort: list[SortField] | None,
    _force: bool,
    ctx: Context,
    old_title: str = Argument(help='Current title of the video'),
    new_title: str = Argument(help='New title of the video'),
) -> None:
    """Rename a video."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    db.rename_video(old_title, new_title, select_callback=select_callback)
    console.print(f'Renamed video "{old_title}" to "{new_title}"')


@videos.command(name='label', help='Label specific videos')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def label(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to add'),
) -> None:
    """Add a label to scenes."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_label_confirm_callback(_force, console, 'title')
    videos = db.add_label_to_videos(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Added label "{label_name}" to {len(videos)} videos')


@videos.command(name='unlabel', help='Unlabel specific videos')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def unlabel(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to remove'),
) -> None:
    """Remove a label from scenes."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_unlabel_confirm_callback(_force, console, 'title')
    videos = db.remove_label_from_videos(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed label "{label_name}" from {len(videos)} videos')


@videos.command(name='exec', help='Execute a command for specific videos')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
@with_force_flag()
def exec(
    _force: bool,
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Video],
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

    videos = db.get_videos(
        specification=_filter.as_spec(),
        sorting=_sort,
        options=[
            RetrieveOption.LOAD_VIDEO_SCENES,
            RetrieveOption.LOAD_VIDEO_LABELS,
        ],
    )

    run_callback = create_executor_confirm_callback(_force, console, 'title')

    pm.run_executor(
        executor=executor,
        resources=videos,
        profile=profile,
        options=option_dict,
        run_callback=run_callback,
    )


@videos.command(
    name='update-metadata', help='Update the metadata for specific videos'
)
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def update_metadata(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Video],
    ctx: Context,
) -> None:
    """Update metadata for specific images."""
    (_, mgr, db, console) = get_initialized_project(ctx)

    with Progress(console=console) as progress_bar:
        process_task = progress_bar.add_task('Updating...', total=100)

        def cb_process(total: int, done: int) -> None:
            progress_bar.update(process_task, total=total, completed=done)

        videos = db.transform_videos(
            mgr.set_video_metadata,
            specification=_filter.as_spec(),
            progress_callback=cb_process,
        )

    console.print(f'Update metadata for {len(videos)} images')
