#!/usr/bin/env python3
"""Fail if the built /download/ page's Windows card or its waitlist form is wrong.

Reads public/download/index.html (the built output) and data/download.json.
The Windows card has two states: with the pinned release's `windows` field
the preview card (with the installer link) shows, without it the coming-soon
card shows. Either way the page must carry exactly one Windows card, with the
email waitlist form: posting to the signup service with topic "windows", a
honeypot, an accessible field and status line, and the state's toggle label
and confirmation.

Usage: check_download_page.py [BUILD_DIR] [DOWNLOAD_JSON]
"""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENDPOINT = "https://api.blowhorn.ai/api/waitlist"
WORDING = {
    "preview": ("Notify me of the full release", "You are on the list! We will email you when the full Windows release is ready."),
    "soon": ("Notify me when available", "You are on the list! We will email you when Blowhorn for Windows is ready."),
}


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.elements: list[tuple[str, dict[str, str | None]]] = []
        self.text: dict[str, str] = {}
        self._open: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if attrs.get("id"):
            self._open.append(attrs["id"])
            self.text[attrs["id"]] = ""
        else:
            self._open.append("")

    def handle_endtag(self, tag):
        if self._open:
            self._open.pop()

    def handle_data(self, data):
        for ident in self._open:
            if ident:
                self.text[ident] += data

    def find(self, tag, **attrs):
        return [a for t, a in self.elements if t == tag and all((k in a) if v is None else a.get(k) == v for k, v in attrs.items())]

    def classes(self, name):
        return [a for _, a in self.elements if name in (a.get("class") or "").split()]


def problems(html: str, windows_recorded: bool) -> list[str]:
    page = Page()
    page.feed(html)
    state, other = ("preview", "soon") if windows_recorded else ("soon", "preview")
    card = {"preview": "download-card-windows", "soon": "download-card-soon"}
    found = []
    if len(page.classes(card[state])) != 1:
        found.append(f"expected exactly one {card[state]} card")
    if page.classes(card[other]):
        found.append(f"unexpected {card[other]} card for this pinned release")
    forms = page.find("form", id="windows-notify-form")
    if len(forms) != 1:
        return found + [f"expected exactly one windows-notify-form, found {len(forms)}"]
    form = forms[0]
    toggle, done = WORDING[state]
    if form.get("method") != "post" or form.get("action") != ENDPOINT:
        found.append(f"form must post to {ENDPOINT}")
    if form.get("data-done") != done:
        found.append(f"form data-done must be {done!r}")
    if page.text.get("windows-notify-toggle", "").strip() != toggle:
        found.append(f"toggle label must be {toggle!r}")
    if not page.find("button", id="windows-notify-toggle", type="button", hidden=None):
        found.append("the toggle must be a hidden-by-default button")
    if not page.find("input", type="hidden", name="topic", value="windows"):
        found.append('missing hidden topic "windows"')
    if not page.find("input", name="website", type="text", tabindex="-1"):
        found.append("missing honeypot field")
    if not page.find("label", **{"for": "windows-notify-email"}) or not page.find("input", id="windows-notify-email", type="email", placeholder="Email address"):
        found.append("the email field needs its label and placeholder")
    if not page.find("p", id="windows-notify-status", role="status", tabindex="-1"):
        found.append("missing status line")
    return found


def main(argv: list[str]) -> int:
    build = Path(argv[1] if len(argv) > 1 else "public")
    data = Path(argv[2]) if len(argv) > 2 else ROOT / "data" / "download.json"
    try:
        recorded = bool(json.loads(data.read_text(encoding="utf-8")).get("windows"))
        html = (build / "download" / "index.html").read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        print(f"check_download_page: {error}", file=sys.stderr)
        return 2
    found = problems(html, recorded)
    for item in found:
        print(f"::error::download/index.html: {item}")
    if found:
        return 1
    print(f"check_download_page: the {'preview' if recorded else 'coming-soon'} Windows card and its waitlist form are intact")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
