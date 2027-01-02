---
icon: lucide/filter
---

# Filters

Filters narrow the items a command lists or updates. Many `images`, `videos`,
`scenes`, `persons`, and `labels` commands accept filters. The available fields
depend on the item type and command; a command's `--help` output lists them.

For example, list images whose title contains `coast` and that have the
`Holiday` label:

```sh
picno images ls --title coast --has-label Holiday
```

## Combining filters

Different filters are combined with **AND**: an item must match every filter.
Repeating a regular filter also adds another condition:

```sh
picno images ls --title coast --title trip
```

This matches titles containing both `coast` and `trip`.

Use the `--FIELD--any` form to match any of several values for one field. For
example, this matches titles containing either `beach` or `mountain`:

```sh
picno images ls --title--any beach --title--any mountain
```

Conditions from other fields still apply. In the example below, an image must
have the `Holiday` label and a title containing either `beach` or `mountain`:

```sh
picno images ls --has-label Holiday --title--any beach --title--any mountain
```

## Matching text

String filters normally match text anywhere in the field, without regard to
letter case. Prefix a value to change that behavior:

- `=value` matches the entire value, ignoring letter case.
- `^value` matches text with letter case taken into account.
- `~=value` excludes an exact, case-insensitive match.
- `^=value` matches the entire value with letter case taken into account.

For example, to find titles exactly matching `Sunset.jpg`:

```sh
picno images ls --title '=Sunset.jpg'
```

Quote values that contain spaces or start with a special character such as
`~`.

## Numbers, statuses, and flags

Integer filters accept an exact number or an inclusive range. Use two dots
between the lower and upper bounds; either bound can be left out:

```sh
picno images ls --file-size 1000000..5000000
```

Boolean fields are shown as positive and negative flags, such as
`--favorite` and `--no-favorite`. Fields with a fixed set of choices, such as
`--status`, show their valid values in `--help`.

## Labels and people

Some item types can also be filtered by related records. Depending on the
command, options include `--has-label` and `--has-person-tagged`. For example:

```sh
picno scenes ls --has-person-tagged "Alex Example"
```

Check the command's help output for the relationship filters it supports:

```sh
picno scenes ls --help
```

## Updating items safely

Filters work on supported bulk-update commands as well as list commands. With
no filters, there is no restriction on which records match. Before confirming
a bulk update or deletion, check the items Picno lists for you.
