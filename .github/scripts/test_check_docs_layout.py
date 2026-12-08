#!/usr/bin/env python3
"""check_docs_layout.py: runs the real check in headless Chrome against small
built pages, one that holds DESIGN.md "Tables and wide content" and one that
breaks it the way the docs did before (a narrow shell, a squeezed table that
splits identifiers, a page that scrolls sideways).

Needs Google Chrome or Chromium. CI's runner has it; without it the Chrome
tests fail under CI and are skipped, with the reason, elsewhere. Run with
`make test-scripts`.
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import check_docs_layout as layout

HEADER = '<header class="site-header"><div class="wrap" style="{wrap}">Blowhorn</div></header>'

GOOD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>good</title>
<style>
body { margin: 0; font: 16px/24px sans-serif; }
.wrap { box-sizing: border-box; width: 100%; max-width: 1440px; margin-inline: auto; padding-inline: 32px; }
.docs-wrap { display: grid; grid-template-columns: minmax(0, 1fr); }
@media (min-width: 992px) { .docs-wrap { grid-template-columns: 240px minmax(0, 1fr) 220px; gap: 32px; } }
.docs-main { min-width: 0; }
.prose > p { max-width: 64ch; overflow-wrap: break-word; }
.table-scroll { overflow-x: auto; }
table { width: 100%; }
.table-scroll td code { white-space: nowrap; }
</style></head><body>
__HEADER__
<div class="wrap docs-wrap"><aside>nav</aside><main class="docs-main">
<div class="prose prose-fluid docs-page">
<p>Each tool has one classification, and a long path like /etc/opt/chrome/policies/managed/blowhorn.json still fits.</p>
<div class="table-scroll"><table><tr><th>Tool</th><th>Scope</th><th>What it does</th></tr>
<tr><td><code>getDesktopConnectionsOfOrganization</code></td><td><code>content:read</code></td><td>Lists the content items in your queue.</td></tr></table></div>
</div></main><aside>toc</aside></div></body></html>
""".replace("__HEADER__", HEADER.format(wrap=""))

# The defects the check exists for: the shell capped at a marketing measure
# (column under 800px at 1440), table code allowed to break anywhere, a table
# narrower than its column, a paragraph with no measure, and a fixed-width
# box that makes the page scroll sideways on a phone.
BAD = (
    GOOD.replace("max-width: 1440px", "max-width: 1120px")
    .replace(".table-scroll td code { white-space: nowrap; }", "code { overflow-wrap: anywhere; }")
    .replace(".table-scroll { overflow-x: auto; }", ".table-scroll { overflow-x: auto; width: 60%; }")
    .replace(".prose > p { max-width: 64ch;", ".prose > p { max-width: none;")
    .replace('<p>Each tool', '<div style="width: 400px">wide</div><p>Each tool')
)


def chrome_or_skip(test: unittest.TestCase) -> None:
    try:
        layout.find_chrome()
    except FileNotFoundError as err:
        if os.environ.get("CI"):
            raise
        test.skipTest(f"no Chrome on this machine ({err})")


def run(argv: list[str]) -> tuple[int, str]:
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = layout.main(argv)
    return code, err.getvalue()


class CheckDocsLayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        for name, html in (("good", GOOD), ("bad", BAD)):
            page = self.site / "docs" / name / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(html, encoding="utf-8")
        plain = self.site / "docs" / "plain" / "index.html"
        plain.parent.mkdir(parents=True)
        plain.write_text('<div class="prose docs-page"><p>No table here.</p></div>', encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_finds_only_docs_pages_with_tables(self) -> None:
        self.assertEqual(layout.table_pages(self.site), ["/docs/bad/index.html", "/docs/good/index.html"])

    def test_no_table_page_is_an_error(self) -> None:
        empty = self.site / "empty"
        (empty / "docs").mkdir(parents=True)
        code, err = run([str(empty)])
        self.assertEqual(code, 2)
        self.assertIn("no docs page holds a table", err)

    def test_missing_build_is_an_error(self) -> None:
        code, err = run([str(self.site / "nowhere")])
        self.assertEqual(code, 2)
        self.assertIn("build the site first", err)

    def test_missing_chrome_is_an_error_not_a_pass(self) -> None:
        with mock.patch.dict(os.environ, {"CHROME_BIN": str(self.site / "no-chrome")}):
            code, err = run([str(self.site), "--page", "docs/good/index.html"])
        self.assertEqual(code, 2)
        self.assertIn("CHROME_BIN", err)

    def test_layout_that_holds_the_rules_passes(self) -> None:
        chrome_or_skip(self)
        code, err = run([str(self.site), "--page", "docs/good/index.html"])
        self.assertEqual(code, 0, err)

    def test_squeezed_table_narrow_shell_and_overflow_fail(self) -> None:
        chrome_or_skip(self)
        code, err = run([str(self.site), "--page", "docs/bad/index.html"])
        self.assertEqual(code, 1, err)
        self.assertIn("table code wraps", err)
        self.assertIn("at 1440px, under 800px", err)
        self.assertIn("at 375px: page scrolls sideways", err)
        self.assertRegex(err, r"table is \d+px in a \d+px column")
        self.assertIn("paragraph has no measure", err)
        self.assertNotIn("docs shell starts", err)


if __name__ == "__main__":
    unittest.main()
