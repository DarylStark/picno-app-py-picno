---
icon: lucide/video
---

# `videos` command

The `picno videos` command lists and manages videos already in a project.
Videos are added to an unmanaged project's catalog when
[`picno media sync`](media.md) scans its configured data folder. Sync
recognizes the video extensions listed on the [media command page](media.md).

## Information Picno records

When a video is indexed, Picno records its project-relative file path, a title
based on the filename (without its extension), file size, last-modified time,
and a SHA-256 checksum.

If `ffprobe` is installed, Picno can also retrieve video duration, bitrate,
format, stream counts, and details of the primary video and audio streams.
These details can include video dimensions, frame rate and codec, and audio
channels and codec. Picno also reads some embedded creation-time and location
metadata when available. Without `ffprobe`, this format and stream information
is skipped; the basic file information is still recorded.

## Video subcommands

| Subcommand | What it does |
| --- | --- |
| `ls` | Lists videos. Supports filters and table or detailed output. |
| `set-status` | Sets matching videos to `new`, `archived`, or `double`. |
| `favorite` / `unfavorite` | Marks matching videos as favorites or clears that mark. |
| `label` / `unlabel` | Adds or removes a label from matching videos. |
| `mv` | Changes a video's catalog title; it does not rename the file on disk. |
| `update-metadata` | Reads file and available video metadata again for matching videos. |
| `exec` | Runs a configured executor for matching videos. |

When sync finds a video with the same SHA-256 checksum as a video already in
the catalog, it marks the new record with status `double`.

Most commands that operate on a selection accept filters. See
[Filters](filters.md) for how to narrow that selection. For the exact options
available to a command, use its `--help` output, for example:

```sh
picno videos ls --help
```

There is currently no `videos rm` subcommand.
