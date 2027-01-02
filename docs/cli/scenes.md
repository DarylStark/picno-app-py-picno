---
icon: lucide/film
---

# `scenes` command

A scene is a titled part of a video, with optional start and end timepoints.
Scenes are catalog entries linked to their video, not separate media files.
They are not created automatically during media sync; use `picno scenes add`
to add them.

## Add a scene

The first argument is the ID of an existing video. Add a title and, optionally,
the scene's start and end times:

```sh
picno scenes add 42 "Opening" --starttime 00:00:00 --endtime 00:02:15
```

Timepoints use `hh:mm:ss` format. You can provide multiple titles to create
multiple scenes for the same video; the optional start and end times apply to
each one.

## Scene subcommands

| Subcommand | What it does |
| --- | --- |
| `ls` | Lists scenes. Supports filters and table or detailed output. |
| `add` | Creates one or more titled scenes for a video. |
| `set-time` | Sets or removes a scene's start and end timepoints. |
| `mv` / `remove-title` | Changes or removes the title of matching scenes. |
| `set-status` | Sets matching scenes to `new`, `archived`, or `double`. |
| `favorite` / `unfavorite` | Marks matching scenes as favorites or clears that mark. |
| `label` / `unlabel` | Adds or removes a label from matching scenes. |
| `tag-person` / `untag-person` | Associates or disassociates a person with matching scenes. |
| `rm` | Deletes matching scene entries from the catalog. |
| `exec` | Runs a configured executor for matching scenes. |

Most commands that operate on a selection accept filters. See
[Filters](filters.md) for how to narrow that selection. For the exact options
available to a command, use its `--help` output, for example:

```sh
picno scenes ls --help
```

### Set or remove timepoints

`set-time` requires at least one time value or removal flag. Use
`--starttime` and `--endtime` to set timepoints, or
`--remove-starttime` and `--remove-endtime` to clear them. For example, to
remove the start time from scene ID `42`:

```sh
picno scenes set-time --id 42 --remove-starttime
```

You cannot set and remove the same timepoint in one command.
