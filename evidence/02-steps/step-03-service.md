# Step 3 Evidence: `service.py` Core Operations (`feature/service`)

## Context & Inputs
- Base branch: `develop` (post-`feature/storage` merge)
- Working branch: `feature/service`
- Requirements covered in Step 3 (`implementation-plan.md` Section 4):
  - `RF-01`, `RF-08`, `RF-09`, `RF-10`, `RF-11`, `RF-12`, `RF-12a`, `RF-13`, `RF-14`, `RF-15`, `RF-16`, validation precedence

## Implemented Module
- `src/todo/service.py` (depends only on `todo.storage` `Storage`/`StoreData`, `todo.models`, `todo.errors`):
  - `TaskService(storage)` with:
    - `add(...)`: validates `title` -> `description` -> `priority` -> `due_date` before `storage.load()`, assigns `store.next_id`, increments `next_id`, saves immediately.
    - `edit(...)`: validates `id` -> checks `_UNSET` sentinel for `"nothing to edit"` -> validates provided fields (`allow_clear=True` for `due_date`) before `storage.load()`, looks up task (`TaskNotFoundError`), updates only provided fields, saves.
    - `done(...)`: validates `id` before `storage.load()`, looks up task, marks `"done"` and saves only if status changed (idempotent).
    - `list_tasks(...)`: validates `status` -> `priority` -> `sort_by` before `storage.load()`, filters with AND, sorts via `_SORT_KEYS` dictionary (`id`, `priority`, `due`) with ascending `id` tie-breakers (no Strategy pattern, matching Section 3 of `implementation-plan.md`).

## Verification Artifacts
- Test run: `.\.venv\Scripts\pytest.exe -v` -> **`138 passed in 0.40s`** (129 existing + 9 new tests in `tests/test_service.py` using `FakeStorage`).
- Full verbatim output: `evidence/02-steps/step-03-pytest.txt`
- Code diff (`develop` vs `src/` and `tests/`): `evidence/02-steps/step-03-diff.patch`

## Demonstrated Limitations & Remaining Uncertainties
1. **Fake storage double only**: `tests/test_service.py` uses an in-memory `FakeStorage` rather than `JsonFileStorage`, so integration between `TaskService` and real JSON persistence is not tested yet (deferred to Step 5 CLI/acceptance checks).
2. **`import_tasks` and `export_tasks` not yet present**: Import/export operations belong to Step 4 (`feature/import-export`), and CLI formatting/exit codes belong to Step 5 (`feature/cli`).
3. **Validation precedence for `list --sort`**: In the CLI (`argparse` `choices`), invalid `--sort` exits `2`; at the Python service boundary, `list_tasks(sort_by="unknown")` raises `ValidationError("invalid sort")`.
