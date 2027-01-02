---
icon: lucide/tags
---

# `labels` command

Labels are reusable names for organizing catalog items. A label can be
assigned to images, videos, scenes, and people. The `picno labels` command
manages the labels themselves; the `images`, `videos`, `scenes`, and `persons`
commands assign or remove them from those items.

## List and create labels

List the labels in the current project:

```sh
picno labels ls
```

Create one or more labels by name:

```sh
picno labels add "Family" "Travel"
```

You can group labels by putting a colon in the name. The text before the
colon is shown as the group, and the text after it is shown as the label name:

```sh
picno labels add "Trip:Beach"
```

Each resource can have only one label from a given group. Assigning
`Trip:Beach` to a resource replaces any other label from the `Trip` group on
that resource.

## Rename and delete labels

Rename a label with its current and new names:

```sh
picno labels mv "Travel" "Trips"
```

The `picno labels rm` command deletes labels. It accepts filters to select
which labels to delete. Review the matching labels before confirming a
deletion.

## Assign labels

Use the relevant item command to assign or remove a label:

- Images: `picno images label` and `picno images unlabel`
- Videos: `picno videos label` and `picno videos unlabel`
- Scenes: `picno scenes label` and `picno scenes unlabel`
- People: `picno persons label` and `picno persons unlabel`

These commands can use filters to target matching items.
