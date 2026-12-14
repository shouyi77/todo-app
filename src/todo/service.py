"""Application service layer for task operations."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
import json
from pathlib import Path

from todo.errors import ExportError, ImportError_, TaskNotFoundError, ValidationError
from todo.models import (
    Task,
    validate_description,
    validate_due_date,
    validate_id,
    validate_priority,
    validate_status,
    validate_title,
)
from todo.storage import Storage, StoreData

_UNSET = object()

_PRIORITY_RANK: dict[str, int] = {"high": 0, "medium": 1, "low": 2}
_SORT_KEYS: dict[str, Callable[[Task], tuple[object, ...]]] = {
    "id": lambda task: (task.id,),
    "priority": lambda task: (_PRIORITY_RANK[task.priority], task.id),
    "due": lambda task: (task.due_date is None, task.due_date or "", task.id),
}


def _find_task(store: StoreData, task_id: int) -> Task:
    """Return task matching task_id or raise TaskNotFoundError."""
    for task in store.tasks:
        if task.id == task_id:
            return task
    raise TaskNotFoundError(f"task {task_id} not found")


class TaskService:
    """Orchestrates task management operations against an abstract Storage."""

    def __init__(self, storage: Storage) -> None:
        self._storage = storage

    def add(
        self,
        title: str,
        *,
        description: str = "",
        priority: str = "medium",
        due_date: str | None = None,
    ) -> Task:
        """Create and persist a new pending task with the next available ID."""
        clean_title = validate_title(title)
        clean_description = validate_description(description)
        clean_priority = validate_priority(priority)
        clean_due_date = validate_due_date(due_date)

        store = self._storage.load()
        task = Task(
            id=store.next_id,
            title=clean_title,
            description=clean_description,
            priority=clean_priority,
            due_date=clean_due_date,
            status="pending",
        )
        store.tasks.append(task)
        store.next_id += 1
        self._storage.save(store)
        return task

    def edit(
        self,
        task_id: int,
        *,
        title: object = _UNSET,
        description: object = _UNSET,
        priority: object = _UNSET,
        due_date: object = _UNSET,
    ) -> Task:
        """Update selected fields on an existing task and persist changes."""
        valid_id = validate_id(task_id)
        if (
            title is _UNSET
            and description is _UNSET
            and priority is _UNSET
            and due_date is _UNSET
        ):
            raise ValidationError("nothing to edit")

        new_title = validate_title(title) if title is not _UNSET else _UNSET
        new_description = (
            validate_description(description) if description is not _UNSET else _UNSET
        )
        new_priority = validate_priority(priority) if priority is not _UNSET else _UNSET
        new_due_date = (
            validate_due_date(due_date, allow_clear=True)
            if due_date is not _UNSET
            else _UNSET
        )

        store = self._storage.load()
        task = _find_task(store, valid_id)

        if new_title is not _UNSET:
            task.title = new_title  # type: ignore[assignment]
        if new_description is not _UNSET:
            task.description = new_description  # type: ignore[assignment]
        if new_priority is not _UNSET:
            task.priority = new_priority  # type: ignore[assignment]
        if new_due_date is not _UNSET:
            task.due_date = new_due_date  # type: ignore[assignment]

        self._storage.save(store)
        return task

    def done(self, task_id: int) -> Task:
        """Mark an existing task as done (idempotent if already done)."""
        valid_id = validate_id(task_id)
        store = self._storage.load()
        task = _find_task(store, valid_id)

        if task.status != "done":
            task.status = "done"
            self._storage.save(store)
        return task

    def delete(self, task_id: int) -> Task:
        """Remove an existing task without decrementing next_id."""
        valid_id = validate_id(task_id)
        store = self._storage.load()
        task = _find_task(store, valid_id)
        store.tasks.remove(task)
        self._storage.save(store)
        return task

    def list_tasks(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        sort_by: str = "id",
    ) -> list[Task]:
        """Return tasks filtered by optional status/priority and sorted by sort_by."""
        clean_status = validate_status(status) if status is not None else None
        clean_priority = validate_priority(priority) if priority is not None else None
        if sort_by not in _SORT_KEYS:
            raise ValidationError("invalid sort")

        store = self._storage.load()
        filtered = [
            task
            for task in store.tasks
            if (clean_status is None or task.status == clean_status)
            and (clean_priority is None or task.priority == clean_priority)
        ]
        return sorted(filtered, key=_SORT_KEYS[sort_by])

    def export_tasks(self, path: str | Path) -> int:
        """Export all tasks ordered by ID to a JSON file and return the count."""
        store = self._storage.load()
        ordered = sorted(store.tasks, key=lambda task: task.id)
        payload = [task.to_dict() for task in ordered]
        serialized = json.dumps(payload, indent=2) + "\n"

        target = Path(path)
        if target.is_dir():
            raise ExportError("cannot write export file")
        try:
            target.write_text(serialized, encoding="utf-8")
        except OSError as exc:
            raise ExportError("cannot write export file") from exc
        return len(ordered)

    def import_tasks(self, path: str | Path) -> int:
        """Validate and import all tasks from a JSON list file (all-or-nothing)."""
        source = Path(path)
        if source.is_dir():
            raise ImportError_("cannot read import file")

        try:
            raw_text = source.read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise ImportError_("file not found") from exc
        except UnicodeDecodeError as exc:
            raise ImportError_("invalid JSON file") from exc
        except OSError as exc:
            raise ImportError_("cannot read import file") from exc

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise ImportError_("invalid JSON file") from exc

        if not isinstance(payload, list):
            raise ImportError_("invalid JSON file")

        templates: list[Task] = []
        for index, raw_record in enumerate(payload, start=1):
            if not isinstance(raw_record, dict):
                raise ImportError_(f"invalid record {index}: expected object")
            try:
                templates.append(Task.from_dict(raw_record, assign_id=1))
            except ValidationError as exc:
                raise ImportError_(f"invalid record {index}: {exc}") from exc

        store = self._storage.load()
        if not templates:
            return 0

        for template in templates:
            imported_task = replace(template, id=store.next_id)
            store.tasks.append(imported_task)
            store.next_id += 1
        self._storage.save(store)
        return len(templates)
