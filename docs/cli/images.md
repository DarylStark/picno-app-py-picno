---
icon: lucide/images
---

# `images` command

The `picno images` command lists and manages images already in a project.
Images are added to an unmanaged project's catalog when
[`picno media sync`](media.md) scans its configured data folder; there is no
separate `images add` command. Sync recognizes `.jpg`, `.jpeg`, `.png`, and
`.webp` files.

## Information Picno records

When an image is indexed, Picno records its project-relative file path, a
title based on the filename (without its extension), file size, last-modified
time, and a SHA-256 checksum. It also reads the image's width and height.

When the image contains EXIF metadata, Picno records the capture date and
time, camera make and model, lens model, focal length, f-number, exposure
time, ISO, orientation, and GPS location and altitude. These EXIF fields may
be empty if the image does not contain the corresponding information.

## Image subcommands

| Subcommand | What it does |
| --- | --- |
| `ls` | Lists images. Supports filters and table or detailed output. |
| `set-status` | Sets matching images to `new`, `archived`, or `double`. |
| `label` / `unlabel` | Adds or removes a label from matching images. |
| `favorite` / `unfavorite` | Marks matching images as favorites or clears that mark. |
| `tag-person` / `untag-person` | Associates or disassociates a person with matching images. |
| `mv` | Changes an image's catalog title; it does not rename the file on disk. |
| `update-metadata` | Reads file and EXIF metadata again for matching images. |
| `exec` | Runs a configured executor for matching images. |

When sync finds an image with the same SHA-256 checksum as an image already
in the catalog, it marks the new record with status `double`.

Most commands that operate on a selection accept filters. See
[Filters](filters.md) for how to narrow that selection. For the exact options
available to a command, use its `--help` output, for example:

```sh
picno images ls --help
```

There is currently no `images rm` subcommand.
