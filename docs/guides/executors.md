---
icon: lucide/play
---

# Executors

Executors let Picno pass selected images, videos, or scenes to another
program. The `images exec`, `videos exec`, and `scenes exec` commands select
the records (optionally using [filters](../cli/filters.md)) and run the
requested executor with its configured options.

Executor settings live in the project's `executors` field in
[`picno.json`](project-file.md). Command-line `--options` can override those
settings for an individual run.

## The built-in `run` executor

Picno includes an executor named `run`. It launches an external program once
with the paths of all selected media as arguments. For a scene, the path passed
is that scene's video file.

For example, if you have the `eog` image viewer installed, add this entry to
the `executors` field in `picno.json`:

```json
"executors": {
  "run": {
    "command": "eog",
    "show": "true"
  }
}
```

Then run it for selected images:

```sh
picno images exec run --has-label Holiday
```

The same executor can be used with videos or scenes:

```sh
picno videos exec run --status new
picno scenes exec run --has-label Holiday
```

Replace `eog` with the name or path of a program installed on your system.
`run` invokes that program directly; it does not interpret `command` as a
shell command.

### `run` options

- `command` — required executable name or path.
- `prearg` — an optional single argument placed before the selected file paths.
- `postarg` — an optional single argument placed after the selected file paths.
- `fg` — set to `"true"` to run in the foreground and wait for it to finish.
  By default, the program runs in the background.
- `show` — set to `"true"` to display the command and arguments Picno launches.
- `show_output` — set to `"true"` to let a background process use the
  terminal's standard input and output. By default, those streams are
  suppressed for background runs.

These settings are strings in `picno.json`. For example, `"fg": "true"` is
valid; `"fg": true` is not.

## Profiles

You can keep separate settings for the same executor by adding a profile. In
`picno.json`, use `executor-name:profile-name` as the key. For example, this
configures `run` to use `eog` by default and gives it a `vlc` profile:

```json
"executors": {
  "run": {
    "command": "eog"
  },
  "run:vlc": {
    "command": "vlc"
  }
}
```

Select the profile by adding its name after the executor, separated by a
colon:

```sh
picno videos exec run:vlc --id 42
```

A profile uses its own settings; it does not inherit values from the
unprofiled executor entry. Include all required settings in the profile.
Command-line `--options` can still override the profile's values for one run.
