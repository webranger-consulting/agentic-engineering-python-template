from pathlib import Path

import pytest

from tools.standards import DEFAULT_FILE, NetworkError, STANDARDS_REPO, check_latest, list_versions


def test_this_repository_uses_the_newest_shared_standards():
    try:
        versions = list_versions(STANDARDS_REPO)
    except NetworkError as error:
        pytest.skip(f"Cannot reach the standards repo, so the version check was not run: {error}")

    text = Path(DEFAULT_FILE).read_text(encoding="utf-8")
    assert check_latest(text, versions) == [], "Run `python tools/standards.py sync` and commit the result"
