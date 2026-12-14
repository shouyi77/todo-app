"""Application exception hierarchy for Todo CLI."""


class TodoError(Exception):
    """Base exception for all Todo application errors."""


class ValidationError(TodoError):
    """Raised when user input or task field values fail validation (exit 1)."""


class TaskNotFoundError(TodoError):
    """Raised when a referenced task ID does not exist (exit 1)."""


class ImportError_(TodoError):
    """Raised when importing tasks from an external file fails (exit 1)."""


class ExportError(TodoError):
    """Raised when exporting tasks to an external file fails (exit 1)."""


class DataFileError(TodoError):
    """Raised when the persistent data file is corrupt or inaccessible (exit 3)."""
