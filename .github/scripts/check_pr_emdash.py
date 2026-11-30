#!/usr/bin/env python3
"""Fail if a pull request title or body contains an em dash.

The project writes hyphens, not em dashes. Ordinary hyphens and
double-hyphen command flags are allowed. This check looks at the pull
request title and body, not at the changed files.

Run with `make pr-emdash` (CI runs it too). When GITHUB_EVENT_PATH points
at a GitHub pull_request event, the title and body are read from there.
For a local run, pass --title and --body or --body-file, or set PR_TITLE
and PR_BODY / PR_BODY_FILE.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

EM_DASH = "\u2014"
# &mdash; and &#8212; as specified, plus the hex form of the same character.
ENTITY_RE = re.compile(r"&mdash;|&#0*8212;|&#x0*2014;", re.IGNORECASE)

FAIL_MESSAGE = (
    "The pull request title or body contains an em dash "
    "(Unicode U+2014, or the HTML entities &mdash; or &#8212;). "
    "Use a hyphen (-) instead."
)


def contains_em_dash(text: str | None) -> bool:
    if not text:
        return False
    return EM_DASH in text or ENTITY_RE.search(text) is not None


def load_event(path: str | None) -> dict:
    if not path:
        return {}
    event_path = Path(path)
    if not event_path.is_file():
        return {}
    try:
        data = json.loads(event_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def title_and_body_from_event(event: dict) -> tuple[str, str]:
    pr = event.get("pull_request") or {}
    if not isinstance(pr, dict):
        return "", ""
    title = pr.get("title") or ""
    body = pr.get("body") or ""
    return str(title), str(body)


def resolve_title_body(args: argparse.Namespace) -> tuple[str, str]:
    title = args.title if args.title is not None else os.environ.get("PR_TITLE")
    body = args.body if args.body is not None else os.environ.get("PR_BODY")
    body_file = args.body_file or os.environ.get("PR_BODY_FILE")
    if body_file:
        body = Path(body_file).read_text(encoding="utf-8")
    if title is None or body is None:
        event = load_event(os.environ.get("GITHUB_EVENT_PATH"))
        ev_title, ev_body = title_and_body_from_event(event)
        if title is None:
            title = ev_title
        if body is None:
            body = ev_body
    return title or "", body or ""


def check(title: str, body: str) -> list[str]:
    failures = []
    if contains_em_dash(title) or contains_em_dash(body):
        failures.append(FAIL_MESSAGE)
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", help="Pull request title")
    parser.add_argument("--body", help="Pull request body")
    parser.add_argument("--body-file", help="Read the pull request body from this file")
    args = parser.parse_args(argv)
    title, body = resolve_title_body(args)
    failures = check(title, body)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
