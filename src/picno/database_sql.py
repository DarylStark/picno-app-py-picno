"""Module with the SQL implementation for the database."""

from collections.abc import Callable, Sequence
from datetime import date
from sqlite3 import Connection as SQLiteConnection
from sqlite3 import Cursor as SQLiteCursor
from typing import Any, TypeVar, cast, override

from sqlalchemy import ColumnElement, Delete, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import InstrumentedAttribute, selectinload
from sqlalchemy.orm.interfaces import ORMOption
from sqlalchemy.sql.sqltypes import String
from sqlmodel import (
    AutoString,
    Session,
    SQLModel,
    and_,
    col,
    create_engine,
    delete,
    func,
    select,
)
from sqlmodel.sql.expression import SelectOfScalar

from picno.specs_labels import NameIsLabelSpec
from picno.specs_scenes import (
    HasLabelSceneSpec,
    HasPersonSceneSpec,
    SceneSpecification,
)
from picno.specs_videos import (
    HasLabelVideoSpec,
    IdIsVideoSpec,
    NameIsVideoSpec,
    VideoSpecification,
)

from .database import (
    UNSET,
    Database,
    LabelSpecification,
    RetrieveOption,
    SelectCallbackImage,
    SelectCallbackLabel,
    SelectCallbackPerson,
    SelectCallbackScene,
    SelectCallbackVideo,
    SortField,
    SortOrder,
    UnsetType,
)
from .exceptions import (
    CallbackAbortedError,
    ImageAlreadyExistsError,
    ImageDoesNotExistError,
    InvalidSortFieldForResourceError,
    LabelAlreadyExistsError,
    LabelDoesNotExistError,
    NotAllScenesHaveATitleError,
    PersonAlreadyExistsError,
    PersonDoesNotExistError,
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    SceneAlreadyExistsError,
    VideoAlreadyExistsError,
    VideoNotFoundError,
)
from .model import (
    Image,
    ImageLabelLink,
    ImagePersonLink,
    Label,
    LabelLinkTable,
    Person,
    PersonLabelLink,
    PersonLinkTable,
    ResourceStatus,
    Scene,
    SceneLabelLink,
    ScenePersonLink,
    TableResource,
    Video,
    VideoLabelLink,
)
from .specs import AndSpecification, NotSpecification, Specification
from .specs_images import (
    HasLabelImageSpec,
    HasPersonImageSpec,
    ImageSpecification,
    NameIsImageSpec,
)
from .specs_persons import (
    HasLabelPersonSpec,
    NameIsPersonSpec,
    PersonSpecification,
)

LabelLinkTableType = TypeVar('LabelLinkTableType', bound=LabelLinkTable)
PersonLinkTableType = TypeVar('PersonLinkTableType', bound=PersonLinkTable)
TableResourceType = TypeVar('TableResourceType', bound=TableResource)
TableResourceTypeA = TypeVar('TableResourceTypeA', bound=TableResource)


class DatabaseSql(Database):
    """Database implementation for SQL databases."""

    def __init__(self, database_url: str) -> None:
        """Create the needed engine."""
        self._engine = create_engine(database_url, echo=False)

        @event.listens_for(self._engine, 'connect')
        def set_sqlite_pragma(
            dbapi_connection: SQLiteConnection,
            connection_record: object,
        ) -> None:
            cursor: SQLiteCursor = dbapi_connection.cursor()
            cursor.execute('PRAGMA case_sensitive_like = ON')
            cursor.execute('PRAGMA foreign_keys = ON')
            cursor.close()

        self._create_tables()

    def _create_tables(self) -> None:
        """Method to create the needed tables."""
        SQLModel.metadata.create_all(self._engine)

    def _convert_options_to_sql_options(
        self, options: Sequence[RetrieveOption] | None
    ) -> list[ORMOption]:
        """Convert the RetrieveOptions to options SQLModel can understand."""
        if options is None:
            return []

        retrieve_options: list[ORMOption] = []
        if RetrieveOption.LOAD_PERSON_LABELS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Person.labels))
            )
        if RetrieveOption.LOAD_IMAGE_LABELS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Image.labels))
            )
        if RetrieveOption.LOAD_IMAGE_PERSONS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Image.persons))
            )
        if RetrieveOption.LOAD_VIDEO_SCENES in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Video.scenes))
            )
        if RetrieveOption.LOAD_VIDEO_LABELS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Video.labels))
            )
        if RetrieveOption.LOAD_SCENE_VIDEO in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Scene.video))
            )
        if RetrieveOption.LOAD_SCENE_LABELS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Scene.labels))
            )
        if RetrieveOption.LOAD_SCENE_PERSONS in options:
            retrieve_options.append(
                selectinload(cast(InstrumentedAttribute, Scene.persons))
            )
        return retrieve_options

    def _set_options_in_statement(
        self,
        statement: SelectOfScalar,
        *,
        options: Sequence[RetrieveOption] | None = None,
    ) -> SelectOfScalar:
        """Set the options in a statement."""
        sql_options = self._convert_options_to_sql_options(options=options)
        for option in sql_options:
            statement = statement.options(option)
        return statement

    def _convert_sorting_to_sql_sorting[SqlTable: SQLModel](
        self, model: type[SqlTable], sorting: Sequence[SortField] | None
    ) -> list[ColumnElement]:
        """Convert a sorting list to sorting SQLModel can understand."""
        sorts: list[ColumnElement] = []
        for sortfield in sorting or []:
            attr = getattr(model, sortfield.field, None)

            if not isinstance(attr, InstrumentedAttribute) and not hasattr(
                attr, '__clause_element__'
            ):
                raise InvalidSortFieldForResourceError(
                    f'Field "{sortfield.field}" is not a valid field to sort '
                    f'on for model "{model.__name__}"'
                )

            column = attr.__clause_element__()
            is_string = isinstance(column.type, (String, AutoString))

            sort_col = (
                func.lower(column)
                if is_string and not sortfield.case_sensitive_sort
                else column
            )
            sort_col = (
                sort_col.desc()
                if sortfield.order == SortOrder.DESC
                else sort_col.asc()
            )

            sorts.append(sort_col)
        return sorts

    def _set_sorting_in_statement[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        statement: SelectOfScalar,
        *,
        sorting: Sequence[SortField] | None = None,
    ) -> SelectOfScalar:
        """Set the sorting in a statement."""
        sql_sorting = self._convert_sorting_to_sql_sorting(
            model, sorting=sorting
        )
        if sql_sorting:
            statement = statement.order_by(*sql_sorting)
        return statement

    def _build_composite_specification[SqlTable: SQLModel](
        self,
        specification: Specification[SqlTable],
        specifications: Specification[SqlTable] | None,
    ) -> Specification[SqlTable]:
        """Method to combine two specifications into one."""
        if specifications:
            return AndSpecification(spec_a=specification, spec_b=specifications)
        return specification

    def _build_select_statement[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
    ) -> SelectOfScalar[SqlTable]:
        statement = select(model)
        if specification:
            statement = statement.where(specification.as_sql())
        return statement

    def _build_delete_statement[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
    ) -> Delete:
        statement = delete(model)
        if specification:
            statement = statement.where(specification.as_sql())
        return statement

    def _create_resource[SqlTable: SQLModel](
        self, obj: SqlTable, *, session: Session | None = None
    ) -> SqlTable:
        """Method to create resources in the database."""
        if session is None:
            with Session(self._engine) as created_session:
                obj = self._create_resource_with_session(created_session, obj)
                try:
                    created_session.commit()
                except IntegrityError as exc:
                    created_session.rollback()
                    raise ResourceAlreadyExistsError(
                        f'{type(obj).__name__} could not be created because '
                        'a resource with the same unique value already exists.'
                    ) from exc
                created_session.refresh(obj)
                return obj
        return self._create_resource_with_session(session, obj)

    def _create_resource_with_session[SqlTable: SQLModel](
        self, session: Session, obj: SqlTable
    ) -> SqlTable:
        """Method to create resources in the database."""
        session.add(obj)
        return obj

    def _create_resources[SqlTable: SQLModel](
        self, objs: list[SqlTable], *, session: Session | None = None
    ) -> list[SqlTable]:
        """Method to create many resourcess in the database."""
        if session is None:
            with Session(self._engine) as created_session:
                objs = self._create_resources_with_session(
                    created_session, objs
                )
                try:
                    created_session.commit()
                except IntegrityError as exc:
                    created_session.rollback()
                    raise ResourceAlreadyExistsError(
                        'Resources could not be created because one or more '
                        'resources with the same unique value already exist.'
                    ) from exc
                for obj in objs:
                    created_session.refresh(obj)
                return objs
        return self._create_resources_with_session(session, objs)

    def _create_resources_with_session[SqlTable: SQLModel](
        self, session: Session, objs: list[SqlTable]
    ) -> list[SqlTable]:
        """Method to create many resourcess in the database."""
        for obj in objs:
            session.add(obj)
        return objs

    def _get_resource_from_field[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        field_name: str,
        field_value: str,
        *,
        session: Session | None = None,
        options: Sequence[RetrieveOption] | None = None,
    ) -> SqlTable | None:
        """Generic method to retrieve a single item on a arbitrary value."""
        if session is None:
            with Session(self._engine) as created_session:
                return self._get_resource_from_field_with_session(
                    created_session,
                    model,
                    field_name,
                    field_value,
                    options=options,
                )
        return self._get_resource_from_field_with_session(
            session,
            model,
            field_name,
            field_value,
            options=options,
        )

    def _get_resource_from_field_with_session[SqlTable: SQLModel](
        self,
        session: Session,
        model: type[SqlTable],
        field_name: str,
        field_value: str,
        *,
        options: Sequence[RetrieveOption] | None = None,
    ) -> SqlTable | None:
        """Generic method to retrieve a single item on a arbitrary value."""
        field_name_sql = getattr(model, field_name)
        query = col(field_name_sql) == field_value
        statement = select(model).where(query)
        statement = self._set_options_in_statement(statement, options=options)
        return session.exec(statement).one_or_none()

    def _get_resources[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
        options: Sequence[RetrieveOption] | None = None,
        session: Session | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[SqlTable]:
        """Method to retrieve (a subset of) the resources in the database."""
        if session is None:
            with Session(self._engine) as created_session:
                return self._get_resources_with_session(
                    created_session,
                    model,
                    specification=specification,
                    options=options,
                    sorting=sorting,
                )
        return self._get_resources_with_session(
            session,
            model,
            specification=specification,
            options=options,
        )

    def _get_resources_with_session[SqlTable: SQLModel](
        self,
        session: Session,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[SqlTable]:
        """Method to retrieve (a subset of) the resources in the database."""
        statement = select(model)
        statement = self._set_sorting_in_statement(
            model, statement, sorting=sorting
        )
        if specification:
            statement = statement.where(specification.as_sql())
        statement = self._set_options_in_statement(statement, options=options)
        return list(session.exec(statement).all())

    def _connect_one_resource_to_many_resources(
        self,
        resource_type: type[TableResourceTypeA],
        resource_search_field: str,
        resource_search_value: str,
        resource_field_in_link_table: str,
        resources_type: type[TableResourceType],
        resources_field_in_link_table: str,
        resource_spec: Specification[TableResourceType] | None,
        link_table: type[SQLModel],
        *,
        preprocessor: Callable[
            [TableResourceTypeA, TableResourceType, Session], None
        ]
        | None = None,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        """Method to connect two resources together."""
        return_list: list[TableResourceType] = []
        with Session(self._engine) as session:
            resource_a = self._get_resource_from_field(
                resource_type,
                resource_search_field,
                resource_search_value,
                session=session,
            )

            if resource_a is None:
                raise ResourceNotFoundError(
                    f'{resource_type.__name__} with '
                    f'{resource_search_field}="{resource_search_value}" '
                    'does not exist.'
                )

            resources = self._get_resources(
                resources_type, specification=resource_spec, session=session
            )

            if select_callback and not select_callback(resources):
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            for resource in resources:
                if preprocessor is not None:
                    preprocessor(resource_a, resource, session)

                link_table_args = {
                    resource_field_in_link_table: getattr(
                        resource_a, 'id', None
                    ),
                    resources_field_in_link_table: getattr(
                        resource, 'id', None
                    ),
                }

                link_resource = link_table(**link_table_args)
                self._create_resource(link_resource, session=session)
                return_list.append(resource)
                session.refresh(resource)

            session.commit()
        return return_list

    def _disconnect_one_resource_from_many_resources(
        self,
        resource_type: type[TableResourceTypeA],
        resource_search_field: str,
        resource_search_value: str,
        resource_field_in_link_table: str,
        resources_type: type[TableResourceType],
        resources_field_in_link_table: str,
        resource_spec: Specification[TableResourceType] | None,
        link_table: type[SQLModel],
        *,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        """Method to remove a resource from resources."""
        return_list: list[TableResourceType] = []
        with Session(self._engine) as session:
            resource_a = self._get_resource_from_field(
                resource_type,
                resource_search_field,
                resource_search_value,
                session=session,
            )

            if resource_a is None:
                raise ResourceNotFoundError(
                    f'{resource_type.__name__} with '
                    f'{resource_search_field}="{resource_search_value}" '
                    'does not exist.'
                )

            resources = self._get_resources(
                resources_type, specification=resource_spec, session=session
            )

            if select_callback and not select_callback(resources):
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            for resource in resources:
                statement = delete(link_table).where(
                    and_(
                        getattr(link_table, resource_field_in_link_table)
                        == resource_a.id,
                        getattr(link_table, resources_field_in_link_table)
                        == resource.id,
                    )
                )
                session.refresh(resource)
                session.exec(statement)
                return_list.append(resource)

            session.commit()

        return return_list

    def _update_resources[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        new_data: dict[str, Any],
        *,
        specification: Specification[SqlTable] | None = None,
        select_callback: Callable[[Sequence[SqlTable]], bool] | None = None,
        callback_before_updating: bool = False,
    ) -> list[SqlTable]:
        updated_resources: list[SqlTable] = []
        with Session(self._engine) as session:
            resources = self._get_resources_with_session(
                session, model, specification=specification
            )

            if (
                select_callback
                and callback_before_updating
                and not select_callback(resources)
            ):
                session.rollback()
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            for resource in resources:
                for field, value in new_data.items():
                    setattr(resource, field, value)
                    if (
                        session.is_modified(resource)
                        and resource not in updated_resources
                    ):
                        updated_resources.append(resource)

            if (
                select_callback
                and not callback_before_updating
                and not select_callback(updated_resources)
            ):
                session.rollback()
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            session.commit()

            for resource in updated_resources:
                session.refresh(resource)
        return updated_resources

    def _add_label_to_resource(
        self,
        resource_type: type[TableResourceType],
        link_table: type[LabelLinkTableType],
        resource_field: str,
        label: str,
        *,
        specification: Specification[TableResourceType] | None = None,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        def preprocess(
            label_obj: Label, resource: TableResourceType, session: Session
        ) -> None:
            """Prepreocess the image by removing labels already in the group.

            This is only needed when adding labels that are in a group, meaning
            they are written as 'group:label'. There can only be one label in a
            group per resource.
            """
            if not label_obj.group:
                return

            same_group_labels_ids = [
                group_label.id
                for group_label in getattr(resource, 'labels', [])
                if group_label.group == label_obj.group
            ]

            statement = delete(link_table).where(
                and_(
                    getattr(link_table, resource_field) == resource.id,
                    col(link_table.label_id).in_(same_group_labels_ids),
                )
            )
            session.exec(statement)

        try:
            return self._connect_one_resource_to_many_resources(
                Label,
                'name',
                label,
                'label_id',
                resource_type,
                resource_field,
                specification,
                link_table,
                preprocessor=preprocess,
                select_callback=select_callback,
            )
        except ResourceNotFoundError as exc:
            raise LabelDoesNotExistError(
                f'Label "{label}" does not exist'
            ) from exc

    def _add_person_to_resource(
        self,
        resource_type: type[TableResourceType],
        link_table: type[PersonLinkTableType],
        resource_field: str,
        person: str,
        *,
        specification: Specification[TableResourceType] | None = None,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        try:
            return self._connect_one_resource_to_many_resources(
                Person,
                'name',
                person,
                'person_id',
                resource_type,
                resource_field,
                specification,
                link_table,
                select_callback=select_callback,
            )
        except ResourceNotFoundError as exc:
            raise PersonDoesNotExistError(
                f'Person "{person}" does not exist'
            ) from exc

    def _remove_label_from_resource(
        self,
        resource_type: type[TableResourceType],
        link_table: type[LabelLinkTableType],
        resource_field: str,
        label: str,
        *,
        specification: Specification[TableResourceType] | None = None,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        """Method to remove a label from images."""
        try:
            return self._disconnect_one_resource_from_many_resources(
                Label,
                'name',
                label,
                'label_id',
                resource_type,
                resource_field,
                specification,
                link_table,
                select_callback=select_callback,
            )
        except ResourceNotFoundError as exc:
            raise LabelDoesNotExistError(
                f'Label "{label}" does not exist'
            ) from exc

    def _remove_person_from_resource(
        self,
        resource_type: type[TableResourceType],
        link_table: type[PersonLinkTableType],
        resource_field: str,
        person: str,
        *,
        specification: Specification[TableResourceType] | None = None,
        select_callback: Callable[[Sequence[TableResourceType]], bool]
        | None = None,
    ) -> list[TableResourceType]:
        """Method to remove a person from resources."""
        try:
            return self._disconnect_one_resource_from_many_resources(
                Person,
                'name',
                person,
                'person_id',
                resource_type,
                resource_field,
                specification,
                link_table,
                select_callback=select_callback,
            )
        except ResourceNotFoundError as exc:
            raise PersonDoesNotExistError(
                f'Person "{person}" does not exist'
            ) from exc

    def _delete_resources[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
        select_callback: Callable[[Sequence[SqlTable]], bool] | None = None,
        session: Session | None = None,
    ) -> int:
        """Delete resources matching a specification.

        Returns:
            The number of resources deleted.
        """
        if session is None:
            with Session(self._engine) as created_session:
                count = self._delete_resources_with_session(
                    created_session,
                    model,
                    specification=specification,
                    select_callback=select_callback,
                )
                if count:
                    created_session.commit()
                return count
        return self._delete_resources_with_session(
            session,
            model,
            specification=specification,
            select_callback=select_callback,
        )

    def _delete_resources_with_session[SqlTable: SQLModel](
        self,
        session: Session,
        model: type[SqlTable],
        *,
        specification: Specification[SqlTable] | None = None,
        select_callback: Callable[[Sequence[SqlTable]], bool] | None = None,
    ) -> int:
        """Delete resources matching a specification.

        Returns:
            The number of resources deleted.
        """
        if select_callback:
            statement_select = self._build_select_statement(
                model, specification=specification
            )
            items = session.exec(statement_select).all()
            if not select_callback(items):
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

        statement_delete = self._build_delete_statement(
            model, specification=specification
        )
        result = session.exec(statement_delete)
        return result.rowcount

    @override
    def close(self) -> None:
        """Close the database."""
        self._engine.dispose()

    @override
    def create_labels(self, names: list[str]) -> list[Label]:
        """Method to add multiple labels to the database."""
        objs: list[Label] = [Label(name=name) for name in names]
        try:
            return self._create_resources(objs)
        except ResourceAlreadyExistsError as exc:
            raise LabelAlreadyExistsError(
                'One or more labels with these names already exist.'
            ) from exc

    @override
    def get_labels(
        self,
        *,
        specification: LabelSpecification | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Label]:
        """Method to retrieve (a subset of) the labels in the database."""
        return self._get_resources(
            Label, specification=specification, sorting=sorting
        )

    @override
    def rename_label(
        self,
        label_name: str,
        new_name: str,
        *,
        select_callback: SelectCallbackLabel | None = None,
    ) -> Label:
        """Rename a label."""
        try:
            rv = self._update_resources(
                Label,
                {'name': new_name},
                specification=NameIsLabelSpec(label_name, False),
                select_callback=select_callback,
                callback_before_updating=True,
            )
        except IntegrityError as exc:
            raise LabelAlreadyExistsError(
                f'A label named "{new_name}" already exists.'
            ) from exc

        if len(rv) == 1:
            return rv[0]

        raise LabelDoesNotExistError(f'Label "{label_name}" does not exist.')

    @override
    def delete_labels(
        self,
        *,
        specification: LabelSpecification | None = None,
        select_callback: SelectCallbackLabel | None = None,
    ) -> int:
        """Delete labels matching a specification.

        Returns:
            The number of labels deleted.
        """
        return self._delete_resources(
            Label, specification=specification, select_callback=select_callback
        )

    @override
    def create_persons(
        self, names: list[str], *, birthdate: date | None = None
    ) -> list[Person]:
        """Method to add multiple persons to the database."""
        objs: list[Person] = [
            Person(name=name, birthdate=birthdate) for name in names
        ]
        try:
            return self._create_resources(objs)
        except ResourceAlreadyExistsError as exc:
            raise PersonAlreadyExistsError(
                'One or more persons with these names already exist.'
            ) from exc

    @override
    def get_persons(
        self,
        *,
        specification: PersonSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Person]:
        """Method to retrieve (a subset of) the persons in the database."""
        return self._get_resources(
            Person,
            specification=specification,
            options=options,
            sorting=sorting,
        )

    @override
    def rename_person(
        self,
        person_name: str,
        new_name: str,
        *,
        select_callback: SelectCallbackPerson | None = None,
    ) -> Person:
        """Rename a person."""
        try:
            rv = self._update_resources(
                Person,
                {'name': new_name},
                specification=NameIsPersonSpec(person_name, False),
                select_callback=select_callback,
                callback_before_updating=True,
            )
        except IntegrityError as exc:
            raise PersonAlreadyExistsError(
                f'A person named "{new_name}" already exists.'
            ) from exc

        if len(rv) == 1:
            return rv[0]

        raise PersonDoesNotExistError(f'Person "{person_name}" does not exist.')

    @override
    def set_birthdate_for_persons(
        self,
        new_birthdate: date | None = None,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Set the birthday for persons."""
        return self._update_resources(
            Person,
            new_data={'birthdate': new_birthdate},
            specification=specification,
            select_callback=select_callback,
        )

    @override
    def delete_persons(
        self,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> int:
        """Delete persons matching a specification.

        Returns:
            The number of persons deleted.
        """
        return self._delete_resources(
            Person, specification=specification, select_callback=select_callback
        )

    @override
    def add_label_to_persons(
        self,
        label: str,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Method to add a label to a persons."""
        return self._add_label_to_resource(
            Person,
            PersonLabelLink,
            'person_id',
            label,
            specification=self._build_composite_specification(
                NotSpecification(HasLabelPersonSpec(label_name=label)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_label_from_persons(
        self,
        label: str,
        *,
        specification: PersonSpecification | None = None,
        select_callback: SelectCallbackPerson | None = None,
    ) -> list[Person]:
        """Method to remove a label from persons."""
        return self._remove_label_from_resource(
            Person,
            PersonLabelLink,
            'person_id',
            label,
            specification=self._build_composite_specification(
                HasLabelPersonSpec(label_name=label),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def create_images_from_objects(
        self, images: Sequence[Image]
    ) -> list[Image]:
        """Create and image from a Image object."""
        return_list: list[Image] = []
        with Session(self._engine) as session:
            for image in images:
                return_list.append(
                    self._create_resource_with_session(session, image)
                )

            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ImageAlreadyExistsError(
                    'Image with this name already exists'
                ) from exc
        return return_list

    @override
    def create_videos_from_objects(
        self, videos: Sequence[Video]
    ) -> list[Video]:
        """Create and videos from a Video object."""
        return_list: list[Video] = []
        with Session(self._engine) as session:
            for video in videos:
                if len(video.scenes) == 0:
                    video.scenes = [Scene()]

                return_list.append(
                    self._create_resource_with_session(session, video)
                )

            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise VideoAlreadyExistsError(
                    'Video with this name already exists'
                ) from exc
        return return_list

    @override
    def delete_scenes(
        self,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> int:
        """Delete scenes matching a specification."""
        return self._delete_resources(
            Scene, specification=specification, select_callback=select_callback
        )

    @override
    def create_scenes_from_objects(
        self, scenes: Sequence[Scene]
    ) -> list[Scene]:
        """Create multiple scenes from mulitple scene objects."""
        return_list: list[Scene] = []
        with Session(self._engine) as session:
            for scene in scenes:
                return_list.append(
                    self._create_resource_with_session(session, scene)
                )

            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise SceneAlreadyExistsError(
                    'Scene with this title already exists'
                ) from exc
        return return_list

    @override
    def create_scenes(
        self,
        video_id: int,
        titles: Sequence[str],
        starttime: float | None = None,
        endtime: float | None = None,
    ) -> list[Scene]:
        """Create multiple scenes from multiple titles."""
        scenes: list[Scene] = []

        # Check if all videos have titles
        video = self.get_videos(
            specification=IdIsVideoSpec(id=video_id),
            options=[RetrieveOption.LOAD_VIDEO_SCENES],
        )
        if len(video) != 1:
            raise VideoNotFoundError(
                f'Video with id {video_id} does not exist.'
            )

        if not all([scene.title is not None for scene in video[0].scenes]):
            raise NotAllScenesHaveATitleError(
                f'Not all scenes have a title for video {video_id}.'
            )

        for title in titles:
            scene_title = title or None
            scenes.append(
                Scene(
                    video_id=video_id,
                    title=scene_title,
                    start=starttime,
                    end=endtime,
                )
            )
        return self.create_scenes_from_objects(scenes)

    @override
    def get_images(
        self,
        *,
        specification: ImageSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Image]:
        """Method to retrieve (a subset of) the images in the database."""
        return self._get_resources(
            Image, specification=specification, options=options, sorting=sorting
        )

    @override
    def get_videos(
        self,
        *,
        specification: VideoSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Video]:
        """Method to retrieve (a subset of) the videos in the database."""
        return self._get_resources(
            Video, specification=specification, options=options, sorting=sorting
        )

    @override
    def get_scenes(
        self,
        *,
        specification: SceneSpecification | None = None,
        options: Sequence[RetrieveOption] | None = None,
        sorting: Sequence[SortField] | None = None,
    ) -> list[Scene]:
        """Method to retrieve (a subset of) the scenes in the database."""
        return self._get_resources(
            Scene, specification=specification, options=options, sorting=sorting
        )

    @override
    def set_image_status(
        self,
        status: ResourceStatus,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to set the status of specific images."""
        rv = self._update_resources(
            Image,
            {'status': status},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

        return rv

    @override
    def set_scene_status(
        self,
        status: ResourceStatus,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to set the status of specific scenes."""
        rv = self._update_resources(
            Scene,
            {'status': status},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

        return rv

    @override
    def set_scene_title(
        self,
        title: str | None,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to set the title of specific scenes."""
        rv = self._update_resources(
            Scene,
            {'title': title},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

        return rv

    @override
    def set_video_status(
        self,
        status: ResourceStatus,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to set the status of specific videos."""
        rv = self._update_resources(
            Video,
            {'status': status},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

        return rv

    @override
    def add_label_to_images(
        self,
        label: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to add a label to a images."""
        return self._add_label_to_resource(
            Image,
            ImageLabelLink,
            'image_id',
            label,
            specification=self._build_composite_specification(
                NotSpecification(HasLabelImageSpec(label_name=label)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def add_person_to_images(
        self,
        person: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to add a person to a images."""
        return self._add_person_to_resource(
            Image,
            ImagePersonLink,
            'image_id',
            person,
            specification=self._build_composite_specification(
                NotSpecification(HasPersonImageSpec(person_name=person)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_label_from_images(
        self,
        label: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to remove a label from images."""
        return self._remove_label_from_resource(
            Image,
            ImageLabelLink,
            'image_id',
            label,
            specification=self._build_composite_specification(
                HasLabelImageSpec(label_name=label),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_person_from_images(
        self,
        person: str,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Method to remove a person from images."""
        return self._remove_person_from_resource(
            Image,
            ImagePersonLink,
            'image_id',
            person,
            specification=self._build_composite_specification(
                HasPersonImageSpec(person_name=person),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def set_favorite_for_images(
        self,
        favorite: bool,
        *,
        specification: ImageSpecification | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Set the favorite flag for specific images."""
        return self._update_resources(
            Image,
            {'favorite': favorite},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

    @override
    def set_favorite_for_videos(
        self,
        favorite: bool,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Set the favorite flag for specific images."""
        return self._update_resources(
            Video,
            {'favorite': favorite},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

    @override
    def set_favorite_for_scenes(
        self,
        favorite: bool,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Set the favorite flag for specific scenes."""
        return self._update_resources(
            Scene,
            {'favorite': favorite},
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

    @override
    def set_timestamp_for_scenes(
        self,
        starttime: float | None | UnsetType = UNSET,
        endtime: float | None | UnsetType = UNSET,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Set the timestamp for scenes."""
        change_dict: dict[str, float | None] = {}

        if not isinstance(starttime, UnsetType):
            change_dict['start'] = starttime
        if not isinstance(endtime, UnsetType):
            change_dict['end'] = endtime

        return self._update_resources(
            Scene,
            change_dict,
            specification=specification,
            select_callback=select_callback,
            callback_before_updating=False,
        )

    @override
    def rename_image(
        self,
        image_title: str,
        new_title: str,
        *,
        select_callback: SelectCallbackImage | None = None,
    ) -> Image:
        """Rename a image."""
        try:
            rv = self._update_resources(
                Image,
                {'title': new_title},
                specification=NameIsImageSpec(image_title, False),
                select_callback=select_callback,
                callback_before_updating=True,
            )
        except IntegrityError as exc:
            raise ImageAlreadyExistsError(
                f'A image named "{new_title}" already exists.'
            ) from exc

        if len(rv) == 1:
            return rv[0]

        raise ImageDoesNotExistError(f'Image {image_title} not found')

    @override
    def rename_video(
        self,
        video_title: str,
        new_title: str,
        *,
        select_callback: SelectCallbackVideo | None = None,
    ) -> Video:
        """Rename a video."""
        try:
            rv = self._update_resources(
                Video,
                {'title': new_title},
                specification=NameIsVideoSpec(video_title, False),
                select_callback=select_callback,
                callback_before_updating=True,
            )
        except IntegrityError as exc:
            raise VideoAlreadyExistsError(
                f'A video titled "{new_title}" already exists.'
            ) from exc

        if len(rv) == 1:
            return rv[0]

        raise VideoNotFoundError(f'Video "{video_title}" does not exist.')

    @override
    def add_label_to_scenes(
        self,
        label: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to add a label to a scenes."""
        return self._add_label_to_resource(
            Scene,
            SceneLabelLink,
            'scene_id',
            label,
            specification=self._build_composite_specification(
                NotSpecification(HasLabelSceneSpec(label_name=label)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def add_person_to_scenes(
        self,
        person: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to add a person to a scene."""
        return self._add_person_to_resource(
            Scene,
            ScenePersonLink,
            'scene_id',
            person,
            specification=self._build_composite_specification(
                NotSpecification(HasPersonSceneSpec(person_name=person)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_label_from_scenes(
        self,
        label: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to remove a label from scenes."""
        return self._remove_label_from_resource(
            Scene,
            SceneLabelLink,
            'scene_id',
            label,
            specification=self._build_composite_specification(
                HasLabelSceneSpec(label_name=label),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_person_from_scenes(
        self,
        person: str,
        *,
        specification: SceneSpecification | None = None,
        select_callback: SelectCallbackScene | None = None,
    ) -> list[Scene]:
        """Method to remove a person from scenes."""
        return self._remove_person_from_resource(
            Scene,
            ScenePersonLink,
            'scene_id',
            person,
            specification=self._build_composite_specification(
                HasPersonSceneSpec(person_name=person),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def remove_label_from_videos(
        self,
        label: str,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to remove a label from scenes."""
        return self._remove_label_from_resource(
            Video,
            VideoLabelLink,
            'video_id',
            label,
            specification=self._build_composite_specification(
                HasLabelVideoSpec(label_name=label),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def add_label_to_videos(
        self,
        label: str,
        *,
        specification: VideoSpecification | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Method to add a label to a scenes."""
        return self._add_label_to_resource(
            Video,
            VideoLabelLink,
            'video_id',
            label,
            specification=self._build_composite_specification(
                NotSpecification(HasLabelVideoSpec(label_name=label)),
                specification,
            ),
            select_callback=select_callback,
        )

    @override
    def transform_images(
        self,
        transform_fn: Callable[[Image], None],
        *,
        specification: ImageSpecification | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
        select_callback: SelectCallbackImage | None = None,
    ) -> list[Image]:
        """Transform one or more images."""
        return self._transform_resources(
            Image,
            transform_fn,
            specification=specification,
            progress_callback=progress_callback,
            select_callback=select_callback,
        )

    @override
    def transform_videos(
        self,
        transform_fn: Callable[[Video], None],
        *,
        specification: VideoSpecification | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
        select_callback: SelectCallbackVideo | None = None,
    ) -> list[Video]:
        """Transform one or more videos."""
        return self._transform_resources(
            Video,
            transform_fn,
            specification=specification,
            progress_callback=progress_callback,
            select_callback=select_callback,
        )

    def _transform_resources[SqlTable: SQLModel](
        self,
        model: type[SqlTable],
        transform_fn: Callable[[SqlTable], None],
        *,
        specification: Specification[SqlTable] | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
        select_callback: Callable[[Sequence[SqlTable]], bool] | None = None,
        callback_before_updating: bool = False,
    ) -> list[SqlTable]:
        updated_resources: list[SqlTable] = []
        with Session(self._engine) as session:
            resources = self._get_resources_with_session(
                session, model, specification=specification
            )

            if (
                select_callback
                and callback_before_updating
                and not select_callback(resources)
            ):
                session.rollback()
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            for idx, resource in enumerate(resources):
                transform_fn(resource)
                if (
                    session.is_modified(resource)
                    and resource not in updated_resources
                ):
                    updated_resources.append(resource)
                if progress_callback:
                    progress_callback(len(resources), idx)

            if (
                select_callback
                and not callback_before_updating
                and not select_callback(updated_resources)
            ):
                session.rollback()
                raise CallbackAbortedError(
                    'Operation was cancelled by the selection callback.'
                )

            session.commit()

            for resource in updated_resources:
                session.refresh(resource)
        return updated_resources
