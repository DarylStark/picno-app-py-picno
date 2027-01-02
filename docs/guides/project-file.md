---
icon: lucide/file-text
---

# Project file (`picno.json`)

Each Picno project has a `picno.json` file that describes the project and
where Picno keeps its catalog. `picno project init` creates a project file
with these default settings:

```json
{
  "name": "Picno project",
  "data_folder": ".",
  "project_type": "unmanaged",
  "database_str": "sqlite:///./picno.db",
  "sync_ignore": [],
  "executors": {}
}
```

## Settings

- `name` — the project name. Required.
- `data_folder` — the folder Picno scans for media. Required. Relative paths
  are resolved from the directory containing `picno.json`; `.` means the
  project directory itself.
- `project_type` — `"unmanaged"` or `"managed"`. New projects use
  `"unmanaged"`. Managed projects are not implemented yet.
- `database_str` — the database connection string. Required. New projects use
  SQLite and store the database in `picno.db` in the project directory.
- `sync_ignore` — an optional list of files or folders under `data_folder` to
  skip when scanning for media. It defaults to an empty list.
- `executors` — optional settings for executors, grouped by executor name.
  Profiles use keys in the form `executor:profile`, such as `run:vlc`.
  Available settings depend on the executor; see the [Executors
  guide](executors.md). This defaults to an empty object.
