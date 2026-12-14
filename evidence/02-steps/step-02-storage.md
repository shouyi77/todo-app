# Step 2 Evidence: `storage.py` (`feature/storage`)

## Context & Inputs
- Base branch: `develop` (post-`feature/models` merge)
- Working branch: `feature/storage`
- Requirements covered in Step 2 (`implementation-plan.md` Section 4):
  - `RF-17`, `RF-18`, `RF-19`, `RF-19a`, `RF-20`

## Implemented Module
- `src/todo/storage.py` (depends only on `todo.errors`, `todo.models`, and stdlib):
  - `StoreData(next_id=1, tasks=[])`
  - `Storage` `Protocol` (`load() -> StoreData`, `save(data: StoreData) -> None`)
  - `JsonFileStorage(path)`:
    - Missing file on `load()` returns `StoreData(next_id=1, tasks=[])` without creating the file or parent directories (`RF-18`).
    - Validates UTF-8, JSON syntax, top-level dict with `next_id` and `tasks`, non-boolean `next_id >= 1`, `tasks` list, valid `Task` records, unique IDs, and `next_id > max(task.id)` when tasks exist (`RF-19`). Raises `DataFileError("data file is corrupt")` without modifying existing file.
    - Directory paths or OS read failures raise `DataFileError("cannot read data file")` (`RF-19a`).
    - `save()` creates missing parent directories (`RF-20`) and writes via a temporary sibling file + `os.replace`, cleaning up on failure and raising `DataFileError("cannot write data file")` without corrupting existing contents (`RF-19a`).

## Verification Artifacts
- Test run: `.\.venv\Scripts\pytest.exe -v` -> **`129 passed in 0.47s`** (102 existing + 27 new tests in `tests/test_storage.py`).
- Full verbatim output: `evidence/02-steps/step-02-pytest.txt`
- Code diff (`develop` vs `src/` and `tests/`): `evidence/02-steps/step-02-diff.patch`

## Demonstrated Limitations & Remaining Uncertainties
1. **Simulated permission errors on Windows**: Windows does not enforce POSIX `chmod(0o000)` read restrictions for the owning user, so `test_load_permission_error_raises_cannot_read` and `test_save_failure_leaves_existing_file_unmodified` simulate `PermissionError` via `monkeypatch`, supplemented by real filesystem errors (directory as file path, file blocking parent directory). Real POSIX `chmod` behavior remains unverified until Linux/Docker execution.
2. **No integration with `TaskService` or `cli.py` yet**: Exit code `3` mapping and read-only CLI commands not creating missing files (`A-15`, `A-16`, `A-09`) remain to be verified in Steps 3–5.
