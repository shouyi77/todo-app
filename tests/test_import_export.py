"""Unit tests for TaskService export_tasks and import_tasks."""

from dataclasses import replace
import json
from pathlib import Path

import pytest

from todo.errors import DataFileError, ExportError, ImportError_
from todo.models import Task
from todo.service import TaskService
from todo.storage import StoreData


class FakeStorage:
    """In-memory Storage double for import/export tests."""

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


class TestTaskServiceExport:
    def test_export_writes_tasks_ordered_by_id_and_overwrites(self, tmp_path: Path) -> None:
        storage = FakeStorage(
            StoreData(
                next_id=4,
                tasks=[
                    Task(id=3, title="Third", priority="low"),
                    Task(id=1, title="First", priority="high", due_date="2026-12-20"),
                ],
            )
        )
        out_file = tmp_path / "out.json"
        out_file.write_text('{"stale": true}', encoding="utf-8")

        count = TaskService(storage).export_tasks(out_file)

        assert count == 2
        assert storage.save_calls == 0
        exported = json.loads(out_file.read_text(encoding="utf-8"))
        assert [item["id"] for item in exported] == [1, 3]
        assert exported[0]["title"] == "First"

    def test_export_empty_store_writes_empty_list(self, tmp_path: Path) -> None:
        storage = FakeStorage()
        out_file = tmp_path / "empty.json"

        count = TaskService(storage).export_tasks(out_file)

        assert count == 0
        assert json.loads(out_file.read_text(encoding="utf-8")) == []

    def test_export_fails_when_parent_missing_or_path_is_directory(self, tmp_path: Path) -> None:
        storage = FakeStorage()
        service = TaskService(storage)

        with pytest.raises(ExportError, match="^cannot write export file$"):
            service.export_tasks(tmp_path / "missing_dir" / "out.json")

        folder = tmp_path / "dir_target"
        folder.mkdir()
        with pytest.raises(ExportError, match="^cannot write export file$"):
            service.export_tasks(folder)

    def test_export_propagates_data_file_error_before_write(self, tmp_path: Path) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))

        with pytest.raises(DataFileError, match="^data file is corrupt$"):
            TaskService(storage).export_tasks(tmp_path / "missing" / "out.json")


class TestTaskServiceImport:
    def test_import_appends_tasks_with_new_ids_ignoring_source_ids_and_extras(
        self, tmp_path: Path
    ) -> None:
        storage = FakeStorage(
            StoreData(
                next_id=3,
                tasks=[Task(id=1, title="One"), Task(id=2, title="Two")],
            )
        )
        in_file = tmp_path / "in.json"
        in_file.write_text(
            json.dumps(
                [
                    {"id": 1, "title": "  Three  ", "priority": "HIGH", "extra": 42},
                    {"id": "ignored", "title": "Four", "status": "done"},
                ]
            ),
            encoding="utf-8",
        )

        count = TaskService(storage).import_tasks(in_file)

        assert count == 2
        stored = storage.load()
        assert stored.next_id == 5
        assert [t.id for t in stored.tasks] == [1, 2, 3, 4]
        assert stored.tasks[2].title == "Three"
        assert stored.tasks[2].priority == "high"
        assert stored.tasks[3].status == "done"

    def test_import_empty_list_returns_zero_without_saving(self, tmp_path: Path) -> None:
        storage = FakeStorage()
        in_file = tmp_path / "empty.json"
        in_file.write_text("[]", encoding="utf-8")

        count = TaskService(storage).import_tasks(in_file)

        assert count == 0
        assert storage.save_calls == 0

    def test_import_missing_and_unreadable_files(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        service = TaskService(storage)

        with pytest.raises(ImportError_, match="^file not found$"):
            service.import_tasks(tmp_path / "does_not_exist.json")

        folder = tmp_path / "dir_src"
        folder.mkdir()
        with pytest.raises(ImportError_, match="^cannot read import file$"):
            service.import_tasks(folder)

        blocked = tmp_path / "blocked.json"
        blocked.write_text("[]", encoding="utf-8")

        def fail_read(self: Path, *args: object, **kwargs: object) -> str:
            raise PermissionError("denied")

        monkeypatch.setattr(Path, "read_text", fail_read)
        with pytest.raises(ImportError_, match="^cannot read import file$"):
            service.import_tasks(blocked)

        assert storage.load_calls == 0

    @pytest.mark.parametrize("raw_bytes", [b"\xff\xfe", b"{not json", b"{}", b"123"])
    def test_import_invalid_json_or_non_list(self, tmp_path: Path, raw_bytes: bytes) -> None:
        storage = FakeStorage(load_error=DataFileError("data file is corrupt"))
        in_file = tmp_path / "bad.json"
        in_file.write_bytes(raw_bytes)

        with pytest.raises(ImportError_, match="^invalid JSON file$"):
            TaskService(storage).import_tasks(in_file)
        assert storage.load_calls == 0

    @pytest.mark.parametrize(
        ("records", "expected_msg"),
        [
            ([123], "invalid record 1: expected object"),
            ([{"title": "Ok"}, {"priority": "high"}], "invalid record 2: title is required"),
            (
                [{"title": "Ok"}, {"title": "Bad", "description": 123, "priority": "bad"}],
                "invalid record 2: invalid description",
            ),
            (
                [{"title": "Ok", "priority": "urgent", "due_date": "bad"}],
                "invalid record 1: invalid priority",
            ),
            (
                [{"title": "Ok", "due_date": "2026-02-30", "status": "bad"}],
                "invalid record 1: invalid due date",
            ),
            (
                [{"title": "Ok", "status": "blocked"}],
                "invalid record 1: invalid status",
            ),
        ],
    )
    def test_import_all_or_nothing_record_errors(
        self, tmp_path: Path, records: list[object], expected_msg: str
    ) -> None:
        storage = FakeStorage(StoreData(next_id=2, tasks=[Task(id=1, title="Existing")]))
        in_file = tmp_path / "invalid_records.json"
        in_file.write_text(json.dumps(records), encoding="utf-8")

        with pytest.raises(ImportError_, match=f"^{expected_msg}$"):
            TaskService(storage).import_tasks(in_file)

        assert storage.save_calls == 0
        assert storage.load().next_id == 2
        assert len(storage.load().tasks) == 1
