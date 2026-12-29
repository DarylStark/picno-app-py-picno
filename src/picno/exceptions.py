"""Module with exceptions."""


class PicnoError(Exception):
    """Base class for exceptions."""


class ExecutorError(PicnoError):
    """Errors for executors."""


class InvalidExecutorOptionsError(ExecutorError):
    """Error when options for a executor are invalid."""


class ProjectError(PicnoError):
    """Errors for the project itself."""


class ImageFileNotFoundError(ProjectError):
    """Error for when a given image is not found."""


class VideoFileNotFoundError(ProjectError):
    """Error for when a given image is not found."""


class FileNotInDataDirectoryError(ProjectError):
    """Error when a file is not in de data directory."""


class NotAvailableForManagedError(ProjectError):
    """Error when a task is performed that is not available for this project."""


class CliError(PicnoError):
    """Base class for CLI errors."""


class InvalidArgumentInputError(CliError):
    """Error for invalid input into the CLI arguments."""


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


class ResourceAlreadyExistsError(DatabaseError):
    """Exception when a generic resource is created that already exists."""


class ResourceNotFoundError(DatabaseError):
    """Exception when a generic resource is not found."""


class InvalidSortFieldForResourceError(DatabaseError):
    """Exception when a invalid sort field is given."""


class PersonAlreadyExistsError(DatabaseError):
    """Exception when a Person is created that already exists."""


class PersonDoesNotExistError(DatabaseError):
    """Exception when a person doesn't exists that is searched for."""


class PersonLabelLinkAlreadyExistsError(DatabaseError):
    """Exception when a person is already linked to a label."""


class LabelAlreadyExistsError(DatabaseError):
    """Exception when a Label is created that already exists."""


class LabelDoesNotExistError(DatabaseError):
    """Exception when a label doesn't exists that is searched for."""


class VideoNotFoundError(DatabaseError):
    """Exception when a video doesn't exists that is searched for."""


class NotAllScenesHaveATitleError(DatabaseError):
    """Exception when a video has scenes with no titles."""


class ImageAlreadyExistsError(DatabaseError):
    """Exception when a Image is created that already exists."""


class SceneAlreadyExistsError(DatabaseError):
    """Exception when a Image is created that already exists."""


class VideoAlreadyExistsError(DatabaseError):
    """Exception when a Image is created that already exists."""


class ImageDoesNotExistError(DatabaseError):
    """Exception when a image doesn't exists that is searched for."""


class ImageLabelLinkAlreadyExistsError(DatabaseError):
    """Exception when a image is already linked to a label."""


class CallbackAbortedError(DatabaseError):
    """Exception when a callback is False."""
