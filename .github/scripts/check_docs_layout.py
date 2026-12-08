#!/usr/bin/env python3
"""Fail if a built docs page breaks the wide-content layout rules.

DESIGN.md "Tables and wide content" is a layout rule, so this check measures
the real layout: it serves the built site, opens every docs page that holds a
Markdown table in headless Chrome at each checked width, and reads the
geometry the browser computed. It fails when, at any width:

- the page scrolls sideways (anything wider than the viewport);
- code in a table cell (a tool name, a scope, a flag) wraps onto a second
  line: identifiers never split, the table scrolls instead;
- a table at the top level of the page is narrower than the content column
  (tables span the column; only running text keeps the measure);
- a paragraph at the top level of the page has no measure (max-width none);

and, at 1440px, when the content column is narrower than MIN_COLUMN_AT_1440
or the docs shell does not share its left edge with the header.

Chrome comes from $CHROME_BIN, else the first of CHROME_NAMES on PATH, else
the macOS app bundle. No Chrome is an error, never a pass.

Usage: check_docs_layout.py [BUILD_DIR] [--page docs/path/index.html ...]

Exit status: 0 when every page holds, 1 when a page breaks a rule, 2 when the
check cannot run (no build, no table page, no Chrome, no harness result).
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

WIDTHS = (1440, 1024, 768, 375, 320)
VIEWPORT_HEIGHT = 900
# The docs content column at a 1440px viewport: wide enough for a reference
# table of five columns without squeezing a column of identifiers.
MIN_COLUMN_AT_1440 = 800
HARNESS_PATH = "/__docs-layout-harness.html"
RESULT_PATH = "/__docs-layout-result"
TIMEOUT_SECONDS = 600
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
MAC_CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TABLE_MARKER = 'class="table-scroll"'

HARNESS = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>docs layout</title></head>
<body style="margin:0">
<script>
const PAGES = __PAGES__;
const WIDTHS = __WIDTHS__;
const HEIGHT = __HEIGHT__;
const frame = (w) => {
  const f = document.createElement("iframe");
  f.style.cssText = "display:block;border:0;width:" + w + "px;height:" + HEIGHT + "px";
  document.body.appendChild(f);
  return f;
};
const load = (f, src) => new Promise((resolve) => {
  f.onload = () => resolve();
  f.src = src;
});
const report = (data) => fetch("__RESULT__", { method: "POST", body: JSON.stringify(data) });
const frames = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
function measure(doc, win, width) {
  const problems = [];
  const root = doc.documentElement;
  if (root.scrollWidth > root.clientWidth + 1) {
    problems.push("page scrolls sideways: " + root.scrollWidth + "px wide in a " + root.clientWidth + "px viewport");
  }
  for (const code of doc.querySelectorAll(".table-scroll :is(th, td) code")) {
    if (code.getClientRects().length > 1) {
      problems.push("table code wraps: " + JSON.stringify(code.textContent.slice(0, 60)));
    }
  }
  const page = doc.querySelector(".docs-page");
  if (!page) {
    problems.push("no .docs-page column");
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
    for (const width of WIDTHS) {
      const f = frame(width);
      for (const path of PAGES) {
        await load(f, path);
        const doc = f.contentDocument, win = f.contentWindow;
        await doc.fonts.ready;
        await frames();
        out.push({ path, width, problems: measure(doc, win, width) });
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


def table_pages(build_dir: Path) -> list[str]:
    """Every built docs page that holds a Markdown table, as a site path."""
    docs = build_dir / "docs"
    if not docs.is_dir():
        raise FileNotFoundError(f"{docs} does not exist: build the site first")
    pages = []
    for html in sorted(docs.rglob("index.html")):
        text = html.read_text(encoding="utf-8", errors="replace")
        if TABLE_MARKER in text and 'class="prose' in text:
            pages.append("/" + html.relative_to(build_dir).as_posix())
    return pages


def harness_html(pages: list[str]) -> bytes:
    html = (
        HARNESS.replace("__PAGES__", json.dumps(pages))
        .replace("__WIDTHS__", json.dumps(list(WIDTHS)))
        .replace("__HEIGHT__", str(VIEWPORT_HEIGHT))
        .replace("__MIN_COLUMN__", str(MIN_COLUMN_AT_1440))
        .replace("__RESULT__", RESULT_PATH)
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
        f"--window-size={max(WIDTHS) + 40},{VIEWPORT_HEIGHT}",
        url,
    ]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        cmd.insert(1, "--no-sandbox")
    return cmd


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
        with tempfile.TemporaryDirectory(prefix="docs-layout-chrome-") as profile:
            log_path = Path(profile) / "chrome-stderr.log"
            with open(log_path, "w", encoding="utf-8") as log:
                # stderr goes to a file, never a pipe nobody reads: a chatty
                # Chrome would otherwise block on a full pipe buffer.
                proc = subprocess.Popen(chrome_command(chrome, profile, url), stdout=subprocess.DEVNULL, stderr=log)
                try:
                    deadline = time.monotonic() + TIMEOUT_SECONDS
                    while not run.done.wait(1):
                        exited = proc.poll()
                        if exited is not None or time.monotonic() > deadline:
                            break
                finally:
                    proc.terminate()
                    try:
                        proc.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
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
        pages = ["/" + p.lstrip("/") for p in args.page] or table_pages(build_dir)
        if not pages:
            print("check-docs-layout: no docs page holds a table; nothing to measure", file=sys.stderr)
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
        print(f"check-docs-layout: {len(failures)} page/width pair(s) break DESIGN.md \"Tables and wide content\"", file=sys.stderr)
        return 1
    print(f"check-docs-layout: {len(pages)} docs page(s) with tables hold the layout at {', '.join(map(str, WIDTHS))}px")
    return 0


if __name__ == "__main__":
    sys.exit(main())
