# Step 5 Evidence: `cli.py` and `__main__.py` (`feature/cli`)

## Context & Inputs
- Base branch: `develop` (post-`feature/import-export` merge)
- Working branch: `feature/cli`
- Requirements covered in Step 5 (`implementation-plan.md` Section 4):
  - `RF-02`, `RF-03`, CLI behavior for `RF-01`–`RF-24`, local acceptance checks `A-01`–`A-11`, `A-13`–`A-21`

## Implemented Modules
- `src/todo/cli.py` (composition root):
  - `build_parser()`: `argparse` subcommands `add`, `edit`, `done`, `list`, `export`, `import`. `--sort` uses `choices=("id", "priority", "due")` (exit 2 on invalid); `--status` and `--priority` validate in `TaskService` (exit 1 with `Error: invalid ...`). `edit` options use `default=argparse.SUPPRESS` so omitted options are distinguished from `--description ""` / `--due ""` / `--due none`.
  - `main(argv=None)`: reads `TODO_DATA_FILE` (default `data/tasks.json`), constructs `JsonFileStorage` and `TaskService`, prints exact stdout/stderr messages, and maps `ValidationError`/`TaskNotFoundError`/`ImportError_`/`ExportError` -> exit `1`, `argparse` usage errors -> exit `2`, `DataFileError` -> exit `3`.
- `src/todo/__main__.py`: invokes `raise SystemExit(main())`.

## Verification Artifacts
- Automated CLI + unit suite (`.\.venv\Scripts\pytest.exe -v`): **`174 passed in 1.19s`** (155 existing + 19 new tests in `tests/test_cli.py`, including `python -m todo` subprocess smoke check).
  - Full verbatim output: `evidence/02-steps/step-05-pytest.txt`
- Independent local CLI acceptance run (`python -m todo` subprocesses across `A-01`–`A-11` and `A-13`–`A-21`): **`37 checks, 0 failures`**.
  - Full verbatim log: `evidence/02-steps/step-05-acceptance-local.txt`
- Code diff (`develop` vs `src/` and `tests/`): `evidence/02-steps/step-05-diff.patch`

## Demonstrated Limitations & Remaining Uncertainties
1. **Docker acceptance (`A-12`) not yet run**: Volume persistence across container replacement (`A-12`) and Python 3.12 container execution belong to Step 6 (`feature/docker`).
2. **`edit` stdout text unspecified in requirements**: `requirements.md` specifies exact output messages for `add`, `done`, `list`, `export`, and `import`, but not for `edit` (`A-06` only verifies `list` afterward). We chose `Task <id> updated` on stdout.
3. **Empty `TODO_DATA_FILE` fallback**: `os.environ.get("TODO_DATA_FILE") or "data/tasks.json"` treats an empty string `TODO_DATA_FILE=""` the same as unset, falling back to `data/tasks.json`.
4. **Local environment**: All CLI and acceptance checks ran on Windows with `Python 3.13.1` rather than Linux `Python 3.12`.
