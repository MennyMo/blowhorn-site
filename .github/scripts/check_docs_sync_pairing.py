#!/usr/bin/env python3
"""Fail if a pull request edits content/en/docs/ without a paired product PR.

The published docs under content/en/docs/ are overwritten by the product
docs sync from blowhorn-ai/blowhorn after each public release. A change
only on this site is lost unless the matching docs change lands in the
product repository too (or the author sets the site-only label).

A pull request passes when any of these is true:
  - it does not change a path under content/en/docs/
  - it has the site-only label
  - its body links a blowhorn-ai/blowhorn pull request (a full URL such as
    https://github.com/blowhorn-ai/blowhorn/pull/123, or shorthand such as
    blowhorn-ai/blowhorn#123 or blowhorn#123 when that clearly means that
    repository)
  - it is the official docs-sync pull request (head branch docs-sync, and
    the body names a blowhorn-ai/blowhorn@ source)

Run with `make pr-docs-sync` (CI runs it too). In GitHub Actions the
script reads GITHUB_EVENT_PATH and diffs PR_BASE_SHA...PR_HEAD_SHA.
Locally, pass --paths-file, --body-file, --labels, and --head-ref.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DOCS_PREFIX = "content/en/docs"
SITE_ONLY_LABEL = "site-only"
DOCS_SYNC_BRANCH = "docs-sync"

# Full GitHub pull request URL, optional trailing slash or fragment.
PR_URL_RE = re.compile(
    r"https://github\.com/blowhorn-ai/blowhorn/pull/\d+(?:/?(?:[#?].*)?)?",
    re.IGNORECASE,
)
# Explicit owner/repo#n shorthand.
REPO_SHORTHAND_RE = re.compile(r"blowhorn-ai/blowhorn#\d+", re.IGNORECASE)
# Bare blowhorn#n, but not blowhorn-site#n or otherorg/blowhorn#n.
BARE_SHORTHAND_RE = re.compile(r"(?<![A-Za-z0-9._/-])blowhorn#\d+")

FAIL_MESSAGE = """This pull request changes files under content/en/docs/. Those pages are overwritten by the product docs sync from blowhorn-ai/blowhorn after each public release, so a site-only edit will be lost.

Link a matching docs pull request in blowhorn-ai/blowhorn in this pull request body (a full URL such as https://github.com/blowhorn-ai/blowhorn/pull/123, or shorthand such as blowhorn-ai/blowhorn#123 or blowhorn#123), or add the site-only label if this change is intentionally only on the site."""


def docs_paths(paths: list[str]) -> list[str]:
    found = []
    for raw in paths:
        path = raw.replace("\\", "/").strip()
        if not path:
            continue
        if path == DOCS_PREFIX or path.startswith(DOCS_PREFIX + "/"):
            found.append(path)
    return found


def has_site_only_label(labels: list[str]) -> bool:
    return SITE_ONLY_LABEL in labels


def has_matching_blowhorn_pr(body: str | None) -> bool:
    if not body:
        return False
    return (
        PR_URL_RE.search(body) is not None
        or REPO_SHORTHAND_RE.search(body) is not None
        or BARE_SHORTHAND_RE.search(body) is not None
    )


def is_official_docs_sync(head_ref: str | None, body: str | None) -> bool:
    if (head_ref or "") != DOCS_SYNC_BRANCH:
        return False
    return "blowhorn-ai/blowhorn@" in (body or "")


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


def event_pr(event: dict) -> dict:
    pr = event.get("pull_request") or {}
    return pr if isinstance(pr, dict) else {}


def labels_from_event(event: dict) -> list[str]:
    names = []
    for item in event_pr(event).get("labels") or []:
        if isinstance(item, dict) and item.get("name"):
            names.append(str(item["name"]))
        elif isinstance(item, str):
            names.append(item)
    return names


def changed_paths_from_git(repo: Path, base_sha: str, head_sha: str) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), "diff", "--name-only", "-z", f"{base_sha}...{head_sha}"],
        check=True,
        capture_output=True,
    )
    return [p.decode("utf-8") for p in result.stdout.split(b"\0") if p]


def parse_labels(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.replace("\n", ",").split(",") if part.strip()]


def resolve_inputs(args: argparse.Namespace) -> tuple[list[str], str, list[str], str]:
    event = load_event(os.environ.get("GITHUB_EVENT_PATH"))
    pr = event_pr(event)

    body = args.body if args.body is not None else os.environ.get("PR_BODY")
    body_file = args.body_file or os.environ.get("PR_BODY_FILE")
    if body_file:
        body = Path(body_file).read_text(encoding="utf-8")
    if body is None:
        body = pr.get("body") or ""

    labels = list(args.labels) if args.labels else parse_labels(os.environ.get("PR_LABELS"))
    if not labels:
        labels = labels_from_event(event)

    head_ref = args.head_ref if args.head_ref is not None else os.environ.get("PR_HEAD_REF")
    if head_ref is None:
        head_ref = (pr.get("head") or {}).get("ref") or ""

    if args.paths_file or os.environ.get("PR_PATHS_FILE"):
        paths_file = args.paths_file or os.environ.get("PR_PATHS_FILE")
        paths = [
            line.strip()
            for line in Path(paths_file).read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        return paths, body or "", labels, head_ref or ""

    if args.paths:
        return list(args.paths), body or "", labels, head_ref or ""

    base_sha = args.base_sha or os.environ.get("PR_BASE_SHA") or (pr.get("base") or {}).get("sha")
    head_sha = args.head_sha or os.environ.get("PR_HEAD_SHA") or (pr.get("head") or {}).get("sha")
    repo = Path(args.repo or os.environ.get("GITHUB_WORKSPACE") or ".")
    if not base_sha or not head_sha:
        raise SystemExit(
            "error: pass --paths, --paths-file, or PR_BASE_SHA and PR_HEAD_SHA "
            "(or a pull_request event with those SHAs)."
        )
    return changed_paths_from_git(repo, base_sha, head_sha), body or "", labels, head_ref or ""


def check(paths: list[str], body: str, labels: list[str], head_ref: str) -> list[str]:
    changed = docs_paths(paths)
    if not changed:
        return []
    if has_site_only_label(labels):
        return []
    if is_official_docs_sync(head_ref, body):
        return []
    if has_matching_blowhorn_pr(body):
        return []
    listed = "\n".join(f"- {path}" for path in changed)
    return [f"{FAIL_MESSAGE}\n\nChanged:\n{listed}"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="*", help="Changed paths (skips git diff)")
    parser.add_argument("--paths-file", help="File of changed paths, one per line")
    parser.add_argument("--body", help="Pull request body")
    parser.add_argument("--body-file", help="Read the pull request body from this file")
    parser.add_argument("--labels", nargs="*", default=None, help="Pull request label names")
    parser.add_argument("--head-ref", help="Pull request head branch name")
    parser.add_argument("--base-sha", help="Base commit SHA for git diff")
    parser.add_argument("--head-sha", help="Head commit SHA for git diff")
    parser.add_argument("--repo", help="Git checkout to diff (default: cwd)")
    args = parser.parse_args(argv)
    try:
        paths, body, labels, head_ref = resolve_inputs(args)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or b"").decode("utf-8", "replace").strip()
        print(f"error: git diff failed: {detail}", file=sys.stderr)
        return 2
    failures = check(paths, body, labels, head_ref)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
