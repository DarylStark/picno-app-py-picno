---
icon: lucide/hard-drive
---

# `media` command

The `picno media` command currently has one subcommand: `sync`. In an
unmanaged project, it scans the project's configured `data_folder` and adds
supported image and video files to the catalog. It leaves the original files
where they are. Media syncing is not available for managed projects.

## Sync a directory

If you want Picno to index a folder as an unmanaged project, initialize the
project from that folder and then sync it:

```sh
cd /path/to/my-media
picno project init --name "My media"
picno media sync
```

By default, the project uses its own directory as `data_folder`. If the
project is already initialized, run `picno media sync` from that project
directory instead of initializing it again. For project setup options, see
[the project command](project.md).

Sync scans the configured folder and its subfolders. It recognizes these
extensions:

- Images: `.jpg`, `.jpeg`, `.png`, and `.webp`
- Videos: `.asf`, `.avi`, `.divx`, `.flv`, `.m4v`, `.mkv`, `.mov`, `.mp4`,
  `.mpeg`, `.mpg`, `.webm`, and `.wmv`

Paths listed in the project's `sync_ignore` setting are skipped. Sync adds
files whose paths are not already in the catalog; running it again does not
re-index files that are already recorded at the same paths.
