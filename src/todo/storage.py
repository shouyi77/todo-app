"""Storage protocol, StoreData snapshot, and JSON file persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import tempfile
from typing import Protocol

from todo.errors import DataFileError, ValidationError
from todo.models import Task


@dataclass
class StoreData:
    """In-memory snapshot of persisted task storage."""

    next_id: int = 1
    tasks: list[Task] = field(default_factory=list)


class Storage(Protocol):
    """Persistence abstraction for loading and saving task store snapshots."""

    def load(self) -> StoreData:
        """Load task store data from the backing store."""

    def save(self, data: StoreData) -> None:
        """Persist task store data to the backing store."""


def _is_valid_next_id(value: object) -> bool:
    """Return True if value is a non-boolean integer >= 1."""
    return not isinstance(value, bool) and isinstance(value, int) and value >= 1


class JsonFileStorage:
    """JSON file-backed implementation of the Storage protocol."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    @property
    def path(self) -> Path:
        """Return the configured data file path."""
        return self._path

    def load(self) -> StoreData:
        """Load and validate StoreData from JSON, or return empty StoreData if missing."""
        if self._path.is_dir():
            raise DataFileError("cannot read data file")

        try:
            raw_text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return StoreData(next_id=1, tasks=[])
        except UnicodeDecodeError as exc:
            raise DataFileError("data file is corrupt") from exc
        except OSError as exc:
            raise DataFileError("cannot read data file") from exc

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise DataFileError("data file is corrupt") from exc

        return self._parse_payload(payload)

    def save(self, data: StoreData) -> None:
        """Atomically persist StoreData to JSON, creating parent directories if needed."""
        if self._path.is_dir():
            raise DataFileError("cannot write data file")

        payload = {
            "next_id": data.next_id,
            "tasks": [task.to_dict() for task in data.tasks],
        }
        serialized = json.dumps(payload, indent=2) + "\n"

        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise DataFileError("cannot write data file") from exc

        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self._path.parent,
                prefix=".tasks.",
                suffix=".tmp",
                delete=False,
            ) as handle:
                tmp_path = Path(handle.name)
                handle.write(serialized)
            os.replace(tmp_path, self._path)
            tmp_path = None
        except OSError as exc:
            raise DataFileError("cannot write data file") from exc
        finally:
            if tmp_path is not None and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass

    @staticmethod
    def _parse_payload(payload: object) -> StoreData:
        if not isinstance(payload, dict):
            raise DataFileError("data file is corrupt")
        if "next_id" not in payload or "tasks" not in payload:
            raise DataFileError("data file is corrupt")

        next_id = payload["next_id"]
        raw_tasks = payload["tasks"]
        if not _is_valid_next_id(next_id) or not isinstance(raw_tasks, list):
            raise DataFileError("data file is corrupt")

        tasks: list[Task] = []
        seen_ids: set[int] = set()
        for raw_task in raw_tasks:
            try:
                task = Task.from_dict(raw_task)
            except ValidationError as exc:
                raise DataFileError("data file is corrupt") from exc
            if task.id in seen_ids:
                raise DataFileError("data file is corrupt")
            seen_ids.add(task.id)
            tasks.append(task)

        if tasks and next_id <= max(task.id for task in tasks):
            raise DataFileError("data file is corrupt")

        return StoreData(next_id=next_id, tasks=tasks)
