"""Keep the shared agent rules in CLAUDE.md in sync with the standards repo.

The shared rules sit between two marker lines in CLAUDE.md. The start marker
records the standards version (a git tag such as v1.2.0), the commit that tag
points to, and a SHA-256 hash of the rules.

- `sync` copies the newest standards version into CLAUDE.md.
- `check` fails if the shared rules were edited locally (works offline).
- `check --latest` also fails if CLAUDE.md is not on the newest version (needs internet).

Usage:
    python tools/standards.py sync                  # newest version from GitHub
    python tools/standards.py sync --source PATH    # a local standards checkout (for development)
    python tools/standards.py check
    python tools/standards.py check --latest
"""

import argparse
import hashlib
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

STANDARDS_REPO = "https://github.com/webranger-consulting/agentic-standards.git"
RAW_RULES_URL = (
    "https://raw.githubusercontent.com/webranger-consulting/agentic-standards/{commit}/standards/app-agents.md"
)
RULES_PATH = "standards/app-agents.md"

START_RE = re.compile(
    r"^<!-- standards:start version=(?P<version>\S+) commit=(?P<commit>[0-9a-f]{40})"
    r" sha256=(?P<hash>[0-9a-f]{64}) -->$",
    re.MULTILINE,
)
END_MARKER = "<!-- standards:end -->"
VERSION_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "CLAUDE.md"


class NetworkError(RuntimeError):
    """The standards repo could not be reached."""


def normalize(body: str) -> str:
    """One canonical form of the rules, so the hash ignores stray blank lines."""
    return body.strip("\n") + "\n"


def body_hash(body: str) -> str:
    return hashlib.sha256(normalize(body).encode("utf-8")).hexdigest()


def list_versions(source: str) -> dict[str, str]:
    """Return {version tag: commit} for every vX.Y.Z tag in the standards repo or a local checkout."""
    try:
        result = subprocess.run(
            ["git", "ls-remote", "--tags", source],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise NetworkError(str(error)) from error
    if result.returncode != 0:
        raise NetworkError(result.stderr.strip() or "git ls-remote failed")

    versions: dict[str, str] = {}
    for line in result.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith("refs/tags/"):
            continue
        name = ref[len("refs/tags/") :]
        peeled = name.endswith("^{}")
        name = name[: -len("^{}")] if peeled else name
        if VERSION_RE.match(name):
            # For annotated tags, the peeled line (^{}) holds the commit the tag points to.
            if peeled or name not in versions:
                versions[name] = sha
    return versions


def newest_version(versions: dict[str, str]) -> str:
    """Return the highest vX.Y.Z version, comparing numbers (so v1.10.0 is newer than v1.9.0)."""
    candidates = [v for v in versions if VERSION_RE.match(v)]
    if not candidates:
        raise ValueError("No version tags (such as v1.0.0) found in the standards repo.")
    return max(candidates, key=lambda v: tuple(int(p) for p in VERSION_RE.match(v).groups()))


def fetch_rules(source: str, commit: str) -> str:
    """Return the shared rules text as it was at a specific commit."""
    if source == STANDARDS_REPO or source.startswith("https://"):
        url = RAW_RULES_URL.format(commit=commit)
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return response.read().decode("utf-8")
        except OSError as error:
            raise NetworkError(str(error)) from error
    result = subprocess.run(
        ["git", "-C", source, "show", f"{commit}:{RULES_PATH}"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ValueError(f"Could not read {RULES_PATH} at {commit}: {result.stderr.strip()}")
    return result.stdout


def render_block(body: str, version: str, commit: str) -> str:
    body = normalize(body)
    return (
        f"<!-- standards:start version={version} commit={commit} sha256={body_hash(body)} -->\n"
        f"{body}"
        f"{END_MARKER}\n"
    )


def sync(text: str, source_body: str, version: str, commit: str) -> str:
    """Return CLAUDE.md text with the shared block replaced (or added at the top)."""
    block = render_block(source_body, version, commit)
    start = START_RE.search(text)
    if start is None:
        return block + "\n" + text
    end = text.find(END_MARKER, start.end())
    if end == -1:
        raise ValueError("start marker found but no end marker; fix CLAUDE.md by hand")
    end_line_stop = text.find("\n", end)
    end_line_stop = len(text) if end_line_stop == -1 else end_line_stop + 1
    return text[: start.start()] + block + text[end_line_stop:]


def check(text: str) -> list[str]:
    """Return a list of problems with the shared block. Empty means it is intact."""
    start = START_RE.search(text)
    if start is None:
        return ["CLAUDE.md has no shared standards block; run `python tools/standards.py sync`."]
    end = text.find(END_MARKER, start.end())
    if end == -1:
        return ["The shared standards block has no end marker."]
    body = text[start.end() + 1 : end]
    if body_hash(body) != start.group("hash"):
        return [
            "The shared standards block was edited in this project. Those rules must "
            "not be changed here. Move any project-specific rules below the block, then "
            "run `python tools/standards.py sync` to restore the shared rules."
        ]
    return []


def check_latest(text: str, versions: dict[str, str]) -> list[str]:
    """Return a problem if CLAUDE.md is not on the newest standards version."""
    start = START_RE.search(text)
    if start is None:
        return ["CLAUDE.md has no shared standards block."]
    newest = newest_version(versions)
    if start.group("version") != newest:
        return [
            f"This project uses shared standards {start.group('version')}, but {newest} is "
            f"the newest. Run `python tools/standards.py sync` and commit the result."
        ]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="CLAUDE.md to read or update")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_cmd = sub.add_parser("sync", help="copy the newest shared rules into CLAUDE.md")
    sync_cmd.add_argument("--source", default=STANDARDS_REPO, help="standards repo URL or local checkout")

    check_cmd = sub.add_parser("check", help="fail if the shared rules were edited locally")
    check_cmd.add_argument("--latest", action="store_true", help="also fail if not on the newest version")

    args = parser.parse_args(argv)
    text = args.file.read_text(encoding="utf-8")

    if args.command == "sync":
        versions = list_versions(args.source)
        version = newest_version(versions)
        commit = versions[version]
        body = fetch_rules(args.source, commit)
        args.file.write_text(sync(text, body, version, commit), encoding="utf-8")
        print(f"Synced shared rules {version} ({commit[:7]}) into {args.file}")
        return 0

    problems = check(text)
    if args.latest:
        problems += check_latest(text, list_versions(STANDARDS_REPO))
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("Shared standards block is intact" + (" and on the newest version." if args.latest else "."))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
