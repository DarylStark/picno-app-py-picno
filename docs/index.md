---
icon: lucide/images
---

# Picno

Picno is a lightweight media catalog for keeping track of images and videos.
It brings useful details about a collection together, so media is easier to
find, understand, and manage.

Picno keeps a catalog of media and its metadata, and lets you organize items
with labels, favorites, and statuses. People can be associated with images and
video scenes, while scenes can also carry titles and timepoints. Flexible
filters help narrow a collection to the items that matter.

Picno is built around local projects and a command-line interface. It gives
personal media collections a clear, searchable structure.

## Available interfaces

Right now, Picno is available only through a command-line interface. A REST
API and a web frontend are planned for the future; neither is available yet.

## Project types

Picno distinguishes between unmanaged and managed projects. Today, only
unmanaged projects are implemented.

In an **unmanaged project**, Picno indexes media in folders you already have.
Your files stay where they are, and you are responsible for choosing filenames
and organizing them into any subfolders you want. Picno catalogs the files
without requiring a particular folder or naming structure.

**Managed projects** are planned for the future but are not available yet. A
managed project will move images and videos into a location managed by Picno
and give them filenames intended for the application, rather than meaningful
names for people to read.

See [Future plans](future.md) for more about the features planned for Picno.
