# Implementation Plan: Todo CLI

## 1. Architecture and responsibilities
Four modules under `src/todo/`, each with one responsibility.

| Module | Responsibility |
|---|---|
| `errors.py` | Defines the application errors: `ValidationError`, `TaskNotFoundError`, `DataFileError`, `ImportError_`. |
| `models.py` | Defines `Task` and the validation of its fields (title, description, priority, due date, status). |
| `storage.py` | Reads and writes the data file (`next_id` + tasks). Knows nothing about the CLI or business rules beyond file structure. |
| `service.py` | Task operations: add, edit, done, list/filter/sort, import, export. Knows nothing about argparse or printing. |
| `cli.py` | Parses arguments, calls the service, prints messages and maps errors to exit codes (1, 2, 3). |

Entry point: `python -m todo`. Tests in `tests/`.

## 2. Interfaces and dependencies
Dependency direction: `cli -> service -> storage interface`, and `service -> models`. Nothing depends on `cli`.

- `Storage` (Protocol): `load() -> StoreData` and `save(data: StoreData) -> None`.
  `StoreData` holds `next_id` and the list of tasks.
- `JsonFileStorage(path)`: implements `Storage`. Raises `DataFileError` if the file is corrupt (RF-19) and does not modify it.
- `TaskService(storage)`: receives the storage in its constructor.
- `cli.main()` is the only place where `JsonFileStorage` is created (reading `TODO_DATA_FILE`) and injected into `TaskService`.
- Error mapping in `cli.py`: `ValidationError`, `TaskNotFoundError`, `ImportError_` -> exit 1; argparse errors -> exit 2; `DataFileError` -> exit 3.
- External dependencies: none at runtime (standard library); `pytest` for tests.

## 3. Principles and patterns

| Principle / pattern | Problem it solves | Participants | Benefit | Simpler alternative |
|---|---|---|---|---|
| SRP | Mixing parsing, rules and file access makes changes risky and tests hard | `cli`, `service`, `storage`, `models` | A change in the file format only touches `storage` | One single file (works, but hard to test each part) |
| DIP (+ Repository-like storage) | The service tied to a JSON file cannot be tested without files | `TaskService` (high level), `Storage` (abstraction), `JsonFileStorage` (detail) | Service tests can use an in-memory fake storage | Service reading the file directly |
| Dependency injection (manual, no framework) | Hard-coded dependencies | `cli.main()` as composition root | Tests build the service with a fake | Global module-level variables |

Deliberately NOT used (too much complexity for ~300 lines):
- Strategy for sorting/filtering: a dictionary of sort keys is enough.
- Factory, Command, Observer or any DI framework.
- OCP/LSP/ISP are not applied as explicit patterns; there is only one storage implementation.

If the agent introduces any pattern from this list, it must be justified in the report as a deviation from this plan.

## 4. Ordered steps

| # | Step | Requirements | Verification |
|---|---|---|---|
| 0 | Project skeleton: folders, `pytest` configuration, `.gitignore` | RF-none (setup) | `pytest` runs and reports 0 tests without errors |
| 1 | `errors.py` and `models.py`: `Task` and field validation | RF-04, RF-05, RF-06, RF-07, section 3 | Unit tests for valid/invalid inputs of section 5; A-04, A-17, A-18 at model level |
| 2 | `JsonFileStorage`: load/save, missing file, corrupt file, creating directories | RF-17, RF-18, RF-19, RF-20 | Unit tests with temporary files; A-09, A-15, A-16 |
| 3 | `TaskService`: add, edit, done, get with `next_id` | RF-01, RF-08, RF-09, RF-10, RF-11, RF-12 | Unit tests with in-memory fake storage; A-06, A-07, A-13, A-14 |
| 4 | `TaskService`: list with filters and sorting | RF-13, RF-14, RF-15, RF-16 | Unit tests; A-05, A-08, A-19, A-20 |
| 5 | `cli.py`: commands `add`, `edit`, `done`, `list`, messages and exit codes | RF-02, RF-03, plus messages of RF-04 to RF-16 | CLI tests calling `main()`; acceptance examples A-01 to A-08, A-13 to A-20 run by hand |
| 6 | Export and import (all-or-nothing) | RF-21, RF-22, RF-23, RF-24 | Unit and CLI tests; A-10, A-11, A-21 |
| 7 | `Dockerfile` and `README` with build, run and test commands | Section 2 (test command), A-12 | `docker build`, `docker run --rm todo-app pytest`, and the persistence check with a named volume |
| 8 | Release: merge to `main`, tag `v1.0.0` | All v1.0 | Full acceptance list run in Docker |
| 9 | (v1.1) `delete <id>` in a new feature branch | RF-25 | A-22 plus a regression run of all tests |

Each step is finished when its tests pass AND its acceptance examples are checked by hand.

## 5. Testing strategy
- Unit tests (pytest): models, storage with temporary files, service with fake storage.
- CLI tests: call `main(argv)` and check output, stderr and exit code.
- Acceptance checks (mine, independent of the agent's tests): examples A-01 to A-22 run manually, first locally and then in Docker.
- Passing generated tests is not considered proof of correctness.

## 6. Git workflow
- `main`: released versions only. `develop`: integration branch.
- One `feature/*` branch per step or group of steps (e.g. `feature/models`, `feature/storage`, `feature/service`, `feature/cli`, `feature/import-export`, `feature/docker`).
- `release/1.0.0` from `develop`, then merge to `main` and `develop`, tag `v1.0.0`.
- v1.1: `feature/delete-task` from `develop`, release `1.1.0`.
- Hotfix only if a real defect is found in a released version.
- I review the diff of each feature before merging. Every manual change is recorded in `evidence/`.