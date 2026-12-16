"""Checks that this computer is set up to create, save, and share the project through GitHub.

These run on a personal computer, not on the GitHub servers, so they are skipped when
the CI environment variable is set (GitHub sets it automatically). See SETUP.md.
"""

import os
import shutil
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("CI") == "true",
    reason="Machine checks only run on a personal computer, not on the GitHub servers.",
)


def run(*command: str) -> subprocess.CompletedProcess:
    return subprocess.run(list(command), capture_output=True, text=True, timeout=60)


def test_github_cli_is_installed():
    assert shutil.which("gh"), "The GitHub command line tool (gh) is not installed. See SETUP.md, step 1."


def test_github_cli_is_signed_in():
    result = run("gh", "auth", "status")
    assert result.returncode == 0, f"Not signed in to GitHub. See SETUP.md, step 2.\n{result.stdout}{result.stderr}"


def test_git_can_reach_the_project_on_github():
    result = run("git", "ls-remote", "--exit-code", "origin")
    assert result.returncode == 0, (
        "Git cannot reach this project on GitHub. Check that this folder is linked to a "
        "GitHub repository and that step 2 in SETUP.md is complete.\n" + result.stderr
    )


def test_project_is_linked_to_github():
    result = run("git", "remote", "get-url", "origin")
    assert result.returncode == 0, "This folder is not linked to a GitHub repository. See SETUP.md, step 3."
    assert "github.com" in result.stdout, "The project's origin is not on GitHub. See SETUP.md, step 3."


def test_python_is_3_12_or_newer():
    assert sys.version_info >= (3, 12), f"Python 3.12 or newer is needed; this is {sys.version.split()[0]}."
