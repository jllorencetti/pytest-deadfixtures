# Contributing

Contributions are welcome! If you find a bug or have an idea for an improvement,
please [open an issue](https://github.com/jllorencetti/pytest-deadfixtures/issues)
before starting work on a larger change. For small fixes, you can open a pull
request directly.

## Development setup

The project requires Python 3.10 or later and uses [Hatch](https://hatch.pypa.io/)
to manage its development environments. Install Hatch, then clone the repository:

```console
pipx install hatch
git clone https://github.com/jllorencetti/pytest-deadfixtures.git
cd pytest-deadfixtures
```

## Project structure

- `src/pytest_deadfixtures/plugin.py` holds the whole plugin: the command-line
  options, the pytest hooks and the reports. pytest loads it through the
  `pytest11` entry point declared in `pyproject.toml`.
- `src/pytest_deadfixtures/__init__.py` exports the public API, the
  `deadfixtures_ignore` decorator.
- `tests/test_plugin.py` runs the plugin on small generated projects with the
  `pytester` fixture, enabled in `tests/conftest.py`.

## Tests and checks

Run the test suite with coverage:

```console
hatch test --cover
```

To run tests for one Python and pytest version, for example Python 3.13 and
pytest 9.2:

```console
hatch test -i py=3.13 -i pytest=9.2 --cover
```

Check lint and formatting before submitting your changes:

```console
hatch check code
hatch check fmt
```

The CI workflow runs these checks and tests across the supported Python
implementations and pytest versions.

## Documentation

Record user-visible changes under `[Unreleased]` in `CHANGELOG.md`. When a
change affects how the plugin is run or what it reports, also update the usage
skill bundled with the package, in
`src/pytest_deadfixtures/.agents/skills/pytest-deadfixtures/SKILL.md`.

## GitHub Actions

Every action used in `.github/workflows/` is pinned by
`.github/workflows/actions.lock`, managed by the
[`gh actions-lock`](https://gh.io/actions-lockfile) extension:

- After editing a workflow, run `gh actions-lock` and commit the lockfile in the
  same change. Never edit `actions.lock` by hand.
- Check it with `gh actions-lock --verify` (read-only). If a tag moved upstream,
  investigate before running `gh actions-lock --relock`.
- New workflows must declare minimal `permissions` and use
  `persist-credentials: false` on `actions/checkout`.

## Pull requests

- Keep changes focused and explain the user-visible reason for the change.
- Add or update tests when changing behavior.
- Update the README or changelog when the user-facing behavior or supported
  versions change.
- Make sure the tests and checks above pass, and describe the validation in
  your pull request.
