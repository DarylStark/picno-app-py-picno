---
icon: lucide/users
---

# `persons` command

Person records keep names and optional birth dates together. You can associate
people with images and video scenes, and use labels to organize person records.

## List and create people

List people in the current project:

```sh
picno persons ls
```

Create one or more people. The optional birth date, in `YYYY-MM-DD` format,
applies to each name in the command:

```sh
picno persons add "Alex Example" "Jamie Example" --birthdate 1985-06-15
```

## Update person records

The `picno persons mv` command changes a person's name. Use
`picno persons set-birthdate` to add or change a birth date for matching
people, or `picno persons delete-birthdate` to clear it. These commands accept
filters where a selection of people is needed.

The `picno persons label` and `picno persons unlabel` commands add or remove a
label from matching person records.

## Associate people with media

To associate a person with images or video scenes, use `tag-person` or
`untag-person` in the relevant command group:

- Images: `picno images tag-person` and `picno images untag-person`
- Scenes: `picno scenes tag-person` and `picno scenes untag-person`

These commands also accept filters to select which images or scenes to update.

## Delete people

The `picno persons rm` command deletes matching person records. It accepts
filters to select which people to delete. Review the matching people before
confirming a deletion.
