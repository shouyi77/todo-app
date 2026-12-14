# Step 4 Evidence: `service.py` Import & Export (`feature/import-export`)

## Context & Inputs
- Base branch: `develop` (post-`feature/service` merge)
- Working branch: `feature/import-export`
- Requirements covered in Step 4 (`implementation-plan.md` Section 4):
  - `RF-21`, `RF-21a`, `RF-22`, `RF-23`, `RF-24`

## Implemented Methods in `src/todo/service.py`
- `export_tasks(path)`:
  - Loads store via `self._storage.load()`, sorts tasks by ascending `id`, writes a JSON list of task dicts (`Task.to_dict()`) directly to `path` (overwriting existing files, NOT creating missing parent directories per `RF-21a`), and raises `ExportError("cannot write export file")` on directory/OS errors.
- `import_tasks(path)`:
  - Validates source file existence, readability, UTF-8/JSON list syntax, and all records (`1`-based index, checking `title` -> `description` -> `priority` -> `due_date` -> `status`) **before** calling `self._storage.load()`, raising `ImportError_` on any failure without modifying storage (`RF-23`).
  - Ignores source `id` and unknown extra fields, assigns sequential `next_id` values starting from `store.next_id`, saves once if non-empty, and returns the imported count (`RF-22`, `RF-24`).

## Verification Artifacts
- Test run: `.\.venv\Scripts\pytest.exe -v` -> **`155 passed in 0.53s`** (138 existing + 17 new tests in `tests/test_import_export.py` using `FakeStorage` + `tmp_path`).
- Full verbatim output: `evidence/02-steps/step-04-pytest.txt`
- Code diff (`develop` vs `src/` and `tests/`): `evidence/02-steps/step-04-diff.patch`

## Demonstrated Limitations & Remaining Uncertainties
1. **Fake storage double & simulated permission check**: `tests/test_import_export.py` uses `FakeStorage` for storage and `monkeypatch` on `Path.read_text` for `PermissionError` on Windows; real end-to-end `JsonFileStorage` + CLI `import`/`export` execution (`A-10`, `A-11`, `A-21`) is verified in Step 5.
2. **Duplicate test helper across unit modules**: Both `tests/test_service.py` and `tests/test_import_export.py` define a local `FakeStorage` class to keep test files decoupled; this is intentional per local test isolation, though any `Storage` Protocol change would require updating both test doubles.
3. **Empty import `[]` behavior**: Importing `[]` calls `self._storage.load()` (verifying data file integrity) and returns `0` without calling `save()`. If a user expects `import empty.json` to create an empty `tasks.json` when none exists, it does not (consistent with `RF-18`, "created on the first change").
