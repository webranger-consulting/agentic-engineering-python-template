import subprocess
from pathlib import Path

import pytest

from tools.standards import DEFAULT_FILE, check, resolve_tag, sync

RULES_V1 = "# Rules\n\nAlways write tests.\n"
RULES_V2 = "# Rules\n\nAlways write tests.\nNever merge without approval.\n"
COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
PROJECT_NOTES = "## Project notes\n\nThis project tracks shop jobs.\n"


def make_standards_repo(path: Path, tag: str) -> str:
    """Create a small git repo with one tagged commit; return that commit's ID."""
    path.mkdir()
    env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com", "PATH": "/usr/bin:/bin"}
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True, env=env)
    (path / "app-agents.md").write_text(RULES_V1, encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "."], check=True, env=env)
    subprocess.run(["git", "-C", str(path), "commit", "-q", "-m", "rules"], check=True, env=env)
    subprocess.run(["git", "-C", str(path), "tag", "-a", tag, "-m", tag], check=True, env=env)
    return subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()


def test_sync_adds_the_shared_rules_when_missing():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    assert "Always write tests." in text
    assert text.endswith(PROJECT_NOTES)


def test_the_header_records_version_and_commit():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    header = text.splitlines()[0]
    assert "version=v1.0.0" in header
    assert f"commit={COMMIT_A}" in header


def test_a_fresh_sync_passes_the_check():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    assert check(text) == []


def test_editing_the_shared_rules_fails_the_check():
    text = sync(PROJECT_NOTES, RULES_V1, "v1.0.0", COMMIT_A)
    tampered = text.replace("Always write tests.", "Tests are optional.")
    problems = check(tampered)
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
    assert "version=v2.0.0" in updated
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


def test_resolve_tag_returns_the_commit_the_tag_points_to(tmp_path):
    expected = make_standards_repo(tmp_path / "standards", "v1.0.0")
    assert resolve_tag(tmp_path / "standards" / "app-agents.md", "v1.0.0") == expected


def test_resolve_tag_fails_for_an_unknown_version(tmp_path):
    make_standards_repo(tmp_path / "standards", "v1.0.0")
    with pytest.raises(ValueError, match="v9.9.9"):
        resolve_tag(tmp_path / "standards" / "app-agents.md", "v9.9.9")


def test_this_repository_has_an_intact_shared_block():
    text = Path(DEFAULT_FILE).read_text(encoding="utf-8")
    assert check(text) == [], "CLAUDE.md shared rules were edited locally"
