#!/usr/bin/env python3
"""check_docs_layout.py: runs the real check in headless Chrome against small
built pages: one that holds DESIGN.md "Tables and wide content" and "Docs
navigation on narrow screens", one that breaks the layout the way the docs did
before (a narrow shell, a squeezed table that splits identifiers, a page that
scrolls sideways, forty nav links above the title), and one whose Docs menu
and contents disclosure misbehave.

Needs Google Chrome or Chromium. CI's runner has it; without it the Chrome
tests fail under CI and are skipped, with the reason, elsewhere. Run with
`make test-scripts`.
"""

from __future__ import annotations

import contextlib
import io
import os
import signal
import subprocess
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
.table-scroll :is(th, td):first-child { width: 1%; }
.table-key { display: block; width: max-content; max-width: 14rem; min-width: min-content; }
th { white-space: nowrap; text-align: left; }
#td-section-nav { display: none; }
#td-section-nav.show { display: block; max-height: 40vh; overflow-y: auto; }
@media (min-width: 992px) { #td-section-nav { display: block; } .td-sidebar__toggle { display: none; } }
.search-row { display: flex; gap: 8px; }
.search-row input { flex: 1 1 auto; min-width: 0; }
.docs-toc { display: none; }
@media (min-width: 1280px) { .docs-toc { display: block; } .docs-toc-inline { display: none; } }
</style></head><body>
__HEADER__
<div class="wrap docs-wrap"><aside class="docs-sidebar">
<div class="search-row"><input class="td-search__input" type="search" aria-label="Search"><button class="td-sidebar__toggle" type="button" aria-controls="td-section-nav" aria-expanded="false">Docs menu</button></div>
<nav id="td-section-nav" aria-label="Docs">__LINKS__<a class="td-sidebar-link active" href="#">Current page</a></nav>
</aside><main class="docs-main">
<div class="prose prose-fluid docs-page">
<h1>Page title</h1>
<details class="docs-toc-inline"><summary>On this page</summary><a href="#tools">Tools</a></details>
<p>Each tool has one classification, and a long path like /etc/opt/chrome/policies/managed/blowhorn.json still fits.</p>
<div class="table-scroll"><table><tr><th>Tool</th><th>Scope</th><th>What it does</th></tr>
<tr><td><code>getDesktopConnectionsOfOrganization</code></td><td><code>content:read</code></td><td>Lists the content items in your queue.</td></tr></table></div>
<div class="table-scroll"><table><tr><th><span class="table-key">Setting</span></th><th>Default</th><th>Meaning</th></tr>
<tr><td><span class="table-key">Runs sharing a platform when the per-platform limit is unset</span></td><td>2</td><td>How many runs share one platform.</td></tr></table></div>
</div></main><aside class="docs-toc"><nav id="TableOfContents"><a href="#tools">Tools</a></nav></aside></div>
<script>
const b = document.querySelector(".td-sidebar__toggle"), n = document.getElementById("td-section-nav");
const set = (o) => {
  n.classList.toggle("show", o);
  b.setAttribute("aria-expanded", String(o));
  const a = n.querySelector(".active");
  if (o && a) n.scrollTop = a.offsetTop - n.offsetTop;
};
b.addEventListener("click", () => set(!n.classList.contains("show")));
n.addEventListener("keydown", (e) => { if (e.key === "Escape") { set(false); b.focus(); } });
</script></body></html>
""".replace("__HEADER__", HEADER.format(wrap="")).replace(
    "__LINKS__", "".join(f'<a class="td-sidebar-link" href="#">Page {i}</a><br>' for i in range(40))
)

# The defects the check exists for: the shell capped at a marketing measure
# (column under 800px at 1440), table code allowed to break anywhere, a table
# narrower than its column, a paragraph with no measure, a fixed-width box
# that makes the page scroll sideways on a phone, and the docs nav open on
# load from 768px (Docsy's breakpoint) though the shell stacks until 992px,
# so forty links push the title off the first screen.
BAD = (
    GOOD.replace("max-width: 1440px", "max-width: 1120px")
    .replace(".table-scroll td code { white-space: nowrap; }", "code { overflow-wrap: anywhere; }")
    .replace(".table-scroll { overflow-x: auto; }", ".table-scroll { overflow-x: auto; width: 60%; }")
    .replace(".prose > p { max-width: 64ch;", ".prose > p { max-width: none;")
    .replace('<p>Each tool', '<div style="width: 400px">wide</div><p>Each tool')
    .replace("@media (min-width: 992px) { #td-section-nav", "@media (min-width: 768px) { #td-section-nav")
    .replace(" .docs-toc-inline { display: none; }", "")
)

# A key column that takes the table's spare width (wide and mostly empty);
# a Docs menu that opens into an unbounded wall of links with no current page,
# ignores Escape, and sits under the search field instead of beside it; and a
# page with contents but no inline "On this page" below the rail breakpoint.
MENU_BAD = (
    GOOD.replace("#td-section-nav.show { display: block; max-height: 40vh; overflow-y: auto; }", "#td-section-nav.show { display: block; }")
    .replace(".search-row { display: flex; gap: 8px; }", ".search-row { display: block; } .search-row input { display: block; width: 100%; }")
    .replace('class="td-sidebar-link active"', 'class="td-sidebar-link"')
    .replace('n.addEventListener("keydown", (e) => { if (e.key === "Escape") { set(false); b.focus(); } });\n', "")
    .replace(".table-scroll :is(th, td):first-child { width: 1%; }", "")
    .replace('<details class="docs-toc-inline"><summary>On this page</summary><a href="#tools">Tools</a></details>\n', "")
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
        for name, html in (("good", GOOD), ("bad", BAD), ("menu-bad", MENU_BAD)):
            page = self.site / "docs" / name / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(html, encoding="utf-8")
        plain = self.site / "docs" / "plain" / "index.html"
        plain.parent.mkdir(parents=True)
        plain.write_text('<main class="docs-main"><div class="prose docs-page"><h1>Plain</h1><p>No table here.</p></div></main>', encoding="utf-8")
        stub = self.site / "docs" / "moved" / "index.html"
        stub.parent.mkdir(parents=True)
        stub.write_text('<meta http-equiv="refresh" content="0; url=/docs/plain/">', encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_finds_every_docs_article_and_counts_tables(self) -> None:
        pages, tables = layout.docs_pages(self.site)
        self.assertEqual(
            pages,
            ["/docs/bad/index.html", "/docs/good/index.html", "/docs/menu-bad/index.html", "/docs/plain/index.html"],
        )
        self.assertEqual(tables, 3)

    def test_no_docs_page_is_an_error(self) -> None:
        empty = self.site / "empty"
        (empty / "docs").mkdir(parents=True)
        code, err = run([str(empty)])
        self.assertEqual(code, 2)
        self.assertIn("no docs page in the build", err)

    def test_no_table_page_is_an_error(self) -> None:
        tableless = self.site / "tableless"
        page = tableless / "docs" / "plain" / "index.html"
        page.parent.mkdir(parents=True)
        page.write_text((self.site / "docs" / "plain" / "index.html").read_text(encoding="utf-8"), encoding="utf-8")
        code, err = run([str(tableless)])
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

    def test_stop_chrome_signals_the_whole_process_group(self) -> None:
        # Helpers left writing into the profile raced the temporary
        # directory cleanup ("Directory not empty") in CI, so stopping
        # Chrome must signal its process group, escalating to SIGKILL
        # only when SIGTERM does not end it.
        proc = mock.Mock(pid=4242)
        proc.poll.return_value = None
        proc.wait.side_effect = [subprocess.TimeoutExpired("chrome", 20), 0]
        with mock.patch.object(layout.os, "killpg") as killpg:
            layout.stop_chrome(proc)
        self.assertEqual(
            killpg.call_args_list,
            [mock.call(4242, signal.SIGTERM), mock.call(4242, signal.SIGKILL)],
        )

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
        self.assertIn("at 768px: docs nav is open on load below 992px", err)
        self.assertIn("at 768px: no visible Docs menu button below 992px", err)
        self.assertRegex(err, r"at 768px: article title starts at \d+px, below the top 50%")
        self.assertIn("at 1440px: inline On this page shows beside the contents rail", err)
        self.assertNotIn("docs shell starts", err)

    def test_docs_menu_and_contents_that_misbehave_fail(self) -> None:
        chrome_or_skip(self)
        code, err = run([str(self.site), "--page", "docs/menu-bad/index.html"])
        self.assertEqual(code, 1, err)
        self.assertRegex(err, r"at 320px: open Docs menu is \d+px, taller than 80% of a 568px screen")
        self.assertIn("at 375px: open Docs menu marks no current page", err)
        self.assertIn("at 375px: Escape does not close the Docs menu", err)
        self.assertIn("at 768px: search and the Docs menu button do not share a row", err)
        self.assertIn("at 1024px: no On this page disclosure below 1280px", err)
        self.assertRegex(err, r'at 1440px: key column "Tool" is \d+px for \d+px of content')
        self.assertRegex(err, r'at 768px: key column "Setting" is \d+px for \d+px of content')
        self.assertNotIn("docs nav is open on load", err)


if __name__ == "__main__":
    unittest.main()
