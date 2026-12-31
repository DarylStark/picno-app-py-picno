"""Module with exceptions."""


class PicnoError(Exception):
    """Base class for exceptions."""

    __error_name__ = 'Picno'


class ExecutorError(PicnoError):
    """Base class for executor errors."""

    __error_name__ = 'Executor'


class InvalidExecutorOptionsError(ExecutorError):
    """Error when options for a executor are invalid."""


class ExecutorNotFoundError(ExecutorError):
    """Error when an executor is not registered."""


class ExecutorProfileNotFoundError(ExecutorError):
    """Error when an executor profile is not configured."""


class ProjectError(PicnoError):
    """Base class for project errors."""

    __error_name__ = 'Project'


class ImageFileNotFoundError(ProjectError):
    """Error when an image file cannot be found."""


class VideoFileNotFoundError(ProjectError):
    """Error when a video file cannot be found."""


class FileNotInDataDirectoryError(ProjectError):
    """Error when a file is outside the project's data directory."""


class NotAvailableForManagedError(ProjectError):
    """Error when an operation is unavailable for managed projects."""


class CliError(PicnoError):
    """Base class for CLI errors."""

    __error_name__ = 'CLI'


class InvalidArgumentInputError(CliError):
    """Error for invalid input into the CLI arguments."""


class InvalidSortInputError(InvalidArgumentInputError):
    """Error when a CLI sort argument is malformed."""


class InvalidExecutorOptionInputError(InvalidArgumentInputError):
    """Error when a CLI executor option is malformed."""


class InvalidCliContextError(CliError):
    """Error when a CLI operation receives an invalid context."""


class ProjectParseError(CliError):
    """Exception when a project file cannot be parsed."""


class ProjectAlreadyInitializedError(CliError):
    """Exception when a project is already initialized."""


class ProjectNotInitializedError(CliError):
    """Exception when the project is not yet initialized."""


class InvalidFileSizeError(CliError):
    """Exception for invalid file sizes."""


class DatabaseError(PicnoError):
    """Base class for database errors."""

    __error_name__ = 'Database'


class FilterError(PicnoError):
    """Base class for resource-filter errors."""

    __error_name__ = 'Filter'


class InvalidFilterValueError(FilterError):
    """Error when a resource-filter value is invalid."""


class InvalidFilterFieldError(FilterError):
    """Error when a resource field cannot be filtered."""


class FilterConfigurationError(FilterError):
    """Error when the resource-filter configuration is invalid."""


class ResourceAlreadyExistsError(DatabaseError):
    """Exception when a resource with the same unique value already exists."""


class ResourceNotFoundError(DatabaseError):
    """Exception when a generic resource cannot be found."""


class InvalidSortFieldForResourceError(DatabaseError):
    """Exception when a invalid sort field is given."""


class PersonAlreadyExistsError(DatabaseError):
    """Exception when a person with the same unique value already exists."""


class PersonDoesNotExistError(DatabaseError):
    """Exception when the requested person does not exist."""


class PersonLabelLinkAlreadyExistsError(DatabaseError):
    """Exception when a person is already linked to a label."""


class LabelAlreadyExistsError(DatabaseError):
    """Exception when a label with the same unique value already exists."""


class LabelDoesNotExistError(DatabaseError):
    """Exception when the requested label does not exist."""


class VideoNotFoundError(DatabaseError):
    """Exception when the requested video does not exist."""


class NotAllScenesHaveATitleError(DatabaseError):
    """Exception when one or more scenes in a video have no title."""


class ImageAlreadyExistsError(DatabaseError):
    """Exception when an image with the same unique value already exists."""


class SceneAlreadyExistsError(DatabaseError):
    """Exception when a scene with the same unique value already exists."""


class VideoAlreadyExistsError(DatabaseError):
    """Exception when a video with the same unique value already exists."""


class ImageDoesNotExistError(DatabaseError):
    """Exception when the requested image does not exist."""


class ImageLabelLinkAlreadyExistsError(DatabaseError):
    """Exception when a image is already linked to a label."""


class CallbackAbortedError(DatabaseError):
    """Exception when a callback is False."""
