# New computer setup

This file is for the AI agent. It sets up a computer so it can create, save, and share this project through GitHub. Follow the steps in order.

## Rules for this file

- **Ask the user before every step.** Each step changes the computer or the user's GitHub account. Explain what the step will do, and wait for a yes.
- **The user does the browser sign-in themselves.** Never type or store a password or token for them.
- **Stop if a step fails.** Explain what went wrong in plain English, and do not try workarounds that change security settings.
- **When every step is done, run `pytest`.** The machine checks in `tests/test_machine_setup.py` must pass.
- **Then delete this file** (`SETUP.md`), commit the change with the message "Finish computer setup", and tell the user setup is complete.

## Step 1: GitHub CLI

Check whether the GitHub command line tool (`gh`) is installed by running `gh --version`.

If it is missing, ask the user, then install it:
- **macOS:** `brew install gh`
- **Windows:** `winget install --id GitHub.cli`
- **Linux:** follow the instructions at https://cli.github.com

## Step 2: Sign in to GitHub

Run `gh auth login -p ssh -w`.

This opens a browser. The user signs in and approves. The command also creates an SSH key on this computer and uploads it to GitHub. Ask the user before running it, and wait until they say the browser step is done.

The first time SSH connects to GitHub, it asks the user to confirm GitHub's fingerprint. Ask the user to type `yes` only if the fingerprint matches the one GitHub publishes at https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints. Never accept it without checking.

Check the result with `gh auth status`. It should show a logged-in account.

## Step 3: Create the project repository

Ask the user for a short project name, such as `truck-body-todo`. It may use lowercase letters, numbers, and hyphens only.

Run `gh repo create <project-name> --private --template webranger-consulting/agentic-engineering-python-template --clone`.

This creates a private repository in the user's GitHub account and downloads it to this computer. Work inside the new folder from here on.

## Step 4: Check the setup

In the new project folder, run:

    pip install -r requirements-dev.txt
    pytest

Every test must pass. The machine checks run only on a personal computer. They are skipped on the GitHub servers, which is expected.

## Step 5: Finish

Delete this file, commit the change, and tell the user setup is complete. From now on, follow `CLAUDE.md` for all work on the project.
