---
icon: lucide/terminal
---

# Global CLI options

These options are available on the top-level `picno` command and go before the
subcommand.

## Choose a project file

Picno looks for `picno.json` in the current directory by default. Use
`--project-file` to select a different project configuration:

```sh
picno --project-file /path/to/project/picno.json images ls
```

## Suppress output

`--quiet` suppresses regular command output. It also skips confirmation
prompts for commands that normally ask before changing items or running an
executor. Use it carefully, especially with broad or missing filters.

```sh
picno --quiet media sync
```

Quiet mode is off by default. On commands that offer it, the per-command
`--force` option also skips confirmation prompts.
