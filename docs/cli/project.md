---
icon: lucide/folder
---

# `project` command

The `picno project` command currently has one subcommand: `init`. It creates a
Picno project configuration in the current directory. Picno currently supports
only unmanaged projects, which index media where you already keep it.

## Initialize a project

```sh
picno project init
```

By default, this creates `picno.json` with the project name `Picno project`.
The optional `--name` option sets a different project name:

```sh
picno project init --name "Family photos"
```

The project settings are stored in `picno.json`. See the
[project file guide](../guides/project-file.md) for an example and details
about each setting.

Project initialization is the only project-management operation available at
the moment. The `--managed` option is present but managed projects are not
implemented yet, so project initialization currently supports unmanaged
projects only.
