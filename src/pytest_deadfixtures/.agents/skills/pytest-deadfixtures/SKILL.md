---
name: pytest-deadfixtures
description: Official pytest-deadfixtures usage guidance. Use when finding or removing unused pytest fixtures with --dead-fixtures, looking for duplicated fixtures with --dup-fixtures, excluding fixtures with deadfixtures_ignore and --show-ignored-fixtures, running the check in CI, or troubleshooting its reports and exit codes.
---

# pytest-deadfixtures

Official pytest-deadfixtures skill for running the plugin and acting on its
reports in a project's test suite.

Use this skill when working on a project where `pytest-deadfixtures` is
already installed. It describes how to use the plugin and read its results; do
not modify the pytest-deadfixtures library itself unless the user asks to
change the library.

## Quick Reference

- `pytest --dead-fixtures`: collects the tests without running them, lists the
  fixtures no collected test uses, and exits with code 11 when it lists any, 0
  otherwise. On collection errors, it skips the report and exits with pytest's
  collection-error code (2 by default, 1 with
  `--continue-on-collection-errors`). See [Unused fixtures](#unused-fixtures).
- `pytest --dead-fixtures -v`: also prints each unused fixture's docstring.
- `pytest --dead-fixtures --show-ignored-fixtures`: also lists the fixtures
  excluded with `@deadfixtures_ignore`. See [Ignoring fixtures](#ignoring-fixtures).
- `pytest --dup-fixtures`: runs the tests normally and, if they all pass, lists
  pairs of fixtures that returned equal values. It never changes the exit code.
  See [Duplicated fixtures](#duplicated-fixtures).
- Requires pytest 9.0 or later and Python 3.10 or later. The plugin registers
  itself through the `pytest11` entry point: installing it is enough, nothing
  goes in `conftest.py` or `pytest_plugins`.

## Installation

Install it in the same environment as pytest, usually as a development
dependency:

```console
pip install pytest-deadfixtures
```

`pytest --help` lists the options under the `deadfixtures` group when the
plugin is loaded.

## Unused fixtures

```console
pytest --dead-fixtures
```

The run collects the tests and exits before running them. When some fixtures
are unused, it prints (the first line is empty):

```text

Hey there, I believe the following 3 fixture(s) are not being used:
Fixture name: unused_fixture, location: tests/conftest.py:11
Fixture name: overridden, location: tests/conftest.py:41
Fixture name: only_dynamic, location: tests/conftest.py:46

no tests ran in 0.01s
```

and exits with code 11. When every fixture is used, it prints:

```text

Cool, every declared fixture is being used.

no tests ran in 0.00s
```

and exits with code 0.

When test collection fails, the plugin skips the fixture report, leaves
pytest's collection error output in place, and exits with code 2 (or 1 when
`--continue-on-collection-errors` is passed).

- Each line is `Fixture name: <name>, location: <path>:<line>`. The path is
  relative to the current directory, and the line is the first line of the
  fixture's definition, decorators included.
- Lines are sorted as text by `<path>:<line>`, so `conftest.py:11` comes
  before `conftest.py:6`.
- The same name can appear more than once: each definition (another conftest,
  module or class) is checked separately.
- With `-v`, each fixture's docstring follows its line, indented by four
  spaces.
- Normal pytest options apply. Collection options change the result: only the
  collected tests count as users, so `pytest --dead-fixtures tests/unit` or
  `-k`/`-m` selections report fixtures used only by the tests left out. Run it
  on the whole suite before removing anything.

### What counts as used

A fixture is used when a collected test needs it, directly or through other
fixtures:

- an argument of a test function or method;
- requested by another fixture that a test needs (a chain of fixtures that no
  test reaches is reported whole);
- `autouse=True` fixtures in scope of a test;
- `@pytest.mark.usefixtures("name")`;
- `@pytest.mark.parametrize(..., indirect=True)` arguments;
- a fixture name passed as a string value to `parametrize`, as in
  `@pytest.mark.parametrize("name", ["my_fixture"])` for tests that call
  `request.getfixturevalue(name)`.

Never reported: fixtures from pytest itself, from installed packages (paths
containing `site-packages` or `dist-packages`), from modules whose name starts
with `pytest_` (including local plugin modules such as
`pytest_local_fixtures.py`), and fixtures marked with `@deadfixtures_ignore`.

### Known false positives

Check each reported fixture before deleting it. These are reported although
they are used:

- Fixtures only requested dynamically with `request.getfixturevalue("name")`,
  when the name is not a `parametrize` string value, including names read from
  `params=` of another fixture.
- An overridden fixture whose override requests it under the same name (a
  `conftest.py` fixture `db` overridden by `def db(db): ...` in a sub-directory):
  only the closest definition counts as used, so the outer one is reported.
- Fixtures used only by tests that were not collected: deselected by `-k`,
  `-m` or the given paths, skipped at collection with
  `pytest.skip(allow_module_level=True)`, or in files outside `testpaths` or
  not matching `python_files`.
- Fixtures used only by doctests, or by test items from other plugins that do
  not use pytest's fixture system.

### Acting on the report

1. Make sure the run collected the whole suite without errors.
2. For each reported fixture, search the project for its name (string
   references included, such as `getfixturevalue`, `usefixtures` in
   configuration, or other repositories that import the conftest as a plugin).
3. Delete the fixtures that are really unused, then run the tests and
   `pytest --dead-fixtures` again: removing a fixture can make the fixtures it
   requested unused too.
4. Keep the ones that are used in ways the plugin cannot see, or kept on
   purpose (for example, fixtures shared with other projects through a plugin
   module), and mark them with `@deadfixtures_ignore`.

## Ignoring fixtures

```python
import pytest

from pytest_deadfixtures import deadfixtures_ignore


@pytest.fixture
@deadfixtures_ignore
def intentionally_unused_fixture():
    return "something"
```

Put `@deadfixtures_ignore` below `@pytest.fixture`, so it marks the original
function: above it, the mark is lost and the fixture is still reported.
Ignored fixtures are never reported as unused. To list them, add
`--show-ignored-fixtures` to `--dead-fixtures`; they appear after the report,
with the same line format:

```text

Ignored fixture(s) 1:
Fixture name: ignored_fixture, location: tests/conftest.py:30
```

The ignored list does not change the exit code, and is not printed when there
are no ignored fixtures. `--show-ignored-fixtures` does nothing without
`--dead-fixtures`.

## Duplicated fixtures

```console
pytest --dup-fixtures
```

This runs the tests as usual. After a passing session, it compares the values
returned by the fixtures that ran and prints each pair that looks the same,
after the test progress:

```text
test_ok.py ..                                                            [100%]

You may have some duplicate fixtures:
Fixture name: settings, location: test_ok.py:9
Fixture name: other_settings, location: test_ok.py:14
```

- Two fixtures match when their values have the same type and are equal:
  objects with a `__dict__` are compared by their attributes, functions by
  identity, other values with `==`. Fixtures in the same location are never
  paired.
- Fixtures whose value is falsy (`None`, `0`, `""`, empty containers) are never
  compared, nor fixtures that did not run.
- Nothing is printed when no pair matches, or when the session failed (failed
  tests or errors).
- The exit code is the test run's; `--dup-fixtures` never fails the run.
- It keeps every fixture value alive until the end of the session, so memory
  use grows on large suites. Without the option, values are not kept.
- `--dup-fixtures` together with `--dead-fixtures` runs only the dead-fixture
  check.

Treat the report as a hint: equal values do not mean equal behavior (setup,
teardown, scope and side effects may differ). Read both fixtures before
merging them.

## CI usage

`--dead-fixtures` collects without running tests. Collection errors skip the
report and fail the step with pytest's collection-error exit code (2 by
default, 1 with `--continue-on-collection-errors`), and exit code 11 fails
the step when unused fixtures are found:

```yaml
- run: pytest
- run: pytest --dead-fixtures
```

Keep the same configuration, paths and markers as the normal run, so the same
tests are collected. To add the check to a suite that already has unused
fixtures, clean them up or mark the ones to keep with `@deadfixtures_ignore`
first.

`--dup-fixtures` is an exploratory tool: run it locally rather than in CI,
where it only adds memory use and never fails.

## Troubleshooting

- `pytest: error: unrecognized arguments: --dead-fixtures`: the plugin is not
  installed in the environment that runs pytest, or plugin autoloading is
  disabled (`PYTEST_DISABLE_PLUGIN_AUTOLOAD`); then pass
  `-p pytest_deadfixtures.plugin`.
- A fixture is reported but used: see
  [Known false positives](#known-false-positives).
- An unused fixture is not reported: check whether it lives in a module named
  `pytest_*`, in an installed package, is marked with `@deadfixtures_ignore`,
  or is `autouse`.

For the complete reference, consult the installed package's README and source.
