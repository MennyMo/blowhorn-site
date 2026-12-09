#!/usr/bin/env python3
"""Fail on a download URL in the built site that can 404 or serve the wrong file.

First, a /releases/latest/download URL: blowhorn-ai/blowhorn-site also
publishes blowhorn-axi releases, and GitHub's "latest" release is whichever
stable release was created most recently, so
/releases/latest/download/Blowhorn-mac.dmg 404s or serves the wrong file
whenever an axi release is newer. Every download URL is built from the
pinned version in data/download.json instead (docs/distribution.md).

It also fails on a release URL for the fixed-name Blowhorn-mac.dmg: a browser
saves the file under the URL's last segment, so the site links the versioned
Blowhorn-<version>-mac-universal.dmg and the download carries its version.

And it fails on a release URL for a Windows installer (any .exe, or its
.sha256) unless data/download.json records the Windows preview (its optional
`windows` field, written only when release v<version> carries the installer)
and the URL is exactly that release's Blowhorn-<version>-x64-setup.exe, so a
page never links an installer that is not on the pinned release.

Reads every built .html, .js, .json and .xml file, so JSON-LD, feeds and
scripts are covered as well as links.

Usage: check_download_links.py [BUILD_DIR] [DOWNLOAD_JSON]
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LATEST_DOWNLOAD_RE = re.compile(r"github\.com/[\w.-]+/[\w.-]+/releases/latest/download[^\s\"'<>)]*")
# The fixed-name alias saves as "Blowhorn-mac.dmg", with no version in the file name.
ALIAS_DOWNLOAD_RE = re.compile(r"github\.com/[\w.-]+/[\w.-]+/releases/download/[^\s\"'<>)]*/Blowhorn-mac\.dmg")
# A Windows installer (or its .sha256) on any release.
INSTALLER_DOWNLOAD_RE = re.compile(r"github\.com/[\w.-]+/[\w.-]+/releases/download/([^/\s\"'<>)]+)/([^/\s\"'<>)]+\.exe)(?:\.sha256)?(?=[\s\"'<>)?#&]|$)")
SITE_REPO = "blowhorn-ai/blowhorn-site"
SUFFIXES = {".html", ".js", ".json", ".xml"}
DOWNLOAD_JSON = Path(__file__).resolve().parents[2] / "data" / "download.json"


def allowed_installer(pinned: dict) -> str | None:
    """The one Windows installer URL path the site may link, or None when the pinned release has none."""
    version = pinned.get("version")
    if not version or not pinned.get("windows"):
        return None
    return f"github.com/{SITE_REPO}/releases/download/v{version}/Blowhorn-{version}-x64-setup.exe"


def find(build_dir: Path, pinned: dict | None = None) -> list[str]:
    allowed = allowed_installer(pinned or {})
    hits = []
    for path in sorted(build_dir.rglob("*")):
        if path.suffix not in SUFFIXES or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in LATEST_DOWNLOAD_RE.finditer(text):
            hits.append(f"{path.relative_to(build_dir)}: {match.group(0)}")
        for match in ALIAS_DOWNLOAD_RE.finditer(text):
            hits.append(f"{path.relative_to(build_dir)}: {match.group(0)}")
        for match in INSTALLER_DOWNLOAD_RE.finditer(text):
            url = match.group(0)
            if allowed is None or url.removesuffix(".sha256") != allowed:
                hits.append(f"{path.relative_to(build_dir)}: {url}")
    return hits


def main(argv: list[str]) -> int:
    build_dir = Path(argv[1] if len(argv) > 1 else "public")
    if not build_dir.is_dir():
        print(f"check_download_links: {build_dir} is not a directory", file=sys.stderr)
        return 2
    data = Path(argv[2]) if len(argv) > 2 else DOWNLOAD_JSON
    try:
        pinned = json.loads(data.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"check_download_links: cannot read {data}: {error}", file=sys.stderr)
        return 2
    hits = find(build_dir, pinned)
    for hit in hits:
        print(
            f"::error::{hit} is a forbidden download URL; use the versioned Blowhorn-<version>-mac-universal.dmg pinned by "
            "data/download.json, and link a Windows installer only as the pinned release's Blowhorn-<version>-x64-setup.exe "
            "when data/download.json records it (windows)"
        )
    if hits:
        return 1
    print("check_download_links: no /releases/latest/download URLs, no alias and no unrecorded Windows installer")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
