#!/usr/bin/env python3
"""Dispatch Product CI for the product master tip when it has no run yet.

A developer-id cut skips its own Linux gates (about 40 minutes) when a green
Product CI run already names the cut's parent commit (reuse_linux_gates.py).
Nothing started that run before the cut, so every cut paid for the gates in
series. This runs on a schedule, reads the private product's master tip with
the read-only source token and dispatches product-ci.yml for it, so by the time
someone cuts, the run is done or under way.

It dispatches only when all of these hold, and otherwise says why it did not:

  1. The tip is a full SHA and its commit is at least SETTLE_MINUTES old, so a
     burst of merges is gated once, on the last one.
  2. No Product CI run (workflow_dispatch on master, run name "Product CI <sha>")
     for the tip is queued, running, green or red. A red run is left red: this
     never retries a failure on its own. A cancelled run is dispatched again.
  3. Fewer than MAX_ACTIVE Product CI runs are queued or running.

Facts come from the GitHub API only. Output is fixed lines with short SHAs; no
product text is read or printed.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request

PRODUCT_REPO = "blowhorn-ai/blowhorn"
SITE_REPO = "blowhorn-ai/blowhorn-site"
WORKFLOW_FILE = "product-ci.yml"
TITLE_PREFIX = "Product CI "
SETTLE_MINUTES = 10
MAX_ACTIVE = 2
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class Skip(Exception):
    """A fixed reason nothing is dispatched. Never carries private text."""


def call(url: str, token: str, body: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "blowhorn-site-product-ci-tip",
    }
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        raise Skip(f"API call failed (HTTP {error.code})") from None
    except (urllib.error.URLError, TimeoutError, ValueError):
        raise Skip("API call failed") from None


def parse_time(stamp: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def decide(tip: str, committed_at: str, runs: list, now: datetime.datetime):
    """Return (dispatch, reason). `runs` are Product CI workflow runs on master."""
    if not SHA_RE.match(tip):
        return False, "product tip is not a full commit SHA"
    age = now - parse_time(committed_at)
    if age < datetime.timedelta(minutes=SETTLE_MINUTES):
        return False, f"tip {tip[:12]} is under {SETTLE_MINUTES} minutes old; waiting for the merges to settle"
    title = f"{TITLE_PREFIX}{tip}"
    for run in runs:
        if run.get("display_title") != title:
            continue
        if run.get("status") != "completed":
            return False, f"tip {tip[:12]} already has Product CI run {run.get('id')} ({run.get('status')})"
        if run.get("conclusion") in ("success", "failure"):
            return False, f"tip {tip[:12]} already has Product CI run {run.get('id')} ({run.get('conclusion')})"
    active = [
        run for run in runs
        if str(run.get("display_title", "")).startswith(TITLE_PREFIX) and run.get("status") in ("queued", "in_progress", "waiting", "pending")
    ]
    if len(active) >= MAX_ACTIVE:
        return False, f"{len(active)} Product CI runs are already active"
    return True, f"tip {tip[:12]} has no Product CI run"


def main() -> int:
    product_token = os.environ.get("PRODUCT_TOKEN", "")
    site_token = os.environ.get("SITE_TOKEN", "")
    try:
        commit = call(f"https://api.github.com/repos/{PRODUCT_REPO}/commits/master", product_token)
        tip = commit.get("sha") or ""
        committed_at = ((commit.get("commit") or {}).get("committer") or {}).get("date") or ""
        if not committed_at:
            raise Skip("product tip has no commit date")
        runs = call(
            f"https://api.github.com/repos/{SITE_REPO}/actions/workflows/{WORKFLOW_FILE}/runs"
            "?event=workflow_dispatch&branch=master&per_page=100",
            site_token,
        ).get("workflow_runs") or []
        dispatch, reason = decide(tip, committed_at, runs, datetime.datetime.now(datetime.timezone.utc))
        print(f"product-ci-tip: {'dispatch' if dispatch else 'skip'} ({reason})")
        if dispatch:
            call(
                f"https://api.github.com/repos/{SITE_REPO}/actions/workflows/{WORKFLOW_FILE}/dispatches",
                site_token,
                {"ref": "master", "inputs": {"ref": tip}},
            )
            print(f"product-ci-tip: dispatched {WORKFLOW_FILE} for {tip[:12]}")
    except Skip as why:
        print(f"product-ci-tip: skip ({why})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
