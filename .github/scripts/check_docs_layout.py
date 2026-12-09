#!/usr/bin/env python3
"""Fail if a built docs page breaks the wide-content or navigation layout rules.

DESIGN.md "Tables and wide content" and "Docs navigation on narrow screens"
are layout rules, so this check measures
the real layout: it serves the built site, opens every docs page in headless
Chrome at each checked viewport (a real screen size per width), and reads the
geometry the browser computed. It fails when, at any width:

- the page scrolls sideways (anything wider than the viewport);
- code in a table cell (a tool name, a scope, a flag) wraps onto a second
  line: identifiers never split, the table scrolls instead;
- a table at the top level of the page is narrower than the content column
  (tables span the column; only running text keeps the measure);
- a table's first (key) column is wider than its widest cell content plus
  padding (a prose key counted at most KEY_CAP, an identifier in full), so
  spare width went into the key instead of the columns after it, or a key
  spills over its own column;
- a paragraph at the top level of the page has no measure (max-width none);
- the article title starts below the top half of the first screen;
- below 992px the section nav is open on load or has no visible, labelled
  "Docs menu" button (aria-expanded false, controlling the nav) on the same
  row as the search field; from 992px the nav is hidden or the button shows;
- below 1280px an article page (.docs-page) with contents has no inline "On
  this page" disclosure, or from 1280px that disclosure shows beside the
  contents rail;

and, at 1440px, when the content column is narrower than MIN_COLUMN_AT_1440
or the docs shell does not share its left edge with the header. Below 992px
it also opens the Docs menu like a reader and fails when it does not open, is
taller than MENU_FRACTION of the screen, marks or shows no current page, or
does not close on Escape with focus back on its button.

Chrome comes from $CHROME_BIN, else the first of CHROME_NAMES on PATH, else
the macOS app bundle. No Chrome is an error, never a pass.

Usage: check_docs_layout.py [BUILD_DIR] [--page docs/path/index.html ...]

Exit status: 0 when every page holds, 1 when a page breaks a rule, 2 when the
check cannot run (no build, no docs page, no docs page with a table to hold
the table rules to, no Chrome, no harness result).
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

# Each checked width with a real screen height for it: a laptop, a small
# laptop, a tablet in portrait, a phone, a small phone.
VIEWPORTS = ((1440, 900), (1024, 768), (768, 1024), (375, 812), (320, 568))
WIDTHS = tuple(w for w, _ in VIEWPORTS)
# The docs content column at a 1440px viewport: wide enough for a reference
# table of five columns without squeezing a column of identifiers.
MIN_COLUMN_AT_1440 = 800
# The article title must start in this top fraction of the first screen at
# every width, so no navigation stands between a reader and the page.
TITLE_FRACTION = 0.5
# Below this width the docs shell is one column and the section nav waits
# behind the "Docs menu" disclosure (assets/scss/_styles_project.scss).
SHELL_BREAKPOINT = 992
# Below this width the contents rail is hidden and the inline "On this page"
# disclosure takes its place.
RAIL_BREAKPOINT = 1280
# A prose key (the first column of a docs table, when it is not one
# identifier) wraps at this width: --table-key-cap in assets/css/site.css,
# 14rem at the 16px root size.
KEY_CAP = 224
# The opened Docs menu must fit in this fraction of the screen, so the row
# that opened it stays in view (the panel itself is capped at 70vh).
MENU_FRACTION = 0.8
HARNESS_PATH = "/__docs-layout-harness.html"
RESULT_PATH = "/__docs-layout-result"
TIMEOUT_SECONDS = 600
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TABLE_MARKER = 'class="table-scroll"'
# The docs article column; redirect stubs and other non-article pages under
# docs/ have none.
DOCS_MARKER = 'class="docs-main'

HARNESS = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>docs layout</title></head>
<body style="margin:0">
<script>
const PAGES = __PAGES__;
const VIEWPORTS = __VIEWPORTS__;
const frame = (w, h) => {
  const f = document.createElement("iframe");
  f.style.cssText = "display:block;border:0;width:" + w + "px;height:" + h + "px";
  document.body.appendChild(f);
  return f;
};
const load = (f, src) => new Promise((resolve) => {
  f.onload = () => resolve();
  f.src = src;
});
const report = (data) => fetch("__RESULT__", { method: "POST", body: JSON.stringify(data) });
const frames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
const shown = (win, el) => !!el && win.getComputedStyle(el).display !== "none" && el.getClientRects().length > 0;
function navigation(doc, win, width) {
  // DESIGN.md "Docs navigation on narrow screens": the article title starts
  // in the top half of the first screen at every width; below the shell
  // breakpoint the section nav waits behind the "Docs menu" disclosure, and
  // below the contents rail's breakpoint the contents are an inline
  // disclosure.
  const problems = [];
  const title = doc.querySelector(".docs-main h1");
  if (!title) {
    problems.push("no article title (h1) in .docs-main");
  } else {
    const top = title.getBoundingClientRect().top + win.scrollY;
    if (top > win.innerHeight * __TITLE_FRACTION__) {
      problems.push("article title starts at " + Math.round(top) + "px, below the top __TITLE_PERCENT__% of a " + win.innerHeight + "px screen");
    }
  }
  const nav = doc.getElementById("td-section-nav");
  const toggle = doc.querySelector(".td-sidebar__toggle");
  if (nav) {
    if (width < __SHELL_BREAKPOINT__) {
      if (shown(win, nav)) problems.push("docs nav is open on load below " + __SHELL_BREAKPOINT__ + "px");
      if (!shown(win, toggle)) {
        problems.push("no visible Docs menu button below " + __SHELL_BREAKPOINT__ + "px");
      } else {
        if (toggle.getAttribute("aria-expanded") !== "false") problems.push("Docs menu button is not aria-expanded=false on load");
        if (toggle.getAttribute("aria-controls") !== nav.id) problems.push("Docs menu button does not control the docs nav");
        if (!toggle.textContent.trim()) problems.push("Docs menu button has no visible text");
        const search = doc.querySelector(".docs-sidebar .td-search__input");
        if (shown(win, search)) {
          const a = search.getBoundingClientRect(), b = toggle.getBoundingClientRect();
          if (a.bottom <= b.top || b.bottom <= a.top) problems.push("search and the Docs menu button do not share a row");
        }
      }
    } else {
      if (!shown(win, nav)) problems.push("docs nav is hidden at " + width + "px");
      if (shown(win, toggle)) problems.push("Docs menu button shows at " + width + "px");
    }
  }
  // Article pages (.docs-page) carry the inline contents; the docs landing
  // is a hub of cards whose three sections are one scroll away.
  const rail = doc.querySelector("#TableOfContents a");
  const inline = doc.querySelector(".docs-toc-inline");
  if (rail && doc.querySelector(".docs-page")) {
    if (width < __RAIL_BREAKPOINT__ && !shown(win, inline && inline.querySelector("summary"))) {
      problems.push("no On this page disclosure below " + __RAIL_BREAKPOINT__ + "px");
    }
    if (width >= __RAIL_BREAKPOINT__ && shown(win, inline)) {
      problems.push("inline On this page shows beside the contents rail at " + width + "px");
    }
  }
  return problems;
}
async function menuBehaviour(doc, win) {
  // Open the Docs menu the way a reader does, then close it with Escape.
  const problems = [];
  const nav = doc.getElementById("td-section-nav");
  const toggle = doc.querySelector(".td-sidebar__toggle");
  if (!nav || !shown(win, toggle)) return problems;
  toggle.focus();
  toggle.click();
  await frames();
  if (toggle.getAttribute("aria-expanded") !== "true" || !shown(win, nav)) {
    problems.push("Docs menu does not open");
    return problems;
  }
  const box = nav.getBoundingClientRect();
  if (box.height > win.innerHeight * __MENU_FRACTION__) {
    problems.push("open Docs menu is " + Math.round(box.height) + "px, taller than __MENU_PERCENT__% of a " + win.innerHeight + "px screen");
  }
  const current = nav.querySelector('a.td-sidebar-link.active, a[aria-current="page"]');
  if (!current) {
    problems.push("open Docs menu marks no current page");
  } else {
    const r = current.getBoundingClientRect();
    if (r.top < box.top - 1 || r.bottom > box.bottom + 1) problems.push("open Docs menu hides the current page");
  }
  const link = nav.querySelector("a");
  (link || nav).focus();
  (link || nav).dispatchEvent(new win.KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  await frames();
  if (toggle.getAttribute("aria-expanded") !== "false" || shown(win, nav)) problems.push("Escape does not close the Docs menu");
  if (doc.activeElement !== toggle) problems.push("Escape does not return focus to the Docs menu button");
  return problems;
}
function keyColumn(doc, win, table) {
  // DESIGN.md "Tables and wide content": the first (key) column is as wide
  // as its widest cell's content plus padding, where a cell's content is
  // its unwrapped width capped at KEY_CAP but never under its longest
  // unbreakable run (an identifier never wraps). So the table's spare width
  // goes to the columns after it. Each cell is measured in a probe that
  // copies its content, independent of the site's own key markup.
  const problems = [];
  if (table.rows.length < 2 || table.rows[0].cells.length < 2) return problems;
  const cells = [...table.rows].map((row) => row.cells[0]).filter(Boolean);
  let widest = 0;
  for (const c of cells) {
    const probe = doc.createElement("div");
    probe.style.cssText = "position:absolute;visibility:hidden;width:max-content;max-width:__KEY_CAP__px;min-width:min-content";
    probe.innerHTML = c.innerHTML;
    for (const el of probe.querySelectorAll(".table-key")) el.style.cssText = "display:inline;max-width:none;min-width:0";
    c.appendChild(probe);
    const w = probe.getBoundingClientRect().width;
    probe.remove();
    const cs = win.getComputedStyle(c);
    widest = Math.max(widest, w + parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight));
    for (const key of c.querySelectorAll(".table-key")) {
      if (key.scrollWidth > key.clientWidth + 1) {
        problems.push("key spills into the next column: " + JSON.stringify(key.textContent.trim().slice(0, 40)));
      }
    }
  }
  const column = cells[0].getBoundingClientRect().width;
  if (column > widest + 2) {
    const label = JSON.stringify(cells[0].textContent.trim().slice(0, 30));
    problems.push("key column " + label + " is " + Math.round(column) + "px for " + Math.round(widest) + "px of content");
  }
  return problems;
}
function measure(doc, win, width) {
  const problems = navigation(doc, win, width);
  const root = doc.documentElement;
  if (root.scrollWidth > root.clientWidth + 1) {
    problems.push("page scrolls sideways: " + root.scrollWidth + "px wide in a " + root.clientWidth + "px viewport");
  }
  for (const code of doc.querySelectorAll(".table-scroll :is(th, td) code")) {
    if (code.getClientRects().length > 1) {
      problems.push("table code wraps: " + JSON.stringify(code.textContent.slice(0, 60)));
    }
  }
  for (const table of doc.querySelectorAll(".docs-page .table-scroll table:not(.coverage)")) {
    problems.push(...keyColumn(doc, win, table));
  }
  const page = doc.querySelector(".docs-page");
  if (!page) {
    // The docs landing is not an article; a table outside the article
    // column is still a defect.
    if (doc.querySelector(".table-scroll")) problems.push("table outside a .docs-page column");
    return problems;
  }
  const column = page.getBoundingClientRect().width;
  for (const t of page.querySelectorAll(":scope > .table-scroll")) {
    const w = t.getBoundingClientRect().width;
    if (Math.abs(w - column) > 1) {
      problems.push("table is " + Math.round(w) + "px in a " + Math.round(column) + "px column");
    }
  }
  for (const p of page.querySelectorAll(":scope > p")) {
    if (win.getComputedStyle(p).maxWidth === "none") {
      problems.push("paragraph has no measure: " + JSON.stringify(p.textContent.trim().slice(0, 60)));
      break;
    }
  }
  if (width === 1440) {
    if (column < __MIN_COLUMN__) {
      problems.push("content column is " + Math.round(column) + "px at 1440px, under __MIN_COLUMN__px");
    }
    const shell = doc.querySelector(".docs-wrap");
    const header = doc.querySelector(".site-header .wrap");
    if (shell && header) {
      const a = shell.getBoundingClientRect().left, b = header.getBoundingClientRect().left;
      if (Math.abs(a - b) > 1) {
        problems.push("docs shell starts at " + Math.round(a) + "px, header at " + Math.round(b) + "px");
      }
    }
  }
  return problems;
}
(async () => {
  const out = [];
  try {
    for (const [width, height] of VIEWPORTS) {
      const f = frame(width, height);
      for (const path of PAGES) {
        await load(f, path);
        const doc = f.contentDocument, win = f.contentWindow;
        await doc.fonts.ready;
        await frames();
        const problems = measure(doc, win, width);
        if (width < __SHELL_BREAKPOINT__) problems.push(...await menuBehaviour(doc, win));
        out.push({ path, width, problems });
      }
      f.remove();
    }
    await report({ results: out });
  } catch (e) {
    await report({ error: String(e && e.stack || e) });
  }
})();
</script>
</body></html>
"""


def find_chrome() -> str:
    env = os.environ.get("CHROME_BIN")
    if env:
        if not Path(env).is_file():
            raise FileNotFoundError(f"CHROME_BIN={env} is not a file")
        return env
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    if Path(MAC_CHROME).is_file():
        return MAC_CHROME
    raise FileNotFoundError(
        "no Chrome found: set CHROME_BIN or install Google Chrome (" + ", ".join(CHROME_NAMES) + ")"
    )


def docs_pages(build_dir: Path) -> tuple[list[str], int]:
    """Every built docs page, as a site path, and how many hold a table."""
    docs = build_dir / "docs"
    if not docs.is_dir():
        raise FileNotFoundError(f"{docs} does not exist: build the site first")
    pages = []
    tables = 0
    for html in sorted(docs.rglob("index.html")):
        text = html.read_text(encoding="utf-8", errors="replace")
        if DOCS_MARKER in text:
            pages.append("/" + html.relative_to(build_dir).as_posix())
            tables += TABLE_MARKER in text
    return pages, tables


def harness_html(pages: list[str]) -> bytes:
    html = (
        HARNESS.replace("__PAGES__", json.dumps(pages))
        .replace("__VIEWPORTS__", json.dumps([list(v) for v in VIEWPORTS]))
        .replace("__MIN_COLUMN__", str(MIN_COLUMN_AT_1440))
        .replace("__RESULT__", RESULT_PATH)
        .replace("__TITLE_FRACTION__", str(TITLE_FRACTION))
        .replace("__TITLE_PERCENT__", str(round(TITLE_FRACTION * 100)))
        .replace("__SHELL_BREAKPOINT__", str(SHELL_BREAKPOINT))
        .replace("__RAIL_BREAKPOINT__", str(RAIL_BREAKPOINT))
        .replace("__MENU_FRACTION__", str(MENU_FRACTION))
        .replace("__KEY_CAP__", str(KEY_CAP))
        .replace("__MENU_PERCENT__", str(round(MENU_FRACTION * 100)))
    )
    return html.encode("utf-8")


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the built site and the harness page, and takes the harness's
    one result back as a POST. measure() makes a subclass per run, so no
    run state is shared between runs."""

    harness = b""
    run: "Run"

    def do_GET(self) -> None:  # noqa: N802 (http.server API)
        if self.path == HARNESS_PATH:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(self.harness)))
            self.end_headers()
            self.wfile.write(self.harness)
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802 (http.server API)
        if self.path != RESULT_PATH:
            self.send_error(404)
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        try:
            self.run.result = json.loads(body)
        except json.JSONDecodeError as err:
            self.run.result = {"error": f"unreadable harness result: {err}"}
        self.send_response(204)
        self.end_headers()
        self.run.done.set()

    def log_message(self, *args) -> None:
        pass


class Run:
    """One harness run: the result the harness posts, and when it arrived."""

    def __init__(self) -> None:
        self.result: dict = {}
        self.done = threading.Event()


def chrome_command(chrome: str, profile: str, url: str) -> list[str]:
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--hide-scrollbars",
        f"--user-data-dir={profile}",
        f"--window-size={max(WIDTHS) + 40},{max(h for _, h in VIEWPORTS)}",
        url,
    ]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        cmd.insert(1, "--no-sandbox")
    return cmd


def stop_chrome(proc: subprocess.Popen) -> None:
    """Stop Chrome and every helper it spawned.

    Terminating only the main process leaves helpers (renderer, GPU,
    crashpad) writing into the profile directory, and the temporary
    directory cleanup then races them and can fail with "Directory not
    empty" after the measurement itself succeeded. Chrome runs in its
    own session, so signal the whole process group.
    """
    # Signal the group even when the main process already exited: its
    # helpers can outlive it and still hold the profile.
    kill_sig = getattr(signal, "SIGKILL", signal.SIGTERM)
    for sig, timeout in ((signal.SIGTERM, 20), (kill_sig, 20)):
        try:
            if hasattr(os, "killpg"):
                os.killpg(proc.pid, sig)
            elif sig == signal.SIGTERM:
                proc.terminate()
            else:
                proc.kill()
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=timeout)
            return
        except subprocess.TimeoutExpired:
            continue


def measure(build_dir: Path, pages: list[str], chrome: str) -> list[dict]:
    run = Run()
    handler_class = type("RunHandler", (Handler,), {"harness": harness_html(pages), "run": run})
    handler = functools.partial(handler_class, directory=str(build_dir))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    exited = None
    stderr = ""
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}{HARNESS_PATH}"
        with tempfile.TemporaryDirectory(prefix="docs-layout-chrome-", ignore_cleanup_errors=True) as profile:
            log_path = Path(profile) / "chrome-stderr.log"
            with open(log_path, "w", encoding="utf-8") as log:
                # stderr goes to a file, never a pipe nobody reads: a chatty
                # Chrome would otherwise block on a full pipe buffer.
                proc = subprocess.Popen(
                    chrome_command(chrome, profile, url),
                    stdout=subprocess.DEVNULL,
                    stderr=log,
                    start_new_session=hasattr(os, "killpg"),
                )
                try:
                    deadline = time.monotonic() + TIMEOUT_SECONDS
                    while not run.done.wait(1):
                        exited = proc.poll()
                        if exited is not None or time.monotonic() > deadline:
                            break
                finally:
                    stop_chrome(proc)
            if not run.done.is_set():
                stderr = log_path.read_text(encoding="utf-8", errors="replace")
    finally:
        server.shutdown()
        server.server_close()
    if not run.done.is_set():
        if exited is not None:
            raise RuntimeError(f"Chrome exited {exited} before the harness reported: {stderr.strip()[-400:]}")
        raise RuntimeError(f"the harness did not report within {TIMEOUT_SECONDS}s")
    if "error" in run.result:
        raise RuntimeError(f"the harness failed: {run.result['error']}")
    results = run.result.get("results")
    if not isinstance(results, list):
        raise RuntimeError("the harness reported no results")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", nargs="?", default="public")
    parser.add_argument("--page", action="append", default=[], help="check only this built page (repeatable)")
    args = parser.parse_args(argv)
    build_dir = Path(args.build_dir).resolve()
    try:
        if args.page:
            pages, tables = ["/" + p.lstrip("/") for p in args.page], None
        else:
            pages, tables = docs_pages(build_dir)
        if not pages:
            print("check-docs-layout: no docs page in the build; nothing to measure", file=sys.stderr)
            return 2
        if tables == 0:
            print("check-docs-layout: no docs page holds a table; the table rules would pass unmeasured", file=sys.stderr)
            return 2
        results = measure(build_dir, pages, find_chrome())
    except (FileNotFoundError, RuntimeError) as err:
        print(f"check-docs-layout: {err}", file=sys.stderr)
        return 2
    failures = [r for r in results if r["problems"]]
    for r in failures:
        for problem in r["problems"]:
            print(f"{r['path']} at {r['width']}px: {problem}", file=sys.stderr)
    if failures:
        print(f"check-docs-layout: {len(failures)} page/width pair(s) break DESIGN.md \"Tables and wide content\" or \"Docs navigation on narrow screens\"", file=sys.stderr)
        return 1
    with_tables = "" if tables is None else f" ({tables} with tables)"
    print(f"check-docs-layout: {len(pages)} docs page(s){with_tables} hold the layout at {', '.join(f'{w}x{h}' for w, h in VIEWPORTS)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
