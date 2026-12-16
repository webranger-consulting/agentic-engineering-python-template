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


def test_github_uses_ssh_for_this_computer():
    result = run("gh", "config", "get", "git_protocol")
    assert result.stdout.strip() == "ssh", "GitHub should use SSH on this computer. See SETUP.md, step 2."


def test_ssh_key_is_accepted_by_github():
    result = subprocess.run(
        ["ssh", "-T", "-o", "BatchMode=yes", "git@github.com"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    output = result.stdout + result.stderr
    assert "successfully authenticated" in output, (
        "GitHub did not accept this computer's SSH key. See SETUP.md, step 2.\n" + output
    )


def test_project_is_linked_to_github_over_ssh():
    result = run("git", "remote", "get-url", "origin")
    assert result.returncode == 0, "This folder is not linked to a GitHub repository. See SETUP.md, step 3."
    assert result.stdout.strip().startswith("git@github.com:"), (
        "The project should be linked over SSH (git@github.com:...). See SETUP.md, step 3."
    )


def test_python_is_3_12_or_newer():
    assert sys.version_info >= (3, 12), f"Python 3.12 or newer is needed; this is {sys.version.split()[0]}."
