"""Unit tests for todo.storage."""

import json
from pathlib import Path

import pytest

from todo.errors import DataFileError
from todo.models import Task
from todo.storage import JsonFileStorage, StoreData


class TestJsonFileStorageLoad:
    def test_missing_file_returns_empty_without_creating_file_or_parents(
        self, tmp_path: Path
    ) -> None:
        target = tmp_path / "missing" / "sub" / "tasks.json"
        storage = JsonFileStorage(target)

        data = storage.load()

        assert data == StoreData(next_id=1, tasks=[])
        assert not target.exists()
        assert not (tmp_path / "missing").exists()

    def test_loads_valid_store_data(self, tmp_path: Path) -> None:
        target = tmp_path / "tasks.json"
        payload = {
            "next_id": 3,
            "tasks": [
                {
                    "id": 1,
                    "title": "Study",
                    "description": "",
                    "priority": "high",
                    "due_date": "2026-12-20",
                    "status": "pending",
                },
                {
                    "id": 2,
                    "title": "Read",
                    "description": "Ch 1",
                    "priority": "medium",
                    "due_date": None,
                    "status": "done",
                },
            ],
        }
        target.write_text(json.dumps(payload), encoding="utf-8")

        data = JsonFileStorage(target).load()

        assert data.next_id == 3
        assert len(data.tasks) == 2
        assert data.tasks[0] == Task(
            id=1,
            title="Study",
            description="",
            priority="high",
            due_date="2026-12-20",
            status="pending",
        )
        assert data.tasks[1].status == "done"

    @pytest.mark.parametrize(
        "raw_bytes",
        [
            b"\xff\xfe\x00\x00",
            b"{broken",
            b"",
            b"[]",
            b"{}",
            b'{"next_id": 1}',
            b'{"tasks": []}',
            b'{"next_id": true, "tasks": []}',
            b'{"next_id": 0, "tasks": []}',
            b'{"next_id": "1", "tasks": []}',
            b'{"next_id": 1, "tasks": {}}',
            b'{"next_id": 2, "tasks": [123]}',
            b'{"next_id": 2, "tasks": [{"id": true, "title": "A"}]}',
            b'{"next_id": 2, "tasks": [{"id": 0, "title": "A"}]}',
            b'{"next_id": 2, "tasks": [{"id": 1, "title": ""}]}',
            b'{"next_id": 2, "tasks": [{"id": 1, "title": "A", "description": 123}]}',
            b'{"next_id": 2, "tasks": [{"id": 1, "title": "A"}, {"id": 1, "title": "B"}]}',
            b'{"next_id": 2, "tasks": [{"id": 2, "title": "A"}]}',
            b'{"next_id": 1, "tasks": [{"id": 1, "title": "A"}]}',
        ],
    )
    def test_corrupt_data_file_raises_and_does_not_modify_file(
        self, tmp_path: Path, raw_bytes: bytes
    ) -> None:
        target = tmp_path / "tasks.json"
        target.write_bytes(raw_bytes)

        with pytest.raises(DataFileError, match="^data file is corrupt$"):
            JsonFileStorage(target).load()

        assert target.read_bytes() == raw_bytes

    def test_load_directory_path_raises_cannot_read(self, tmp_path: Path) -> None:
        folder = tmp_path / "as_dir"
        folder.mkdir()

        with pytest.raises(DataFileError, match="^cannot read data file$"):
            JsonFileStorage(folder).load()

    def test_load_permission_error_raises_cannot_read(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "tasks.json"
        target.write_text('{"next_id": 1, "tasks": []}', encoding="utf-8")

        def fail_read(self: Path, *args: object, **kwargs: object) -> str:
            raise PermissionError("denied")

        monkeypatch.setattr(Path, "read_text", fail_read)

        with pytest.raises(DataFileError, match="^cannot read data file$"):
            JsonFileStorage(target).load()


class TestJsonFileStorageSave:
    def test_save_creates_parent_directories_and_roundtrips(self, tmp_path: Path) -> None:
        target = tmp_path / "new" / "sub" / "tasks.json"
        storage = JsonFileStorage(target)
        store = StoreData(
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

        storage.save(store)

        assert target.is_file()
        loaded = storage.load()
        assert loaded == store

    def test_save_to_directory_raises_cannot_write(self, tmp_path: Path) -> None:
        folder = tmp_path / "dir_target"
        folder.mkdir()

        with pytest.raises(DataFileError, match="^cannot write data file$"):
            JsonFileStorage(folder).save(StoreData())

    def test_save_when_parent_is_file_raises_cannot_write(self, tmp_path: Path) -> None:
        blocking_file = tmp_path / "not_a_dir"
        blocking_file.write_text("x", encoding="utf-8")

        with pytest.raises(DataFileError, match="^cannot write data file$"):
            JsonFileStorage(blocking_file / "tasks.json").save(StoreData())

    def test_save_failure_leaves_existing_file_unmodified(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        target = tmp_path / "tasks.json"
        original = '{"next_id": 1, "tasks": []}\n'
        target.write_text(original, encoding="utf-8")

        def fail_replace(src: object, dst: object) -> None:
            raise PermissionError("read-only")

        monkeypatch.setattr("todo.storage.os.replace", fail_replace)

        with pytest.raises(DataFileError, match="^cannot write data file$"):
            JsonFileStorage(target).save(StoreData(next_id=2, tasks=[Task(id=1, title="New")]))

        assert target.read_text(encoding="utf-8") == original
        leftover_tmps = list(tmp_path.glob(".tasks.*.tmp"))
        assert leftover_tmps == []
