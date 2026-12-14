# Step 6 Evidence: `Dockerfile` and `README.md` (`feature/docker`)

## Context & Inputs
- Base branch: `develop` (post-`feature/cli` merge)
- Working branch: `feature/docker`
- Requirements covered in Step 6 (`implementation-plan.md` Section 4 & Section 6):
  - `Dockerfile`, `README.md`, container test command (`docker run --rm todo-app pytest`), `A-12` (`todo-data:/data` persistence), and `A-01`–`A-21` in Docker.

## Implemented Files
- `Dockerfile`:
  - Base image: `python:3.12-slim`, `WORKDIR /app`
  - Copies `pyproject.toml`, `src/`, `tests/` and runs `pip install --no-cache-dir . pytest && mkdir -p /data`
  - Sets `ENV TODO_DATA_FILE=/data/tasks.json`, `VOLUME ["/data"]`, and `CMD ["python", "-m", "todo", "--help"]` (no `ENTRYPOINT`, so `docker run --rm todo-app pytest` runs `pytest` directly).
- `README.md`:
  - Local venv setup, `pytest`, CLI examples, exact Docker build/test/volume/bind-mount commands, and exit codes.

## Verification Artifacts
- Local test suite (`.\.venv\Scripts\pytest.exe -v`): **`174 passed in 0.96s`**
  - Full verbatim output: `evidence/02-steps/step-06-pytest.txt`
- Docker build attempt (`docker build -t todo-app .`): **Blocked / Not Executed** (`CommandNotFoundException`: `docker` is not installed on the host, and `C:\Program Files\Docker\Docker\resources\bin\docker.exe` does not exist).
  - Full verbatim output: `evidence/02-steps/step-06-docker-attempt.txt`
- Diff (`develop` vs `Dockerfile` and `README.md`): `evidence/02-steps/step-06-diff.patch`

## Demonstrated Limitations & Remaining Uncertainties
1. **Docker runtime verification unexecuted (environment gap)**: Because `docker` is not installed in this environment, `docker build -t todo-app .`, `docker run --rm todo-app pytest`, `A-12` (`todo-data:/data` volume survival across container replacement), and `A-01`–`A-21` inside `python:3.12-slim` have **not** been verified yet.
2. **Python 3.12 & Linux POSIX behavior unverified**: `Dockerfile` targets `python:3.12-slim` on Linux, whereas all passing checks so far ran on Windows `Python 3.13.1`. In particular, real POSIX `chmod` permission-denied paths and `pip install --no-cache-dir . pytest` inside the container must still be verified on a Docker-capable host before Step 7 (`release/1.0.0`).
