import subprocess
from pathlib import Path

import pytest

from tools.standards import (
    DEFAULT_FILE,
    check,
    check_latest,
    fetch_rules,
    list_versions,
    newest_version,
    sync,
)

RULES_V1 = "# Rules\n\nAlways write tests.\n"
RULES_V2 = "# Rules\n\nAlways write tests.\nNever merge without approval.\n"
COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
PROJECT_NOTES = "## Project notes\n\nThis project tracks shop jobs.\n"
GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "PATH": "/usr/bin:/bin",
}


def git(path: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(path), *args], check=True, capture_output=True, text=True, env=GIT_ENV
    ).stdout.strip()


def add_version(path: Path, rules: str, tag: str) -> None:
    """Commit the rules text to a local standards repo and tag that commit."""
    (path / "standards").mkdir(exist_ok=True)
    (path / "standards" / "app-agents.md").write_text(rules, encoding="utf-8")
    git(path, "add", ".")
    git(path, "commit", "-q", "-m", tag)
    git(path, "tag", "-a", tag, "-m", tag)


def make_standards_repo(path: Path, rules: str, tag: str) -> None:
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True, env=GIT_ENV)
    add_version(path, rules, tag)


def test_sync_adds_the_shared_rules_when_missing():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    assert "Always write tests." in text
    assert text.endswith(PROJECT_NOTES)


def test_the_header_records_version_and_commit():
    header = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A).splitlines()[0]
    assert "version=v1.0.0" in header
    assert f"commit={COMMIT_A}" in header


def test_a_fresh_sync_passes_the_check():
    assert check(sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)) == []


def test_editing_the_shared_rules_fails_the_check():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    problems = check(text.replace("Always write tests.", "Tests are optional."))
    assert problems and "edited" in problems[0]


def test_sync_keeps_text_outside_the_block():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    assert sync(text, RULES_V1, "v1.0.0", COMMIT_A).endswith(PROJECT_NOTES)


def test_sync_replaces_old_rules_with_new_ones():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    updated = sync(text, RULES_V2, "v2.0.0", COMMIT_B)
    assert "Never merge without approval." in updated
    assert f"commit={COMMIT_A}" not in updated
    assert f"commit={COMMIT_B}" in updated
    assert check(updated) == []


def test_sync_does_not_duplicate_the_block():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    again = sync(text, RULES_V2, "v2.0.0", COMMIT_B)
    assert again.count("<!-- standards:start") == 1
    assert again.count("<!-- standards:end -->") == 1


def test_check_fails_when_the_end_marker_is_missing():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A).replace("<!-- standards:end -->", "")
    assert check(text)


def test_check_fails_when_there_is_no_block():
    assert check(PROJECT_NOTES)


def test_newest_version_compares_numbers_not_text():
    versions = {"v1.9.0": COMMIT_A, "v1.10.0": COMMIT_B}
    assert newest_version(versions) == "v1.10.0"


def test_newest_version_ignores_tags_that_are_not_versions():
    assert newest_version({"v1.0.0": COMMIT_A, "nightly": COMMIT_B}) == "v1.0.0"


def test_newest_version_fails_when_there_are_no_versions():
    with pytest.raises(ValueError):
        newest_version({})


def test_list_versions_reads_tags_from_a_local_standards_repo(tmp_path):
    repo = tmp_path / "standards"
    make_standards_repo(repo, RULES_V1, "v1.0.0")
    add_version(repo, RULES_V2, "v1.1.0")
    versions = list_versions(str(repo))
    assert set(versions) == {"v1.0.0", "v1.1.0"}
    assert newest_version(versions) == "v1.1.0"
    assert versions["v1.1.0"] == git(repo, "rev-parse", "HEAD")


def test_fetch_rules_returns_the_rules_at_a_commit(tmp_path):
    repo = tmp_path / "standards"
    make_standards_repo(repo, RULES_V1, "v1.0.0")
    add_version(repo, RULES_V2, "v1.1.0")
    old_commit = list_versions(str(repo))["v1.0.0"]
    assert fetch_rules(str(repo), old_commit) == RULES_V1


def test_sync_from_a_local_standards_repo_gives_the_newest_rules(tmp_path):
    repo = tmp_path / "standards"
    make_standards_repo(repo, RULES_V1, "v1.0.0")
    add_version(repo, RULES_V2, "v1.1.0")

    versions = list_versions(str(repo))
    newest = newest_version(versions)
    text = sync(PROJECT_NOTES, fetch_rules(str(repo), versions[newest]), newest, versions[newest])
    assert "Never merge without approval." in text
    assert "version=v1.1.0" in text.splitlines()[0]
    assert check(text) == []


def test_check_latest_passes_when_on_the_newest_version():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.1.0", COMMIT_A)
    assert check_latest(text, {"v1.0.0": COMMIT_B, "v1.1.0": COMMIT_A}) == []


def test_check_latest_fails_when_a_newer_version_exists():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    problems = check_latest(text, {"v1.0.0": COMMIT_A, "v1.1.0": COMMIT_B})
    assert problems and "v1.1.0" in problems[0]


def test_this_repository_has_an_intact_shared_block():
    text = Path(DEFAULT_FILE).read_text(encoding="utf-8")
    assert check(text) == [], "CLAUDE.md shared rules were edited locally"
