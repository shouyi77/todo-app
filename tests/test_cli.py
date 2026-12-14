"""CLI and subprocess smoke tests for todo.cli and python -m todo."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from todo.cli import main


@pytest.fixture
def data_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "data" / "tasks.json"
    monkeypatch.setenv("TODO_DATA_FILE", str(path))
    return path


class TestCliCommands:
    def test_add_list_edit_done_flow(
        self, data_file: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["list"]) == 0
        assert capsys.readouterr().out.strip() == "No tasks found"
        assert not data_file.exists()

        assert main(["add", "  Study  ", "--description", "HPI", "--priority", "HIGH", "--due", "2026-12-20"]) == 0
        assert capsys.readouterr().out.strip() == "Created task 1"
        assert data_file.is_file()

        assert main(["list"]) == 0
        assert capsys.readouterr().out.strip() == "1 | pending | high | 2026-12-20 | Study"

        assert main(["edit", "1", "--title", "Study HPI", "--due", "NONE"]) == 0
        assert capsys.readouterr().out.strip() == "Task 1 updated"

        assert main(["done", "1"]) == 0
        assert capsys.readouterr().out.strip() == "Task 1 marked as done"

        assert main(["done", "1"]) == 0
        assert capsys.readouterr().out.strip() == "Task 1 marked as done"

        assert main(["list", "--status", "done"]) == 0
        assert capsys.readouterr().out.strip() == "1 | done | high | - | Study HPI"

    def test_list_filter_and_sort(
        self, data_file: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["add", "T1", "--priority", "low", "--due", "2026-12-25"]) == 0
        assert main(["add", "T2", "--priority", "high"]) == 0
        assert main(["add", "T3", "--priority", "medium", "--due", "2026-12-01"]) == 0
        capsys.readouterr()

        assert main(["list", "--sort", "priority"]) == 0
        lines = capsys.readouterr().out.strip().splitlines()
        assert [line.split(" | ")[0] for line in lines] == ["2", "3", "1"]

        assert main(["list", "--sort", "due"]) == 0
        lines = capsys.readouterr().out.strip().splitlines()
        assert [line.split(" | ")[0] for line in lines] == ["3", "1", "2"]

    def test_export_and_import_cli(
        self, tmp_path: Path, data_file: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["add", "One"]) == 0
        assert main(["add", "Two", "--priority", "high"]) == 0
        capsys.readouterr()

        out_path = tmp_path / "export.json"
        assert main(["export", str(out_path)]) == 0
        assert capsys.readouterr().out.strip() == "Exported 2 tasks"

        assert main(["import", str(out_path)]) == 0
        assert capsys.readouterr().out.strip() == "Imported 2 tasks"

        assert main(["list"]) == 0
        lines = capsys.readouterr().out.strip().splitlines()
        assert [line.split(" | ")[0] for line in lines] == ["1", "2", "3", "4"]

    def test_delete_persists_removal_and_keeps_next_id(
        self, data_file: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["add", "One"]) == 0
        assert main(["add", "Two"]) == 0
        capsys.readouterr()

        assert main(["delete", "2"]) == 0
        assert capsys.readouterr().out.strip() == "Task 2 deleted"

        payload = json.loads(data_file.read_text(encoding="utf-8"))
        assert [t["id"] for t in payload["tasks"]] == [1]
        assert payload["next_id"] == 3

        assert main(["add", "C"]) == 0
        assert capsys.readouterr().out.strip() == "Created task 3"

        assert main(["list"]) == 0
        lines = capsys.readouterr().out.strip().splitlines()
        assert lines == [
            "1 | pending | medium | - | One",
            "3 | pending | medium | - | C",
        ]

        assert main(["delete", "2"]) == 1
        assert capsys.readouterr().err.strip() == "Error: task 2 not found"

        assert main(["delete", "1"]) == 0
        assert main(["delete", "3"]) == 0
        capsys.readouterr()

        assert main(["list"]) == 0
        assert capsys.readouterr().out.strip() == "No tasks found"
        payload_after = json.loads(data_file.read_text(encoding="utf-8"))
        assert payload_after == {"next_id": 4, "tasks": []}

    @pytest.mark.parametrize(
        ("argv", "expected_err"),
        [
            (["add", ""], "Error: title is required"),
            (["add", "X", "--priority", "urgent"], "Error: invalid priority"),
            (["add", "X", "--due", "2026-02-30"], "Error: invalid due date"),
            (["edit", "1"], "Error: nothing to edit"),
            (["edit", "0", "--title", "X"], "Error: invalid id"),
            (["done", "-1"], "Error: invalid id"),
            (["done", "99"], "Error: task 99 not found"),
            (["delete", "0"], "Error: invalid id"),
            (["delete", "-1"], "Error: invalid id"),
            (["delete", "99"], "Error: task 99 not found"),
            (["list", "--status", "blocked"], "Error: invalid status"),
            (["import", "missing-file.json"], "Error: file not found"),
        ],
    )
    def test_exit_code_1_user_errors(
        self,
        data_file: Path,
        capsys: pytest.CaptureFixture[str],
        argv: list[str],
        expected_err: str,
    ) -> None:
        code = main(argv)
        captured = capsys.readouterr()
        assert code == 1
        assert captured.err.strip() == expected_err

    @pytest.mark.parametrize(
        "argv",
        [
            [],
            ["unknown"],
            ["done", "abc"],
            ["delete", "abc"],
            ["delete"],
            ["list", "--sort", "title"],
            ["add"],
        ],
    )
    def test_exit_code_2_usage_errors(
        self, data_file: Path, capsys: pytest.CaptureFixture[str], argv: list[str]
    ) -> None:
        code = main(argv)
        captured = capsys.readouterr()
        assert code == 2
        assert captured.err.strip() != ""

    def test_exit_code_3_on_corrupt_data_file(
        self, data_file: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        data_file.parent.mkdir(parents=True, exist_ok=True)
        data_file.write_text("{broken", encoding="utf-8")

        code = main(["list"])
        captured = capsys.readouterr()
        assert code == 3
        assert captured.err.strip() == "Error: data file is corrupt"
        assert data_file.read_text(encoding="utf-8") == "{broken"

    def test_subprocess_python_m_todo_smoke(self, tmp_path: Path) -> None:
        db = tmp_path / "smoke.json"
        env = os.environ.copy()
        env["TODO_DATA_FILE"] = str(db)

        res_add = subprocess.run(
            [sys.executable, "-m", "todo", "add", "Smoke"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res_add.returncode == 0
        assert res_add.stdout.strip() == "Created task 1"

        res_list = subprocess.run(
            [sys.executable, "-m", "todo", "list"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert res_list.returncode == 0
        assert res_list.stdout.strip() == "1 | pending | medium | - | Smoke"
        assert json.loads(db.read_text(encoding="utf-8"))["next_id"] == 2
