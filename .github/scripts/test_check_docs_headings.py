#!/usr/bin/env python3
"""Unit tests for the docs heading check.

Run with `make test-scripts` (CI runs it too).
"""

import tempfile
import unittest
from pathlib import Path

import check_docs_headings as check


def page(main: str, crumbs: list[str] | None = None) -> str:
    crumb_html = ""
    if crumbs:
        items = "".join(f'<li class="breadcrumb-item">{c}</li>' for c in crumbs)
        crumb_html = (
            f'<nav aria-label="breadcrumb" class="td-breadcrumbs">'
            f"<ol class=\"breadcrumb\">{items}</ol></nav>"
        )
    return (
        "<!DOCTYPE html><html><body>"
        f"{crumb_html}"
        f'<main id="main" class="docs-main">{main}</main>'
        "</body></html>"
    )


class Findings(unittest.TestCase):
    def test_one_h1_passes(self):
        html = page("<h1 class=\"h1\">Install the CLI</h1><h2>Next</h2><p>Body</p>")
        self.assertEqual(check.findings_for_html(html, "ok.html"), [])

    def test_two_h1s_fail(self):
        html = page(
            "<h1 class=\"h1\">Meta Muse snapshot</h1>"
            "<h1 id=\"meta-muse\">Meta Muse Chrome extension</h1>"
        )
        findings = check.findings_for_html(html, "dup.html")
        self.assertEqual(len(findings), 1)
        self.assertIn("2 H1 headings", findings[0])
        self.assertNotIn("\u2014", findings[0])

    def test_section_heading_matching_the_title_does_not_fail(self):
        html = page("<h1>blowhorn analytics</h1><h2>blowhorn analytics</h2>")
        self.assertEqual(check.findings_for_html(html, "cli.html"), [])

    def test_repeated_card_headings_do_not_fail(self):
        html = page("<h1>Catalog</h1><h3>Logo</h3><h3>Logo</h3>")
        self.assertEqual(check.findings_for_html(html, "cards.html"), [])

    def test_breadcrumb_repeating_h1_fails(self):
        html = page("<h1>Install the CLI</h1>", crumbs=["Docs", "How-to", "Install the CLI"])
        findings = check.findings_for_html(html, "crumb.html")
        self.assertTrue(any("breadcrumb" in item for item in findings))

    def test_ancestor_breadcrumb_passes(self):
        html = page("<h1>Install the CLI</h1>", crumbs=["Docs", "How-to"])
        self.assertEqual(check.findings_for_html(html, "crumb-ok.html"), [])

    def test_normalization_is_case_and_space_insensitive(self):
        html = page("<h1>Install  the CLI</h1>", crumbs=["Install the cli"])
        findings = check.findings_for_html(html, "norm.html")
        self.assertTrue(any("breadcrumb" in item for item in findings))

    def test_headings_outside_main_are_ignored(self):
        html = (
            "<html><body><h1>Site name</h1>"
            '<main id="main"><h1>Page</h1></main></body></html>'
        )
        self.assertEqual(check.findings_for_html(html, "header.html"), [])

    def test_check_build_scans_a_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok").mkdir()
            (root / "ok" / "index.html").write_text(
                page("<h1>Only once</h1>"), encoding="utf-8"
            )
            self.assertEqual(check.check_build(root), [])
            (root / "bad").mkdir()
            (root / "bad" / "index.html").write_text(
                page("<h1>One</h1><h1>Two</h1>"), encoding="utf-8"
            )
            findings = check.check_build(root)
            self.assertEqual(len(findings), 1)
            self.assertIn("bad/index.html", findings[0])


if __name__ == "__main__":
    unittest.main()
