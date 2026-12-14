# Requirements: Todo CLI

## 1. Summary and intended user
Todo CLI is a command-line application to manage personal tasks. The intended
user is a person who manages their own tasks from a terminal and wants them
saved locally between runs. Single user, no network.

## 2. Technical decisions
- Interface: command-line (CLI) with subcommands.
- Language: Python 3.12, standard library only (argparse, json, datetime).
  Test dependency: pytest.
- Data file: JSON. Path from env var `TODO_DATA_FILE`; default `data/tasks.json`.
  In Docker the path is `/data/tasks.json`.
- Test command (local): `pytest`
- Test command (Docker): `docker run --rm todo-app pytest`
- Exit codes: 0 success, 1 user error (invalid input, task not found),
  2 usage error (unknown command or malformed arguments, as produced by argparse),
  3 data file error (corrupt or unreadable).
- Errors are printed to stderr, prefixed with `Error: `.

### Command interface
| Command | Arguments | Options |
|---|---|---|
| `add` | `<title>` | `--description`, `--priority`, `--due` |
| `edit` | `<id>` | `--title`, `--description`, `--priority`, `--due` |
| `done` | `<id>` | none |
| `list` | none | `--status`, `--priority`, `--sort` (`id`, `priority`, `due`) |
| `export` | `<path>` | none |
| `import` | `<path>` | none |

## 3. Data model
| Field | Type | Rules |
|---|---|---|
| id | integer | Assigned by the system from a persistent counter `next_id`, which starts at 1 and increases by 1 for each task created or imported. An id is never reused, even if its task is deleted. Never edited. |
| title | string | Required. Trimmed. 1-100 characters after trimming. |
| description | string | Optional. Default empty. Max 500 characters. |
| priority | string | One of `low`, `medium`, `high`. Default `medium`. Case-insensitive input, stored lowercase. |
| due_date | string or null | Optional. Format `YYYY-MM-DD`, must be a real calendar date. Past dates are allowed. |
| status | string | One of `pending`, `done`. Default `pending`. |

## 4. Functional requirements

### Create
- RF-01: `add <title>` creates a task with status `pending` and a new id taken from `next_id`.
- RF-02: `add` accepts optional `--description`, `--priority` and `--due`.
- RF-03: `add` prints `Created task <id>`.

### Validate
- RF-04: A title empty or containing only whitespace is rejected with `Error: title is required`; nothing is saved.
- RF-05: A title longer than 100 characters is rejected with `Error: title too long`.
- RF-06: A priority outside `low|medium|high` is rejected with `Error: invalid priority`.
- RF-07: A due date not in `YYYY-MM-DD` or not a real date (e.g. 2026-02-30) is rejected with `Error: invalid due date`.

### Edit and complete
- RF-08: `edit <id>` changes any of `--title`, `--description`, `--priority`, `--due`, applying the same validation as creation. Fields not given stay unchanged.
- RF-09: `edit` with no fields to change is rejected with `Error: nothing to edit`.
- RF-10: `done <id>` sets the status to `done` and prints `Task <id> marked as done`.
- RF-11: `done` on a task already done succeeds without changes (idempotent) and prints the same message.
- RF-12: Any command given an id that does not exist fails with `Error: task <id> not found`.

### List, filter, sort
- RF-13: `list` shows all tasks, one per line, in the format
  `<id> | <status> | <priority> | <due_date or -> | <title>`, ordered by id.
- RF-14: `list` accepts `--status` and `--priority` filters; both together apply as AND. An invalid value is rejected with `Error: invalid status` or `Error: invalid priority`.
- RF-15: `list --sort` accepts `id`, `priority` (high first), `due` (earliest first, tasks without date last).
- RF-16: With no matching tasks, `list` prints `No tasks found` and exits 0.

### Persistence
- RF-17: Every change is saved to the data file immediately, including the updated `next_id`.
- RF-18: If the data file does not exist, it is treated as `next_id = 1` and an empty task list, and it is created on the first change. Read-only commands (e.g. `list`) do not create it.
- RF-19: If the data file exists but is not valid JSON, has an invalid structure, lacks `next_id` or `tasks`, or `next_id` is not an integer >= 1, the command fails with `Error: data file is corrupt` (exit 3) and the file is NOT modified.
- RF-20: The parent directory of the data file is created if missing.

### Import / export
- RF-21: `export <path>` writes all tasks to a JSON file as a list of task objects (the fields of section 3).
- RF-22: `import <path>` adds the tasks from the file after the existing ones. Ids in the file are ignored; each task receives a new id from `next_id`, which advances by one per imported task.
- RF-23: Import is all-or-nothing: if the file is missing (`Error: file not found`), is not valid JSON or is not a list (`Error: invalid JSON file`), or any record is invalid under the rules of section 3 (`Error: invalid record <n>: <reason>`, where `<n>` is the 1-based position of the first invalid record), NO task is added and `next_id` does not change.
- RF-24: `import` prints `Imported <n> tasks` (always "tasks", even when n is 1).

## 5. Valid and invalid inputs
| Input | Valid | Invalid | Expected on invalid |
|---|---|---|---|
| title | `Buy bread`, `  Buy bread  ` (trimmed) | `""`, `"   "`, 101 chars | title is required / title too long |
| priority | `high`, `HIGH` | `urgent`, `""` | invalid priority |
| status filter | `pending`, `done` | `blocked` | invalid status |
| due date | `2026-12-20`, `2024-02-29` | `20/12/2026`, `2026-02-30`, `2026-13-01` | invalid due date |
| id | `1` (existing) | `99` (missing), `abc` | task not found / usage error (exit 2) |
| import file | list of valid task objects | missing file, `{not json`, record without title | error, nothing imported |

## 6. Acceptance examples
Assume a new data file (no file exists) unless stated.

- A-01: `add "Study" --priority high --due 2026-12-20` prints `Created task 1`. Then `list` prints `1 | pending | high | 2026-12-20 | Study`.
- A-02: `add "  Read  "` then `list` shows title `Read` with priority `medium` and due date `-`.
- A-03: `add ""` prints `Error: title is required` (exit 1) and `list` prints `No tasks found`.
- A-04: `add "X" --due 2026-02-30` prints `Error: invalid due date` (exit 1).
- A-05: After A-01, `done 1` prints `Task 1 marked as done`; `list --status done` shows task 1; `list --status pending` prints `No tasks found`.
- A-06: After A-01, `edit 1 --title "Study HPI"` keeps priority and due date; `list` shows the new title.
- A-07: `done 99` prints `Error: task 99 not found` (exit 1).
- A-08: With tasks (1, low, 2026-12-25), (2, high, none), (3, medium, 2026-12-01): `list --sort priority` orders 2, 3, 1; `list --sort due` orders 3, 1, 2.
- A-09: With a data file containing `{broken`, any command prints `Error: data file is corrupt` (exit 3) and the file content is unchanged.
- A-10: With two tasks, `export out.json`, then with a new data file `import out.json` recreates the same two tasks (ids 1 and 2) and prints `Imported 2 tasks`.
- A-11: Importing a file with two records, the second without title, prints `Error: invalid record 2: title is required` (exit 1) and `list` still shows only the previous tasks.
- A-12: Docker persistence: add a task in one container with volume `todo-data:/data`, remove the container, run `list` in a new container with the same volume; the task is still there.
- A-13 (RF-09): With task 1 existing, `edit 1` prints `Error: nothing to edit` (exit 1) and the task does not change.
- A-14 (RF-11): After `done 1`, running `done 1` again prints `Task 1 marked as done` (exit 0) and `list` shows the same as before.
- A-15 (RF-18): With `TODO_DATA_FILE=/tmp/t/tasks.json` and no such file, `list` prints `No tasks found` and does not create the file. After `add "A"`, the file exists.
- A-16 (RF-20): With `TODO_DATA_FILE=/tmp/new/sub/tasks.json` and neither directory existing, `add "A"` succeeds and creates the directories and the file.
- A-17 (RF-05): `add` with a 101-character title prints `Error: title too long` (exit 1) and nothing is saved.
- A-18 (RF-06): `add "X" --priority urgent` prints `Error: invalid priority` (exit 1).
- A-19 (RF-14): With tasks (1, high, done), (2, high, pending), (3, low, pending), `list --status pending --priority high` shows only task 2.
- A-20 (RF-14): `list --status blocked` prints `Error: invalid status` (exit 1).
- A-21 (RF-22): With tasks 1 and 2 existing, `import in.json` with one record carrying `"id": 1` creates a task with id 3 and prints `Imported 1 tasks`.

## 7. Persistence
- Format: JSON object with the persistent counter and the list of tasks:
```json
{
  "next_id": 3,
  "tasks": [
    {"id": 1, "title": "Study", "description": "", "priority": "high",
     "due_date": "2026-12-20", "status": "pending"},
    {"id": 2, "title": "Read", "description": "", "priority": "medium",
     "due_date": null, "status": "done"}
  ]
}
```
- Location: `TODO_DATA_FILE`; default `data/tasks.json`; `/data/tasks.json` in Docker with a named volume.

## 8. Out of scope (v1.0)
- Deleting tasks (planned for v1.1).
- Multiple users, accounts, cloud sync, reminders or notifications.
- Graphical or web interface.
- Recurring tasks, tags, subtasks.
- Import formats other than JSON.
- Concurrent access by several processes.

## 9. Planned change after release (GitFlow exercise)
- RF-25 (v1.1): `delete <id>` removes a task and prints `Task <id> deleted`;
  a missing id fails as in RF-12. The `next_id` counter does not go back.
- A-22 (v1.1): With tasks 1 and 2, `delete 2` and then `add "C"` creates task 3, not 2.