"""Module with the `pico images` options."""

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
from picno.cli_output import OutputFormatImages
from picno.database import RetrieveOption, SortField
from picno.model import (
    Image,
    ResourceStatus,
)
from picno.resource_filter import (
    ResourceFilter,
    ResourceFilterBuilderImage,
)

from .cli_context import get_initialized_project

images = Typer(name='images', help='Image management')
filter_gen = CliFilterArgGenerator(ResourceFilterBuilderImage())


@images.command(name='ls', help='List images')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
def ls(
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Image],
    ctx: Context,
    output_format: OutputFormat = Option(
        default=OutputFormat.TABLE, help='The way to output data'
    ),
) -> None:
    """List the images in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    # Retrieve the images
    images = db.get_images(
        specification=_filter.as_spec(),
        options=[
            RetrieveOption.LOAD_IMAGE_LABELS,
            RetrieveOption.LOAD_IMAGE_PERSONS,
        ],
        sorting=_sort,
    )

    formatter = OutputFormatImages(console)

    if images:
        if output_format == OutputFormat.TABLE:
            formatter.as_table(images, title='Images')
        elif output_format == OutputFormat.DETAILS:
            formatter.as_details(images)
    else:
        console.print('[yellow]No images match the filter[/yellow]')


@images.command(name='set-status', help='Set the status for images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def set_status(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
    new_status: ResourceStatus = Argument(help='The status to set'),
) -> None:
    """Update image status."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    images = db.set_image_status(
        status=new_status,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Updated {len(images)} images')


@images.command(name='label', help='Label specific images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def label(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to add'),
) -> None:
    """Add a label to images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_label_confirm_callback(_force, console, 'title')
    images = db.add_label_to_images(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Added label "{label_name}" to {len(images)} images')


@images.command(name='unlabel', help='Unlabel specific images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def unlabel(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
    label_name: str = Argument(help='The name of the label to remove'),
) -> None:
    """Remove a label from images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_unlabel_confirm_callback(_force, console, 'title')
    images = db.remove_label_from_images(
        label_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed label "{label_name}" from {len(images)} images')


@images.command(name='favorite', help='Favorite specific images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def favorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
) -> None:
    """List the images in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    images = db.set_favorite_for_images(
        favorite=True,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Set {len(images)} images as favorite')


@images.command(name='unfavorite', help='Unfavorite specific images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def unfavorite(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
) -> None:
    """List the images in the database."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    images = db.set_favorite_for_images(
        favorite=False,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed the favorite flag for {len(images)} images')


@images.command(name='mv', help='Rename a image')
@with_force_flag()
@with_sort_field(default_sort='title,id')
def mv(
    _sort: list[SortField] | None,
    _force: bool,
    ctx: Context,
    old_title: str = Argument(help='Current title of the image'),
    new_title: str = Argument(help='New title of the image'),
) -> None:
    """Rename a image."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    db.rename_image(old_title, new_title, select_callback=select_callback)
    console.print(f'Renamed image "{old_title}" to "{new_title}"')


@images.command(name='exec', help='Execute a command for specific images')
@with_filters(filter_generator=filter_gen)
@with_sort_field(default_sort='title,id')
@with_force_flag()
def exec(
    _force: bool,
    _sort: list[SortField] | None,
    _filter: ResourceFilter[Image],
    ctx: Context,
    executor: str = Argument(help='The executor to run'),
    options: list[str] | None = Option(
        default=None, help='Give options for the executor'
    ),
) -> None:
    """Execute a specific command for specific images."""
    (_, pm, db, console) = get_initialized_project(ctx)

    executor, profile, option_dict = get_executor_configuration(
        executor, options
    )

    images = db.get_images(
        specification=_filter.as_spec(),
        options=[
            RetrieveOption.LOAD_IMAGE_LABELS,
            RetrieveOption.LOAD_IMAGE_PERSONS,
        ],
        sorting=_sort,
    )

    run_callback = create_executor_confirm_callback(_force, console, 'title')

    pm.run_executor(
        executor=executor,
        resources=images,
        profile=profile,
        options=option_dict,
        run_callback=run_callback,
        console=console,
    )


@images.command(name='tag-person', help='Tag a person for specific labels')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def tag_person(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
    person_name: str = Argument(help='The name of the person to tag'),
) -> None:
    """Add a person to images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    images = db.add_person_to_images(
        person_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Added person "{person_name}" to {len(images)} images')


@images.command(name='untag-person', help='Untag a person from specific images')
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def untag_person(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
    person_name: str = Argument(help='The name of the person to untag'),
) -> None:
    """Remove a person from images."""
    (_, _, db, console) = get_initialized_project(ctx)
    select_callback = create_update_confirm_callback(_force, console, 'title')
    images = db.remove_person_from_images(
        person_name,
        specification=_filter.as_spec(),
        select_callback=select_callback,
    )
    console.print(f'Removed person "{person_name}" from {len(images)} images')


@images.command(
    name='update-metadata', help='Update the metadata for specific images'
)
@with_filters(filter_generator=filter_gen)
@with_force_flag()
@with_sort_field(default_sort='title,id')
def update_metadata(
    _sort: list[SortField] | None,
    _force: bool,
    _filter: ResourceFilter[Image],
    ctx: Context,
) -> None:
    """Update metadata for specific images."""
    (_, mgr, db, console) = get_initialized_project(ctx)

    with Progress(console=console) as progress_bar:
        process_task = progress_bar.add_task('Updating...', total=100)

        def cb_process(total: int, done: int) -> None:
            progress_bar.update(process_task, total=total, completed=done)

        images = db.transform_images(
            mgr.set_image_metadata,
            specification=_filter.as_spec(),
            progress_callback=cb_process,
        )

    console.print(f'Update metadata for {len(images)} images')
