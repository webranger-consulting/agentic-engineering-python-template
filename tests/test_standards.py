from pathlib import Path

from tools.standards import DEFAULT_FILE, check, sync

RULES_V1 = "# Rules\n\nAlways write tests.\n"
RULES_V2 = "# Rules\n\nAlways write tests.\nNever merge without approval.\n"
COMMIT_A = "a" * 40
COMMIT_B = "b" * 40
PROJECT_NOTES = "## Project notes\n\nThis project tracks shop jobs.\n"


def test_sync_adds_the_shared_rules_when_missing():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    assert "Always write tests." in text
    assert text.endswith(PROJECT_NOTES)


def test_a_fresh_sync_passes_the_check():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    assert check(text) == []


def test_editing_the_shared_rules_fails_the_check():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    tampered = text.replace("Always write tests.", "Tests are optional.")
    problems = check(tampered)
    assert problems and "edited" in problems[0]


def test_sync_keeps_text_outside_the_block():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    assert sync(text, RULES_V1, COMMIT_A).endswith(PROJECT_NOTES)


def test_sync_replaces_old_rules_with_new_ones():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    updated = sync(text, RULES_V2, COMMIT_B)
    assert "Never merge without approval." in updated
    assert COMMIT_A not in updated
    assert COMMIT_B in updated
    assert check(updated) == []


def test_sync_does_not_duplicate_the_block():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A)
    again = sync(text, RULES_V2, COMMIT_B)
    assert again.count("<!-- standards:start") == 1
    assert again.count("<!-- standards:end -->") == 1


def test_check_fails_when_the_end_marker_is_missing():
    text = sync(PROJECT_NOTES, RULES_V1, COMMIT_A).replace("<!-- standards:end -->", "")
    assert check(text)


def test_check_fails_when_there_is_no_block():
    assert check(PROJECT_NOTES)


def test_this_repository_has_an_intact_shared_block():
    text = Path(DEFAULT_FILE).read_text(encoding="utf-8")
    assert check(text) == [], "CLAUDE.md shared rules were edited locally"
