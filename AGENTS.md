# Agent instructions

Follow [CONTRIBUTING.md](CONTRIBUTING.md). In addition:

- Leave unrelated changes in the working tree untouched.
- Keep changes minimal and consistent with neighboring code.
- Update `src/pytest_deadfixtures/.agents/skills/pytest-deadfixtures/SKILL.md` whenever a
  change affects how users run the plugin or read its results, including command-line
  options, the report text, exit codes, `deadfixtures_ignore`, and which fixtures are
  reported.
- When a change requires users to change their test suite, CI or command line to keep
  working, now or once a deprecation is removed, such as a removed or renamed option, a
  changed exit code, or a dropped pytest or Python version, update the upgrade skill in
  `src/pytest_deadfixtures/.agents/skills/pytest-deadfixtures-upgrade/SKILL.md`,
  creating it if it does not exist yet. Under a section for the release that introduces
  the change (`Unreleased` until it is published), describe how to find the affected
  usage in the user's project and how to rewrite it, with before and after examples.
  Keep the usage skill describing only the current behavior.
- Run the focused test first (`hatch test tests/test_plugin.py -k <name>`). Before
  finishing, run the full matrix with `hatch test --all`, then `hatch check code` and
  `hatch check fmt`, and report any failure instead of declaring the work done.
- Before committing, have the `code-reviewer` subagent (`.agents/agents/code-reviewer.md`)
  review the change, and fix or report what it finds.
- Release a new version following `.agents/skills/release/SKILL.md`.
- Write commit messages as [Conventional Commits](https://www.conventionalcommits.org/),
  in the imperative and lowercase, with the types the history uses: `feat`, `fix`,
  `docs`, `refactor`, `build`, `ci` and `chore`. Mark breaking changes with `!`, e.g.
  `feat!: require pytest 9 and test supported releases`.
