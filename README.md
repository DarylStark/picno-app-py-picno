# Picno

## Project paths

Paths in `picno.json` are resolved relative to the directory containing that
file, not the current working directory. This applies to both `data_folder`
and the SQLite database location in `database_str`. Absolute paths are also
supported.

For example, with this project file:

```json
{
    "name": "Photos",
    "data_folder": "media",
    "project_type": "unmanaged",
    "database_str": "sqlite:///picno.db"
}
```

Picno reads media from the `media` directory next to `picno.json` and stores
the database as `picno.db` next to it, regardless of where the `picno` command
is run. An absolute SQLite path can be used as well, for example
`sqlite:////srv/picno/catalog.db`.