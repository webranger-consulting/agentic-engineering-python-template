# Project name

Describe what this app does and who uses it.

## How this project stays reliable

- **Automated tests:** every change must come with automated tests to check the app's behavior. Run them with `pytest`.
- **GitHub checks** run the same tests automatically on every change. A failing check means the change should not go live.
- **Shared AI rules:** the rules at the top of `CLAUDE.md` come from a shared standards repo. To update them, run `python tools/standards.py sync`. It copies the newest version from GitHub. The tests fail if anyone edits them locally, or if this project is not on the newest version.

## Running the tests

1. Install Python (version 3.12 or newer) from python.org.
2. Open a terminal in this folder.
3. Run `pip install -r requirements-dev.txt`.
4. Run `pytest`.
