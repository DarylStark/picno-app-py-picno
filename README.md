# Picno

Picno is a Python application for cataloging images and videos, along with
their metadata, labels, people, and scenes. It currently provides a command-line
interface and supports unmanaged projects, where media stays in an existing
directory.

This README is for contributors setting up and working on Picno.

## Requirements

- Python **3.14 or newer**; the repository pins 3.14 in `.python-version`.
- [uv](https://docs.astral.sh/uv/) for managing Python and dependencies.
- Git.
- Optional: `ffprobe`, from FFmpeg, for extracting video format and stream
  metadata. Without it, that metadata extraction is skipped.

Run the commands below from the repository root unless stated otherwise.

## Development setup

### With a dev container

1. Install Docker, VS Code, and the VS Code Dev Containers extension.
2. Clone the repository and open it in VS Code.
3. Run **Dev Containers: Reopen in Container** from the Command Palette.
   The configuration uses the image in `.devcontainer/devcontainer.json` and
   mounts the host Docker socket into the container.
4. In a container terminal, create the environment and install dependencies:

   ```sh
   uv sync
   ```

### Without a dev container

1. Install Git, uv, and Python 3.14 or newer. uv can also install the pinned
   Python version:

   ```sh
   uv python install 3.14
   ```

2. Clone the repository and install the project and its development
   dependencies:

   ```sh
   git clone https://github.com/DarylStark/picno-app-py-picno.git
   cd picno-app-py-picno
   uv sync
   ```

`uv sync` creates `.venv` and installs the project and the default development
dependency group using `uv.lock`. Use `uv run` to run commands in that
environment without activating it. Run `uv sync` again after dependency
changes, and include relevant changes to `uv.lock` with your contribution.

## Pre-commit checks

The dev container has [pre-commit](https://pre-commit.com/#installation)
preinstalled. Outside the container, install it separately; it is not part of
this project's development dependencies. For example, with uv:

```sh
uv tool install pre-commit
```

In either environment, install the Git hooks from the repository root:

```sh
pre-commit install
pre-commit install --hook-type commit-msg
```

The commit hook runs Ruff linting and formatting and the ty type checker. The
`commit-msg` hook runs Commitizen, so use a conventional commit message such as
`fix: handle missing media files`. To check all tracked files before pushing:

```sh
pre-commit run --all-files
```

Some hooks can modify files; review and stage their changes, then run them
again. The all-files command does not run the commit-message hook; that hook
runs when you commit. These checks help catch issues before CI, but do not
replace running the tests.

To run the checks used by CI directly:

```sh
uv run --frozen ty check .
uv run --frozen ruff check .
uv run --frozen ruff format --check --diff .
uv run --frozen pytest
```

## Repository structure

```text
src/picno/                 CLI, project management, models, database,
                           filtering/specifications, and executor interfaces
src/picno_exec_run/        Built-in command-running executor
tests/                     Pytest tests and shared fixtures
tests/unmanaged_project/   Sample media for an unmanaged test project
.devcontainer/             Dev container configuration
.vscode/                   Debug and pytest settings for VS Code
.github/workflows/         GitHub Actions workflows
pyproject.toml             Package, dependencies, and tool configuration
uv.lock                    Locked dependencies
```

The `picno` command is registered in `pyproject.toml`. The built-in `run`
executor is registered through the `picno.executors` entry-point group.

## Sample project for development

The repository includes sample images and videos in
`tests/unmanaged_project/`. You can initialize that directory as a local
unmanaged project and use it when debugging:

```sh
cd tests/unmanaged_project
uv run picno project init --name unmanaged_project
uv run picno media sync
cd ../..
```

Only run initialization if the directory does not already contain a
`picno.json` you want to keep. Initialization creates `picno.json`; syncing
indexes the sample media into the local SQLite database, `picno.db`. Both files
are Git-ignored and are not included in a fresh checkout. The sample media is
tracked, so avoid modifying it unintentionally.

Relative `data_folder` and SQLite paths in `picno.json` are resolved against
the directory containing that file, not the command's working directory. The
automated tests also use sample media and temporary database fixtures; they do
not require this manually initialized project.

## Debugging

In VS Code, install the Python and Python Debugger extensions and select the
interpreter in `.venv`. Initialize the sample project as described above, set
breakpoints, and choose a configuration under **Run and Debug**. The checked-in
launch configurations run `python -m picno` from `tests/unmanaged_project/`
with arguments for actions such as media sync, listing videos, and updating
metadata. Adjust the configuration's `args` to debug another code path.

The launch configurations use the Unix interpreter path `.venv/bin/python`;
adjust the `python` setting for other platforms (for example,
`.venv\\Scripts\\python.exe` on Windows). Debug runs can change the local
project database and, depending on the operation, media files.

## Tests

Run the entire suite or a single test module:

```sh
uv run pytest
uv run pytest tests/test_project_manager.py
```

Pytest is configured in `pyproject.toml` to measure branch coverage for
`picno` and generate `htmlcov/index.html` and `coverage.lcov`. For a quicker
run without coverage, use `uv run pytest --no-cov`. VS Code's pytest
configuration also disables coverage.

## Continuous integration

Pushes to `main`, `dev`, and other branches trigger workflows that call the
same reusable CI workflow on Ubuntu. It installs dependencies with `uv sync`
and runs two jobs:

- **Linting:** `ty check`, Ruff linting, and a Ruff format check.
- **Unit testing:** pytest with the repository's configured coverage reports.

CI does not currently run the Commitizen hook or publish the coverage reports.

## Contributing

Create a branch for your change, add or update focused tests where appropriate,
run the local checks, and open a pull request. Keep generated coverage output,
local project configuration, and databases out of commits. Picno is available
under the [MIT license](LICENSE.md).

## Future work

- Support managed projects.
- Provide a REST API for web backends.

A web backend will eventually be developed in a separate repository.
