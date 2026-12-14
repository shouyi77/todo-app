"""CLI composition root and argparse interface for Todo CLI."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
import os
import sys

from todo.errors import (
    DataFileError,
    ExportError,
    ImportError_,
    TaskNotFoundError,
    ValidationError,
)
from todo.service import TaskService, _UNSET
from todo.storage import JsonFileStorage

DEFAULT_DATA_FILE = "data/tasks.json"


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for all subcommands."""
    parser = argparse.ArgumentParser(prog="todo", description="Personal command-line Todo manager")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Create a new task")
    add_parser.add_argument("title", help="Task title")
    add_parser.add_argument("--description", default="", help="Optional description")
    add_parser.add_argument("--priority", default="medium", help="Priority: low, medium, high")
    add_parser.add_argument("--due", default=None, help="Due date in YYYY-MM-DD format")

    edit_parser = subparsers.add_parser("edit", help="Edit an existing task")
    edit_parser.add_argument("id", type=int, help="Task ID")
    edit_parser.add_argument("--title", default=argparse.SUPPRESS, help="New title")
    edit_parser.add_argument("--description", default=argparse.SUPPRESS, help="New description")
    edit_parser.add_argument("--priority", default=argparse.SUPPRESS, help="New priority")
    edit_parser.add_argument("--due", default=argparse.SUPPRESS, help="New due date or ''/'none'")

    done_parser = subparsers.add_parser("done", help="Mark a task as done")
    done_parser.add_argument("id", type=int, help="Task ID")

    delete_parser = subparsers.add_parser("delete", help="Delete an existing task")
    delete_parser.add_argument("id", type=int, help="Task ID")

    list_parser = subparsers.add_parser("list", help="List tasks")
    list_parser.add_argument("--status", default=None, help="Filter by status: pending, done")
    list_parser.add_argument("--priority", default=None, help="Filter by priority: low, medium, high")
    list_parser.add_argument(
        "--sort",
        default="id",
        choices=("id", "priority", "due"),
        help="Sort order: id, priority, due",
    )

    export_parser = subparsers.add_parser("export", help="Export tasks to a JSON file")
    export_parser.add_argument("path", help="Destination JSON file path")

    import_parser = subparsers.add_parser("import", help="Import tasks from a JSON file")
    import_parser.add_argument("path", help="Source JSON file path")

    return parser


def _dispatch(args: argparse.Namespace, service: TaskService) -> int:
    """Execute the parsed subcommand against TaskService and print output."""
    command = args.command
    if command == "add":
        task = service.add(
            args.title,
            description=args.description,
            priority=args.priority,
            due_date=args.due,
        )
        print(f"Created task {task.id}")
        return 0

    if command == "edit":
        task = service.edit(
            args.id,
            title=getattr(args, "title", _UNSET),
            description=getattr(args, "description", _UNSET),
            priority=getattr(args, "priority", _UNSET),
            due_date=getattr(args, "due", _UNSET),
        )
        print(f"Task {task.id} updated")
        return 0

    if command == "done":
        task = service.done(args.id)
        print(f"Task {task.id} marked as done")
        return 0

    if command == "delete":
        task = service.delete(args.id)
        print(f"Task {task.id} deleted")
        return 0

    if command == "list":
        tasks = service.list_tasks(
            status=args.status,
            priority=args.priority,
            sort_by=args.sort,
        )
        if not tasks:
            print("No tasks found")
            return 0
        for task in tasks:
            due = task.due_date if task.due_date is not None else "-"
            print(f"{task.id} | {task.status} | {task.priority} | {due} | {task.title}")
        return 0

    if command == "export":
        count = service.export_tasks(args.path)
        print(f"Exported {count} tasks")
        return 0

    if command == "import":
        count = service.import_tasks(args.path)
        print(f"Imported {count} tasks")
        return 0

    return 2


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning exit codes 0, 1, 2, or 3."""
    parser = build_parser()
    try:
        args = parser.parse_args(list(argv) if argv is not None else None)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2

    data_file = os.environ.get("TODO_DATA_FILE") or DEFAULT_DATA_FILE
    storage = JsonFileStorage(data_file)
    service = TaskService(storage)

    try:
        return _dispatch(args, service)
    except (ValidationError, TaskNotFoundError, ImportError_, ExportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except DataFileError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 3
