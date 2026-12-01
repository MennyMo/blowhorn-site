#!/usr/bin/env python3
"""Fail if a built page shows two page titles.

Docs and internal layouts print the page title as an H1. Markdown that also
starts with an H1 used to appear twice, and the breadcrumb repeated the
same title again. This scans a Hugo output directory and fails when:

- main contains more than one H1
- the last breadcrumb item repeats the H1
- the last breadcrumb item repeats the H1

Usage:
  python3 .github/scripts/check_docs_headings.py public
  python3 .github/scripts/check_docs_headings.py public-internal
"""

from __future__ import annotations

import argparse
import html as htmlmod
import re
import sys
from html.parser import HTMLParser
from pathlib import Path


def normalize(text: str) -> str:
    text = htmlmod.unescape(text)
    text = re.sub(r"\s+", " ", text).strip().casefold()
    return text


class PageHeadings(HTMLParser):
    """Collect headings, H1s and breadcrumb labels inside <main> and the
    breadcrumb nav. Content outside those regions is ignored."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._depth = 0
        self._in_main = 0
        self._in_breadcrumb = 0
        self._capture: str | None = None
        self._buf: list[str] = []
        self.h1s: list[str] = []
        self.headings: list[tuple[int, str]] = []
        self.crumbs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        classes = (attrs_d.get("class") or "").split()
        if tag == "main" or attrs_d.get("id") == "main" or "docs-main" in classes:
            self._in_main += 1
        if tag == "nav" and (
            attrs_d.get("aria-label") == "breadcrumb" or "td-breadcrumbs" in classes
            or "breadcrumb" in classes
        ):
            self._in_breadcrumb += 1
        if self._in_breadcrumb and tag == "li" and "breadcrumb-item" in classes:
            self._capture = "crumb"
            self._buf = []
            self._depth = 1
            return
        if self._in_main and tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._capture = tag
            self._buf = []
            self._depth = 1
            return
        if self._capture:
            self._depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self._capture:
            self._depth -= 1
            if self._depth <= 0:
                text = normalize("".join(self._buf))
                if self._capture == "crumb":
                    if text:
                        self.crumbs.append(text)
                else:
                    level = int(self._capture[1])
                    if text:
                        self.headings.append((level, text))
                        if level == 1:
                            self.h1s.append(text)
                self._capture = None
                self._buf = []
                self._depth = 0
        if tag == "main":
            self._in_main = max(0, self._in_main - 1)
        if tag == "nav":
            self._in_breadcrumb = max(0, self._in_breadcrumb - 1)

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buf.append(data)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # <br/> and similar should not change capture depth.
        return


def findings_for_html(html: str, label: str) -> list[str]:
    """Return human-readable failures for one HTML document."""
    parser = PageHeadings()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:  # noqa: BLE001 - surface parse errors as failures
        return [f"{label}: could not parse HTML ({exc})"]

    findings: list[str] = []
    if len(parser.h1s) > 1:
        findings.append(
            f"{label}: main contains {len(parser.h1s)} H1 headings; a page should have one"
        )
    if parser.h1s and parser.crumbs:
        if parser.crumbs[-1] == parser.h1s[0]:
            findings.append(
                f"{label}: the last breadcrumb item repeats the H1"
            )
    return findings


def iter_html_files(root: Path) -> list[Path]:
    files = [p for p in root.rglob("*.html") if p.is_file()]
    files.sort()
    return files


def check_build(root: Path) -> list[str]:
    if not root.is_dir():
        return [f"{root}: not a directory"]
    files = iter_html_files(root)
    if not files:
        return [f"{root}: no HTML files to check"]
    findings: list[str] = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(root).as_posix()
        findings.extend(findings_for_html(text, rel))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "build_dir",
        type=Path,
        help="Hugo output directory (public or public-internal)",
    )
    args = parser.parse_args(argv)
    findings = check_build(args.build_dir)
    if findings:
        print("Duplicate or repeated titles in the built site:", file=sys.stderr)
        for item in findings:
            print(f"  {item}", file=sys.stderr)
        print(
            f"{len(findings)} heading problem(s). A page should show its title once.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
