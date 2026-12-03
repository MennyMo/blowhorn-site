#!/usr/bin/env python3
"""Decide whether a developer-id cut may reuse an earlier green Product CI run.

A cut commit is the product master tip plus one release commit that only bumps
versions. When that parent commit already has a green Product CI run in this
repository, running the three Linux gates again on the cut commit proves
nothing new. This script says "reuse" only when all of these hold, and says
"run" (the safe default) on any doubt, error or missing evidence:

  1. The cut commit has exactly one parent.
  2. The files that differ from the parent are all in ALLOWED_PATHS, and for
     the two version files every changed line is the "version" field.
  3. This repository has a successful, completed Product CI run (product-ci.yml,
     started by workflow_dispatch on master) named for the parent commit, whose
     jobs all succeeded and number EXPECTED_JOBS.
  4. product-ci.yml at that run's commit is byte-identical (same blob) to the
     one in the commit running this cut, so the gates are the same gates.

Facts come from the GitHub API. Nothing is read from the product's own text.
The result is written to GITHUB_OUTPUT as reuse=true|false plus a fixed reason.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request

PRODUCT_REPO = "blowhorn-ai/blowhorn"
SITE_REPO = "blowhorn-ai/blowhorn-site"
WORKFLOW_FILE = "product-ci.yml"
WORKFLOW_PATH = f".github/workflows/{WORKFLOW_FILE}"
EXPECTED_JOBS = 3

# What release-mac.mjs --prepare-release commits: the desktop version, the
# extension manifest version, and the authored What's new digest.
VERSION_FILES = ("desktop/package.json", "extension/manifest.json")
DIGEST_FILE = "desktop/src/shared/whats-new.json"
ALLOWED_PATHS = frozenset(VERSION_FILES) | {DIGEST_FILE}

SHA_RE = re.compile(r"^[0-9a-f]{40}$")
VERSION_LINE_RE = re.compile(r'^[+-]\s*"version"\s*:\s*"[^"]*",?\s*$')


class Decline(Exception):
    """A fixed reason the gates must run. Never carries private text."""


def api_get(url: str, token: str):
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "blowhorn-site-build-dmg",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raise Decline(f"API read failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise Decline("API read failed") from None


def patch_changes_only_version(patch: str) -> bool:
    changed = [
        line for line in patch.splitlines()
        if line[:1] in "+-" and not line.startswith(("+++", "---"))
    ]
    return bool(changed) and all(VERSION_LINE_RE.match(line) for line in changed)


def check_bump_only(ref: str, product_token: str, get=api_get) -> str:
    """Return the parent SHA when ref is a version-bump-only child of it."""
    commit = get(f"https://api.github.com/repos/{PRODUCT_REPO}/commits/{ref}", product_token)
    if commit.get("sha") != ref:
        raise Decline("cut commit did not resolve to itself")
    parents = commit.get("parents") or []
    if len(parents) != 1:
        raise Decline("cut commit does not have exactly one parent")
    parent = parents[0].get("sha")
    if not isinstance(parent, str) or not SHA_RE.match(parent):
        raise Decline("parent is not a full commit SHA")
    compare = get(
        f"https://api.github.com/repos/{PRODUCT_REPO}/compare/{parent}...{ref}?per_page=100",
        product_token,
    )
    if compare.get("status") != "ahead" or compare.get("ahead_by") != 1 or compare.get("behind_by") != 0:
        raise Decline("cut commit is not one commit ahead of its parent")
    files = compare.get("files")
    total = (compare.get("total_commits"), len(files or []))
    if not files or total[0] != 1 or len(files) >= 100:
        raise Decline("changed file list is empty or incomplete")
    for entry in files:
        name = entry.get("filename")
        if name not in ALLOWED_PATHS or entry.get("status") != "modified" or entry.get("previous_filename"):
            raise Decline("a changed path is outside the version-bump allowlist")
        if name in VERSION_FILES and not patch_changes_only_version(entry.get("patch") or ""):
            raise Decline("a version file changed more than its version field")
    return parent


def check_green_run(parent: str, site_token: str, site_sha: str, get=api_get) -> int:
    """Return the id of a green Product CI run for parent, or decline."""
    runs = get(
        f"https://api.github.com/repos/{SITE_REPO}/actions/workflows/{WORKFLOW_FILE}/runs"
        "?event=workflow_dispatch&status=completed&branch=master&per_page=100",
        site_token,
    ).get("workflow_runs") or []
    title = f"Product CI {parent}"
    for run in runs:
        if run.get("display_title") != title or run.get("conclusion") != "success":
            continue
        if run.get("path") != WORKFLOW_PATH or run.get("head_branch") != "master":
            continue
        run_sha = run.get("head_sha")
        if not isinstance(run_sha, str) or not SHA_RE.match(run_sha) or not run.get("id"):
            continue
        jobs = get(
            f"https://api.github.com/repos/{SITE_REPO}/actions/runs/{run['id']}/jobs?per_page=100",
            site_token,
        ).get("jobs") or []
        if len(jobs) != EXPECTED_JOBS or any(job.get("conclusion") != "success" for job in jobs):
            continue
        then = get(f"https://api.github.com/repos/{SITE_REPO}/contents/{WORKFLOW_PATH}?ref={run_sha}", site_token)
        now = get(f"https://api.github.com/repos/{SITE_REPO}/contents/{WORKFLOW_PATH}?ref={site_sha}", site_token)
        if not then.get("sha") or then.get("sha") != now.get("sha"):
            continue
        return int(run["id"])
    raise Decline("no green Product CI run for the parent commit with the current gates")


def decide(ref: str, product_token: str, site_token: str, site_sha: str, get=api_get):
    if not SHA_RE.match(ref) or not SHA_RE.match(site_sha):
        return False, "ref is not a full commit SHA", None
    try:
        parent = check_bump_only(ref, product_token, get)
        run_id = check_green_run(parent, site_token, site_sha, get)
    except Decline as why:
        return False, str(why), None
    return True, f"parent {parent[:12]} has green Product CI run {run_id}", run_id


def main() -> int:
    reuse, reason, run_id = decide(
        os.environ.get("IN_REF", ""),
        os.environ.get("PRODUCT_TOKEN", ""),
        os.environ.get("SITE_TOKEN", ""),
        os.environ.get("SITE_SHA", ""),
    )
    print(f"reuse-linux-gates: {'reuse' if reuse else 'run'} ({reason})")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as handle:
            handle.write(f"reuse={'true' if reuse else 'false'}\n")
            if run_id:
                handle.write(f"run_id={run_id}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
