# Todo CLI

Personal command-line task manager implemented in Python 3.12 (standard library only at runtime; `pytest` for tests) with JSON persistence.

## Local Setup and Usage

Create and activate a virtual environment, then install the package in editable mode with test dependencies:

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

Run the test suite locally:

```bash
pytest
```

Run the CLI locally (uses `TODO_DATA_FILE`, defaulting to `data/tasks.json`):

```bash
python -m todo add "Study" --priority high --due 2026-12-20
python -m todo list
python -m todo edit 1 --title "Study HPI" --due none
python -m todo done 1
python -m todo list --status done --sort priority
python -m todo export out.json
python -m todo import out.json
python -m todo delete 1
```

## Deleting tasks

`delete <id>` permanently removes a task and prints `Task <id> deleted`.

```bash
python -m todo add "Temporary"
python -m todo delete 1
python -m todo list
```

Notes:

- Deleted IDs are never reused. The `next_id` counter does not go back, so after deleting task 2 of 2, the next `add` creates task 3.
- `delete 99` (an ID that does not exist) fails with `Error: task 99 not found` (exit code `1`).
- `delete 0` or a negative ID fails with `Error: invalid id` (exit code `1`).
- A non-numeric ID (e.g. `delete abc`) is an `argparse` usage error (exit code `2`).
- Deletion cannot be undone. Use `export` first if you want a backup.

## Docker Build, Run, and Test

Build the container image:

```bash
docker build -t todo-app .
```

Run the automated test suite inside Docker:

```bash
docker run --rm todo-app pytest
```

Run the CLI with a persistent named volume (`TODO_DATA_FILE=/data/tasks.json` is set in the image):

```bash
docker run --rm -v todo-data:/data todo-app python -m todo add "Study" --priority high --due 2026-12-20
docker run --rm -v todo-data:/data todo-app python -m todo delete 1
docker run --rm -v todo-data:/data todo-app python -m todo list
```

Import or export JSON files from the host directory by bind-mounting `${PWD}`:

```bash
docker run --rm -v todo-data:/data -v "${PWD}:/work" todo-app python -m todo export /work/out.json
docker run --rm -v todo-data:/data -v "${PWD}:/work" todo-app python -m todo import /work/in.json
```

## Exit Codes

- `0`: Success
- `1`: User/domain error (`ValidationError`, `TaskNotFoundError`, `ImportError_`, `ExportError`), printed to `stderr` as `Error: <message>`
- `2`: Usage error (`argparse` syntax/argument errors)
- `3`: Data file error (`DataFileError`: corrupt, unreadable, or unwritable), printed to `stderr` as `Error: <message>`
