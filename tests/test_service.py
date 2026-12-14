"""Unit tests for TaskService core operations using an in-memory fake Storage."""

from dataclasses import replace

import pytest

from todo.errors import DataFileError, TaskNotFoundError, ValidationError
from todo.models import Task
from todo.service import TaskService
from todo.storage import StoreData


class FakeStorage:
    """In-memory Storage double that tracks load/save calls without disk I/O."""

    def __init__(self, initial: StoreData | None = None, *, load_error: Exception | None = None) -> None:
        self._data = initial if initial is not None else StoreData()
        self.load_calls = 0
        self.save_calls = 0
        self._load_error = load_error

    def load(self) -> StoreData:
        self.load_calls += 1
        if self._load_error is not None:
            raise self._load_error
        return StoreData(
            next_id=self._data.next_id,
            tasks=[replace(t) for t in self._data.tasks],
        )

    def save(self, data: StoreData) -> None:
        self.save_calls += 1
        self._data = StoreData(
            next_id=data.next_id,
            tasks=[replace(t) for t in data.tasks],
        )


class TestTaskServiceAdd:
    def test_add_assigns_incrementing_ids_and_persists(self) -> None:
        storage = FakeStorage()
        service = TaskService(storage)

        t1 = service.add("  Study  ", priority="HIGH", due_date="2026-12-20")
        t2 = service.add("Read", description="Chapter 1")

        assert t1 == Task(
            id=1,
            title="Study",
            description="",
            priority="high",
            due_date="2026-12-20",
            status="pending",
        )
        assert t2.id == 2
        assert storage.save_calls == 2
        assert storage.load().next_id == 3

    def test_add_validation_runs_before_storage_load_and_in_field_order(self) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        service = TaskService(storage)

        with pytest.raises(ValidationError, match="^title is required$"):
            service.add("", description="x" * 501, priority="bad", due_date="bad")
        with pytest.raises(ValidationError, match="^description too long$"):
            service.add("Ok", description="x" * 501, priority="bad", due_date="bad")
        with pytest.raises(ValidationError, match="^invalid priority$"):
            service.add("Ok", description="ok", priority="bad", due_date="bad")
        with pytest.raises(ValidationError, match="^invalid due date$"):
            service.add("Ok", description="ok", priority="low", due_date="bad")

        assert storage.load_calls == 0
        assert storage.save_calls == 0


class TestTaskServiceEdit:
    def test_edit_updates_only_provided_fields_and_clears_description_or_due(self) -> None:
        storage = FakeStorage(
            StoreData(
                next_id=2,
                tasks=[
                    Task(
                        id=1,
                        title="Study",
                        description="Notes",
                        priority="high",
                        due_date="2026-12-20",
                        status="pending",
                    )
                ],
            )
        )
        service = TaskService(storage)

        updated = service.edit(1, title="  Study HPI  ")
        assert updated.title == "Study HPI"
        assert updated.description == "Notes"
        assert updated.priority == "high"
        assert updated.due_date == "2026-12-20"

        cleared = service.edit(1, description="", due_date="NONE")
        assert cleared.description == ""
        assert cleared.due_date is None

        service.edit(1, due_date="2026-12-25")
        cleared_empty = service.edit(1, due_date="")
        assert cleared_empty.due_date is None

    def test_edit_validation_precedence(self) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        service = TaskService(storage)

        with pytest.raises(ValidationError, match="^invalid id$"):
            service.edit(0)
        with pytest.raises(ValidationError, match="^nothing to edit$"):
            service.edit(1)
        with pytest.raises(ValidationError, match="^title is required$"):
            service.edit(1, title="   ", priority="bad")
        with pytest.raises(ValidationError, match="^invalid priority$"):
            service.edit(1, priority="urgent", due_date="bad")

        assert storage.load_calls == 0

    def test_edit_missing_task_raises_not_found(self) -> None:
        storage = FakeStorage()
        service = TaskService(storage)

        with pytest.raises(TaskNotFoundError, match="^task 99 not found$"):
            service.edit(99, title="New")
        assert storage.save_calls == 0


class TestTaskServiceDone:
    def test_done_marks_pending_task_and_is_idempotent(self) -> None:
        storage = FakeStorage(StoreData(next_id=2, tasks=[Task(id=1, title="Study")]))
        service = TaskService(storage)

        first = service.done(1)
        assert first.status == "done"
        assert storage.save_calls == 1

        second = service.done(1)
        assert second.status == "done"
        assert storage.save_calls == 1

    def test_done_invalid_id_runs_before_load_and_missing_raises_not_found(self) -> None:
        failing_storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        with pytest.raises(ValidationError, match="^invalid id$"):
            TaskService(failing_storage).done(-1)
        assert failing_storage.load_calls == 0

        empty_storage = FakeStorage()
        with pytest.raises(TaskNotFoundError, match="^task 99 not found$"):
            TaskService(empty_storage).done(99)


class TestTaskServiceDelete:
    def test_delete_removes_task_and_preserves_next_id(self) -> None:
        storage = FakeStorage(
            StoreData(
                next_id=3,
                tasks=[
                    Task(id=1, title="One"),
                    Task(id=2, title="Two"),
                ],
            )
        )
        service = TaskService(storage)

        deleted = service.delete(2)
        assert deleted.id == 2
        assert storage.save_calls == 1

        persisted = storage.load()
        assert [t.id for t in persisted.tasks] == [1]
        assert persisted.next_id == 3

        created = service.add("C")
        assert created.id == 3
        assert storage.load().next_id == 4

    def test_delete_invalid_id_runs_before_load_and_missing_raises_not_found(self) -> None:
        failing_storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        failing_service = TaskService(failing_storage)
        with pytest.raises(ValidationError, match="^invalid id$"):
            failing_service.delete(0)
        with pytest.raises(ValidationError, match="^invalid id$"):
            failing_service.delete(-1)
        assert failing_storage.load_calls == 0
        assert failing_storage.save_calls == 0

        storage = FakeStorage(StoreData(next_id=2, tasks=[Task(id=1, title="One")]))
        service = TaskService(storage)
        with pytest.raises(TaskNotFoundError, match="^task 99 not found$"):
            service.delete(99)
        assert storage.save_calls == 0

        service.delete(1)
        assert storage.save_calls == 1
        with pytest.raises(TaskNotFoundError, match="^task 1 not found$"):
            service.delete(1)
        assert storage.save_calls == 1


class TestTaskServiceList:
    def test_list_filters_and_sorting_with_id_tie_breakers(self) -> None:
        storage = FakeStorage(
            StoreData(
                next_id=5,
                tasks=[
                    Task(id=4, title="T4", priority="high", due_date=None, status="done"),
                    Task(id=1, title="T1", priority="low", due_date="2026-12-25", status="pending"),
                    Task(id=2, title="T2", priority="high", due_date=None, status="pending"),
                    Task(id=3, title="T3", priority="medium", due_date="2026-12-01", status="pending"),
                ],
            )
        )
        service = TaskService(storage)

        assert [t.id for t in service.list_tasks()] == [1, 2, 3, 4]
        assert [t.id for t in service.list_tasks(sort_by="priority")] == [2, 4, 3, 1]
        assert [t.id for t in service.list_tasks(sort_by="due")] == [3, 1, 2, 4]
        assert [
            t.id for t in service.list_tasks(status="pending", priority="HIGH")
        ] == [2]
        assert storage.save_calls == 0

    def test_list_validation_runs_before_load_in_order(self) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        service = TaskService(storage)

        with pytest.raises(ValidationError, match="^invalid status$"):
            service.list_tasks(status="blocked", priority="bad")
        with pytest.raises(ValidationError, match="^invalid priority$"):
            service.list_tasks(status="pending", priority="bad")
        assert storage.load_calls == 0
