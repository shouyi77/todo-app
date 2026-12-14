"""Task model and strict field validation/normalization."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

from todo.errors import ValidationError

VALID_PRIORITIES: tuple[str, ...] = ("low", "medium", "high")
VALID_STATUSES: tuple[str, ...] = ("pending", "done")
MAX_TITLE_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 500
_DUE_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)


def validate_id(value: object) -> int:
    """Validate that a task ID is a positive non-boolean integer (>= 1)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValidationError("invalid id")
    return value


def validate_title(value: object) -> str:
    """Validate and trim a task title (1-100 characters after trimming)."""
    if value is None:
        raise ValidationError("title is required")
    if not isinstance(value, str):
        raise ValidationError("invalid title")
    trimmed = value.strip()
    if not trimmed:
        raise ValidationError("title is required")
    if len(trimmed) > MAX_TITLE_LENGTH:
        raise ValidationError("title too long")
    return trimmed


def validate_description(value: object) -> str:
    """Validate a task description (string, max 500 characters)."""
    if not isinstance(value, str):
        raise ValidationError("invalid description")
    if len(value) > MAX_DESCRIPTION_LENGTH:
        raise ValidationError("description too long")
    return value


def validate_priority(value: object) -> str:
    """Validate and normalize a task priority to lowercase (low|medium|high)."""
    if not isinstance(value, str):
        raise ValidationError("invalid priority")
    normalized = value.lower()
    if normalized not in VALID_PRIORITIES:
        raise ValidationError("invalid priority")
    return normalized


def validate_due_date(value: object, *, allow_clear: bool = False) -> str | None:
    """Validate a due date as strict YYYY-MM-DD calendar date or None.

    When allow_clear is True (used by edit), '' and 'none' (case-insensitive)
    clear the due date to None.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError("invalid due date")
    if allow_clear and (value == "" or value.lower() == "none"):
        return None
    if not _DUE_DATE_PATTERN.fullmatch(value):
        raise ValidationError("invalid due date")
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError("invalid due date") from exc
    return value


def validate_status(value: object) -> str:
    """Validate a task status (pending|done)."""
    if not isinstance(value, str) or value not in VALID_STATUSES:
        raise ValidationError("invalid status")
    return value


@dataclass
class Task:
    """Represents a personal task with validated and normalized fields."""

    id: int
    title: str
    description: str = ""
    priority: str = "medium"
    due_date: str | None = None
    status: str = "pending"

    def __post_init__(self) -> None:
        self.id = validate_id(self.id)
        self.title = validate_title(self.title)
        self.description = validate_description(self.description)
        self.priority = validate_priority(self.priority)
        self.due_date = validate_due_date(self.due_date)
        self.status = validate_status(self.status)

    def to_dict(self) -> dict[str, object]:
        """Serialize the task into a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "due_date": self.due_date,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, raw: object, *, assign_id: int | None = None) -> Task:
        """Build a validated Task from a mapping, optionally overriding the ID."""
        if not isinstance(raw, dict):
            raise ValidationError("expected object")

        title = validate_title(raw.get("title"))
        description = validate_description(raw["description"] if "description" in raw else "")
        priority = validate_priority(raw["priority"] if "priority" in raw else "medium")
        due_date = validate_due_date(raw["due_date"] if "due_date" in raw else None)
        status = validate_status(raw["status"] if "status" in raw else "pending")
        task_id = validate_id(assign_id if assign_id is not None else raw.get("id"))

        return cls(
            id=task_id,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            status=status,
        )
