# Step 0 Evidence: Project Skeleton (`feature/skeleton`)

## Git State Observed Before Merging Step 0
- `14f9928` (`docs: add approved requirements and implementation plan (inputs)`)
- `4e40aa9` (`docs(evidence): record input commit history`, merged via `ba0ac9a`)
- `d18e591` (`prompt1`) — updated `requirements.md` and `implementation-plan.md` directly on `main` and `develop` (observed GitFlow deviation prior to Step 1).
- `e28d041` (`chore: add pyproject.toml and .gitignore`) on `feature/skeleton`
- `08409a8` (`feat(skeleton): add todo package entry point and tests directory`) on `feature/skeleton`

## Verification Commands Executed on `feature/skeleton` (`08409a8`)
1. `.\.venv\Scripts\python.exe -m pip list`:
   - Confirmed editable install: `todo 0.1.0` -> `C:\Escritorio\o4\curso 26-27 (2 carrera)\HPI(md)\web 3.6\todo-app`
   - Installed test tooling: `pytest 9.2.0`, `setuptools 84.2.1`
2. `.\.venv\Scripts\pytest.exe`:
   - Output: `collected 0 items` / `no tests ran in 0.04s`, exit code `0`.
3. `.\.venv\Scripts\python.exe -m todo`:
   - Output: empty (placeholder `main()` returns `0`), exit code `0`.

## Human Decision & Merge
- Because `feature/skeleton` was unmerged while `implementation-plan.md` specifies branching all `feature/*` branches from `develop` after review, the user approved:
  `Merge feature/skeleton into develop (--no-ff) and branch feature/models from develop`
- Executed `git checkout develop` and `git merge --no-ff feature/skeleton -m "Merge branch 'feature/skeleton' into develop"`, creating merge commit `27abf63`.

## Observed Limitations / Notes
- Local `.venv` runs `Python 3.13.1`, whereas `requirements.md` and `implementation-plan.md` specify `Python 3.12` (and `pyproject.toml` specifies `requires-python = ">=3.12"`).
- `d18e591` (`prompt1`) was committed directly onto `main` and `develop` prior to this session, leaving `origin/develop` behind local `develop` (`4e40aa9` vs `27abf63`) and modifying `main` before `v1.0.0`.
