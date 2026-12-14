# Implementation Plan: Todo CLI

## 1. Architecture and responsibilities
Five modules under `src/todo/`, each with one responsibility (plus `__init__.py` and `__main__.py` for packaging and `python -m todo` execution).

| Module | Responsibility |
|---|---|
| `errors.py` | Defines the application exceptions: `ValidationError`, `TaskNotFoundError`, `DataFileError`, `ImportError_`, `ExportError`. |
| `models.py` | Defines `Task` and strict validation/normalization of task fields (`id`, `title`, `description`, `priority`, `due_date`, `status`). |
| `storage.py` | Defines `StoreData`, the `Storage` Protocol, and `JsonFileStorage(path)` to read/write the data file (`next_id` + `tasks`), create missing parent directories, and enforce data-file integrity and permissions. Knows nothing about the CLI or service operations. |
| `service.py` | Defines `TaskService(storage)` for task operations (`add`, `edit`, `done`, `list`/filter/sort, `export_tasks`, `import_tasks`, and v1.1 `delete`), enforcing validation precedence. Knows nothing about argparse, stdout/stderr formatting, or `JsonFileStorage`. |
| `cli.py` | Composition root and CLI interface: parses arguments (`argparse`), instantiates `JsonFileStorage` and `TaskService`, prints output/errors (`Error: ...`), and maps exceptions to exit codes (`1`, `2`, `3`). |

Packaging and entry point:
- `pyproject.toml` at the repository root configures the `src/` layout (`[tool.setuptools.packages.find]` `where = ["src"]`) and pytest (`[tool.pytest.ini_options]` `pythonpath = ["src"]`, `testpaths = ["tests"]`).
- `src/todo/__init__.py` marks the package; `src/todo/__main__.py` invokes `raise SystemExit(main())` so `python -m todo` works after `pip install -e .` (local) or `pip install .` (Docker).
- Tests live in `tests/`.

## 2. Interfaces and dependencies
Dependency direction (acyclic):
- `errors.py`: no internal dependencies.
- `models.py` -> `errors.py`.
- `storage.py` -> `models.py`, `errors.py`.
- `service.py` -> `storage.py` (`Storage` Protocol and `StoreData` abstraction only), `models.py`, `errors.py`.
- `cli.py` -> `service.py`, `storage.py` (`JsonFileStorage`), `errors.py`.
- `__main__.py` -> `cli.py`.
- Nothing depends on `cli.py` or `__main__.py`.

Interfaces and mappings:
- `Storage` (Protocol): `load() -> StoreData` and `save(data: StoreData) -> None`.
  `StoreData` holds `next_id: int` and `tasks: list[Task]`.
- `JsonFileStorage(path)`: implements `Storage`. Validates UTF-8/JSON, structure, `next_id >= 1` (excluding booleans), unique positive task IDs, `next_id > max(id)` when tasks exist, and read/write permissions. Raises `DataFileError` on corrupt or unreadable/unwritable data files (RF-19, RF-19a) without modifying existing files.
- `TaskService(storage)`: receives a `Storage` implementation in its constructor.
- `cli.main(argv=None)` is the only composition root where `JsonFileStorage` is created (reading `TODO_DATA_FILE`, default `data/tasks.json`) and injected into `TaskService`.
- Error mapping in `cli.py`:
  - `ValidationError`, `TaskNotFoundError`, `ImportError_`, `ExportError` -> exit 1 (`Error: <message>` on stderr).
  - `argparse` usage errors -> exit 2.
  - `DataFileError` -> exit 3 (`Error: <message>` on stderr).
- External dependencies: none at runtime (Python 3.12 standard library only); `pytest` for tests (and `setuptools` as PEP 517 build backend for `pyproject.toml`).

## 3. Principles and patterns

| Principle / pattern | Problem it solves | Participants | Benefit | Simpler alternative |
|---|---|---|---|---|
| SRP | Mixing parsing, rules and file access makes changes risky and tests hard | `cli`, `service`, `storage`, `models`, `errors` | A change in the file format only touches `storage` | One single file (works, but hard to test each part) |
| DIP (+ Repository-like storage) | The service tied to a JSON file cannot be tested without files | `TaskService` (high level), `Storage` (abstraction), `JsonFileStorage` (detail) | Service tests can use an in-memory fake storage | Service reading the file directly |
| Dependency injection (manual, no framework) | Hard-coded dependencies | `cli.main()` as composition root | Tests build the service with a fake | Global module-level variables |

Deliberately NOT used (too much complexity for ~300 lines):
- Strategy for sorting/filtering: a dictionary of sort keys (with `id` tie-breaker) is enough.
- Factory, Command, Observer or any DI framework.
- OCP/LSP/ISP are not applied as explicit patterns; there is only one storage implementation.

If the agent introduces any pattern from this list, it must be justified in the report as a deviation from this plan.

## 4. Ordered steps

| # | Step | Requirements | Verification |
|---|---|---|---|
| 0 | Project skeleton: `src/todo/__init__.py`, `src/todo/__main__.py`, `tests/`, `pyproject.toml`, `.gitignore`; install editable package (`pip install -e .`) | RF-none (setup) | `pytest` runs and reports 0 tests without errors; `python -m todo` resolves the `todo` package |
| 1 | `errors.py` and `models.py`: exception hierarchy, `Task`, strict date/title/description/priority/status/id validation | RF-04, RF-05, RF-05a, RF-06, RF-07, RF-12a, section 3 | Unit tests for `models.py` only (covering all valid/invalid field inputs in sections 3 and 5) |
| 2 | `storage.py`: `StoreData`, `Storage` Protocol, `JsonFileStorage` (load/save, missing file, corrupt JSON/structure/`next_id` consistency, permissions, creating parent directories) | RF-17, RF-18, RF-19, RF-19a, RF-20 | Unit tests for `storage.py` only using `tmp_path` |
| 3 | `service.py` core operations: `add`, `edit` (including clearing `due_date`), `done`, `list` (filters, sorting, `id` tie-breakers), validation precedence | RF-01, RF-08, RF-09, RF-10, RF-11, RF-12, RF-12a, RF-13, RF-14, RF-15, RF-16, validation precedence | Unit tests for `TaskService` only using an in-memory fake `Storage` |
| 4 | `service.py` import and export: `export_tasks` (overwrite existing file, write errors) and `import_tasks` (all-or-nothing validation, ignored/duplicate IDs, read/JSON/record errors) | RF-21, RF-21a, RF-22, RF-23, RF-24 | Unit tests for `TaskService` import/export using fake `Storage` and `tmp_path` files |
| 5 | `cli.py` and `__main__.py`: full v1.0 CLI (`add`, `edit`, `done`, `list`, `export`, `import`), `TODO_DATA_FILE`, stdout/stderr messages, exit codes `0`/`1`/`2`/`3` | RF-02, RF-03, plus CLI behavior for RF-01 to RF-24 | Automated CLI tests calling `main(argv)` plus `python -m todo` subprocess smoke check; then manual CLI acceptance checks **A-01 to A-11, A-13 to A-21** locally |
| 6 | `Dockerfile` and `README.md`: container build, run, test, and named-volume persistence configuration | Section 2 (Docker test command), A-12 | `docker build -t todo-app .`, `docker run --rm todo-app pytest`, **A-12** with `todo-data:/data`, and full v1.0 acceptance list (**A-01 to A-21**) run in Docker |
| 7 | v1.0.0 Release: `release/1.0.0` from `develop`, final verification, merge to `main` and `develop`, tag `v1.0.0` | All v1.0 (RF-01 to RF-24) | Full `pytest` suite and v1.0 acceptance checks **A-01 to A-21** pass in Docker |
| 8 | (v1.1) `delete <id>` in `feature/delete-task` from `develop`, then `release/1.1.0` -> `main` (`v1.1.0`) and `develop` | RF-25 | Unit and CLI tests for `delete`, full `pytest` regression run, and **A-22** (local and Docker) |

Each step is finished when its automated tests pass AND (once `cli.py` exists, from Step 5 onward) its corresponding CLI acceptance examples are verified by hand.

## 5. Testing strategy
- Unit tests (`pytest`): `models`, `storage` with `tmp_path` temporary files, `service` with an in-memory fake `Storage`.
- CLI tests (`pytest`): call `main(argv)` (and smoke-test `python -m todo`) checking stdout, stderr, and exit codes (`0`, `1`, `2`, `3`).
- Acceptance checks (independent of the unit/CLI test suite, performed only after `cli.py` is implemented):
  - **v1.0**: examples **A-01 to A-21** run manually, first locally and then in Docker, before releasing `v1.0.0`.
  - **v1.1**: example **A-22** (plus regression of v1.0 tests and checks) run after implementing `RF-25` on the v1.1 branch.
- Passing generated tests alone is not considered proof of correctness.

## 6. Docker configuration
- Base image: `python:3.12-slim`, `WORKDIR /app`.
- Install runtime package and test tool: copy `pyproject.toml`, `src/`, `tests/` and run `pip install --no-cache-dir . pytest`.
- Data location & volume: `RUN mkdir -p /data`, `ENV TODO_DATA_FILE=/data/tasks.json`, `VOLUME ["/data"]`.
- `CMD` vs `ENTRYPOINT`: Do NOT set `ENTRYPOINT ["python", "-m", "todo"]`, because `docker run --rm todo-app pytest` must execute `pytest` directly without `--entrypoint`. Use `CMD ["python", "-m", "todo", "--help"]`.
- Standard commands:
  - Build: `docker build -t todo-app .`
  - Test: `docker run --rm todo-app pytest`
  - Run CLI with persistent volume: `docker run --rm -v todo-data:/data todo-app python -m todo <command> ...`
  - Run `import`/`export` in Docker: mount the host directory containing the JSON file (e.g. `-v "${PWD}:/work"` and pass `/work/out.json`).

## 7. Git workflow (GitFlow)
- `main`: released versions only (`v1.0.0`, `v1.1.0`). `develop`: integration branch created from `main` at Step 0.
- Feature branches (all branched from `develop` and merged back into `develop` after tests pass and diff review):
  `feature/skeleton`, `feature/models`, `feature/storage`, `feature/service`, `feature/import-export`, `feature/cli`, `feature/docker`.
- v1.0.0 release sequence:
  1. Branch `release/1.0.0` from `develop` once all v1.0 features (`RF-01` to `RF-24`) are merged.
  2. Verify `pytest` and all v1.0 acceptance checks (`A-01` to `A-21`) in Docker (release-only fixes if needed; no new features).
  3. Merge `release/1.0.0` into `main` and create tag `v1.0.0` on `main`.
  4. Merge `release/1.0.0` back into `develop` and delete `release/1.0.0`.
- v1.1.0 sequence (only after `v1.0.0` is released and `release/1.0.0` is merged into `develop`):
  1. Branch `feature/delete-task` from `develop`, implement `RF-25`, verify `A-22` and regression tests, merge into `develop`.
  2. Branch `release/1.1.0` from `develop`, verify `pytest` and `A-01` to `A-22` in Docker.
  3. Merge `release/1.1.0` into `main`, tag `v1.1.0` on `main`, merge `release/1.1.0` back into `develop`, and delete `release/1.1.0`.
- Hotfix only if a real defect is found in a released version (`hotfix/*` branched from `main`, merged back into both `main` with a patch tag and `develop`).
- I review the diff of each feature before merging. Every manual change/check is recorded in `evidence/`.
