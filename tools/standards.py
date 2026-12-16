"""Keep the shared agent rules in CLAUDE.md in sync with the standards repo.

The shared rules sit between two marker lines in CLAUDE.md. The start marker
records the standards version (a git tag such as v1.0.0), the full commit that
tag points to, and a SHA-256 hash of the rules. `check` fails if the rules were
edited locally, so every project uses the same rules. `sync` copies a version
in from the standards repo.

Usage:
    python tools/standards.py sync --source PATH --version v1.0.0
    python tools/standards.py check
"""

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

START_RE = re.compile(
    r"^<!-- standards:start version=(?P<version>\S+) commit=(?P<commit>[0-9a-f]{40})"
    r" sha256=(?P<hash>[0-9a-f]{64}) -->$",
    re.MULTILINE,
)
END_MARKER = "<!-- standards:end -->"

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "CLAUDE.md"


def normalize(body: str) -> str:
    """One canonical form of the rules, so the hash ignores stray blank lines."""
    return body.strip("\n") + "\n"


def body_hash(body: str) -> str:
    return hashlib.sha256(normalize(body).encode("utf-8")).hexdigest()


def resolve_tag(standards_file: Path, version: str) -> str:
    """Return the full commit ID that a version tag points to in the standards repo."""
    result = subprocess.run(
        ["git", "-C", str(standards_file.parent), "rev-parse", "--verify", f"{version}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ValueError(f"Tag {version} not found in the standards repo: {result.stderr.strip()}")
    return result.stdout.strip()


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
    """Return a list of problems. An empty list means the shared block is intact."""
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", type=Path, default=DEFAULT_FILE, help="CLAUDE.md to read or update")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_cmd = sub.add_parser("sync", help="copy the shared rules in from the standards repo")
    sync_cmd.add_argument("--source", type=Path, required=True, help="path to standards/app-agents.md")
    sync_cmd.add_argument("--version", required=True, help="standards version tag, such as v1.0.0")

    sub.add_parser("check", help="fail if the shared rules were edited locally")

    args = parser.parse_args(argv)
    text = args.file.read_text(encoding="utf-8")

    if args.command == "sync":
        commit = resolve_tag(args.source, args.version)
        source_body = args.source.read_text(encoding="utf-8")
        args.file.write_text(sync(text, source_body, args.version, commit), encoding="utf-8")
        print(f"Synced shared rules {args.version} ({commit[:7]}) into {args.file}")
        return 0

    problems = check(text)
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("Shared standards block is intact.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
