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
```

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
