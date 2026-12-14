# Step 1 Evidence: `errors.py` and `models.py` (`feature/models`)

## Context & Inputs
- Base branch: `develop` at `27abf63` (after merging `feature/skeleton`)
- Working branch: `feature/models`
- Requirements covered in Step 1 (`implementation-plan.md` Section 4):
  - `RF-04`, `RF-05`, `RF-05a`, `RF-06`, `RF-07`, `RF-12a`, Section 3, Section 5
- User instruction: implement Step 1 and store real evidence (input commits, agent instructions/responses, command/test results, diffs, acceptance checks, and real limitations/uncertainties without inventing failures).

## Implemented Modules & Responsibilities
- `src/todo/errors.py` (no internal dependencies):
  - `TodoError(Exception)` base class
  - `ValidationError`, `TaskNotFoundError`, `ImportError_`, `ExportError`, `DataFileError`
- `src/todo/models.py` (depends only on `todo.errors` and stdlib `dataclasses`, `datetime`, `re`):
  - `validate_id(value)` -> positive non-boolean `int >= 1`, else `ValidationError("invalid id")`
  - `validate_title(value)` -> trims whitespace, requires non-empty string `1..100` chars (`"title is required"`, `"title too long"`, `"invalid title"`)
  - `validate_description(value)` -> string `0..500` chars (`"invalid description"`, `"description too long"`)
  - `validate_priority(value)` -> case-insensitive `low|medium|high`, normalized lowercase (`"invalid priority"`)
  - `validate_due_date(value, *, allow_clear=False)` -> `None` or strict ASCII `YYYY-MM-DD` real calendar date (`_DUE_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$", re.ASCII)` + `date.fromisoformat`), optional clear on `""` or `"none"` (case-insensitive) when `allow_clear=True`, else `ValidationError("invalid due date")`
  - `validate_status(value)` -> `"pending"` or `"done"` (`"invalid status"`)
  - `Task` dataclass with `__post_init__` validation/normalization, `to_dict()`, and `from_dict(raw, *, assign_id=None)` validating fields in order `title` -> `description` -> `priority` -> `due_date` -> `status`.

## Verification Artifacts
- Test suite run: `.\.venv\Scripts\pytest.exe -v`
  - Result: `102 passed in 0.13s` (exit code `0`)
  - Full verbatim output: `evidence/02-steps/step-01-pytest.txt`
- Code diff (`develop` vs `src/` and `tests/`):
  - Full patch: `evidence/02-steps/step-01-diff.patch`

## Requirement Coverage Check (Unit Level Only)
| Requirement | Verified Behavior in `tests/test_models.py` | Evidence |
|---|---|---|
| `RF-04` | Empty/whitespace/missing title raises `ValidationError("title is required")`; valid titles trimmed | `TestValidateTitle` |
| `RF-05` | Title > 100 chars after trimming raises `ValidationError("title too long")` | `TestValidateTitle::test_title_too_long` |
| `RF-05a` | Description > 500 chars raises `"description too long"`; non-string (`None`, `123`, `True`, `{}`) raises `"invalid description"` | `TestValidateDescription` |
| `RF-06` | Case-insensitive `low|medium|high` accepted & normalized; invalid values raise `"invalid priority"` | `TestValidatePriority` |
| `RF-07` | Strict ASCII `YYYY-MM-DD` + `date.fromisoformat` rejects `2026-1-5`, `20261220`, `20/12/2026`, `2026-02-30`, `2025-02-29`, non-ASCII digits, spaces, `""`; accepts leap day `2024-02-29` | `TestValidateDueDate` |
| `RF-12a` | `0`, `-1`, `-99`, `True`, `False`, `"1"`, `1.5`, `None` raise `ValidationError("invalid id")` | `TestValidateId` |
| Section 3 & 5 | `Task` defaults, `to_dict()`, `from_dict()` field validation order, extra fields ignored, `assign_id` override | `TestTaskModel` |

## Demonstrated Limitations & Remaining Uncertainties
1. **No end-to-end or CLI verification yet**: Step 1 only implements `errors.py` and `models.py`. Exit codes (`0`/`1`/`2`/`3`), `argparse` usage errors, `TODO_DATA_FILE` handling, `ImportError_`/`ExportError`/`DataFileError` wiring, and acceptance checks `A-01` through `A-21` cannot be verified until Steps 2–5 are implemented.
2. **Python version difference**: All 102 unit tests ran under local `Python 3.13.1`, not the specified target `Python 3.12` (`python:3.12-slim` will not be tested until Step 6).
3. **Self-authored unit tests**: All tests in `tests/test_models.py` were written by the same agent that wrote `models.py`, so passing tests confirm consistency with the agent's interpretation of the spec rather than independent acceptance proof.
4. **Remaining contract assumptions for Steps 2–4**:
   - `Task.from_dict` defaults missing optional keys (`description`, `priority`, `due_date`, `status`) while rejecting explicit `null` for `description`, `priority`, and `status`. When implementing `storage.py` (Step 2), we must check whether `tasks.json` records with omitted keys should be accepted (per Section 3 defaults) or treated as corrupt under `RF-19`.
   - `validate_priority` does not strip whitespace (e.g. `" high"` fails) and `validate_status` is case-sensitive (`"PENDING"` fails), matching Section 3 wording literally.
