#!/usr/bin/env python3
"""Fail if the built /download/ page breaks its structure (layouts/download.html).

Reads public/download/index.html (the built output) and data/download.json.

- The hero's setup step 1 is a [data-os-switch] with the Mac option, whose
  Download goes to /download/thanks/. With the pinned release's `windows`
  field it also has a hidden Windows option whose Download is that release's
  installer; without it, there is no Windows option (download.js then keeps
  the Mac step for a Windows visitor).
- The Mac card (#download-status) carries the pinned version and the repo and
  alias download.js reads.
- The Windows card has two states: with the `windows` field the preview card
  (with the installer link) shows, without it the coming-soon card shows.
  Either way the page carries exactly one Windows card, with the email
  waitlist form: posting to the signup service with topic "windows", a
  honeypot, an accessible field and status line, and the state's toggle
  label and confirmation.
- The command line has two cards, never the old combined "Blowhorn command"
  card: the Blowhorn CLI (its install guide section and the CLI reference)
  and blowhorn-axi (its npm install and npx commands, its docs, and the
  version slot download.js fills from the newest axi-vX.Y.Z release). The
  Windows pointers card links its ZIP.

Usage: check_download_page.py [BUILD_DIR] [DOWNLOAD_JSON]
"""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENDPOINT = "https://api.blowhorn.ai/api/waitlist"
REPO = "blowhorn-ai/blowhorn-site"
WORDING = {
    "preview": ("Notify me of the full release", "You are on the list! We will email you when the full Windows release is ready."),
    "soon": ("Notify me when available", "You are on the list! We will email you when Blowhorn for Windows is ready."),
}
THANKS = "/download/thanks/"
CLI_GUIDE = "/docs/how-to/set-up/install-the-app/#the-blowhorn-command"
CLI_REFERENCE = "/docs/reference/cli/"
AXI_DOCS = "/docs/reference/cli/blowhorn-axi/"
AXI_INSTALL = "npm install -g blowhorn-axi"
AXI_RUN = "npx blowhorn-axi"
OLD_COMMAND_TITLE = "The Blowhorn command"
POINTERS_ZIP = "/downloads/blowhorn-cursors-windows.zip"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag: str, attrs: dict[str, str | None], parent: "Node | None") -> None:
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list[Node | str] = []

    def classes(self) -> list[str]:
        return (self.attrs.get("class") or "").split()

    def walk(self):
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()

    def text(self) -> str:
        parts = []
        for child in self.children:
            parts.append(child if isinstance(child, str) else child.text())
        return " ".join("".join(parts).split())

    def find(self, tag: str | None = None, cls: str | None = None, **attrs) -> list["Node"]:
        """Descendants by tag, class and attributes (None: present, any value)."""
        found = []
        for node in self.walk():
            if tag and node.tag != tag:
                continue
            if cls and cls not in node.classes():
                continue
            if all((k in node.attrs) if v is None else node.attrs.get(k) == v for k, v in attrs.items()):
                found.append(node)
        return found

    def hrefs(self) -> list[str]:
        return [a.attrs.get("href") or "" for a in self.find("a")]


class Tree(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self._at = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self._at)
        self._at.children.append(node)
        if tag not in VOID:
            self._at = node

    def handle_startendtag(self, tag, attrs):
        self._at.children.append(Node(tag, dict(attrs), self._at))

    def handle_endtag(self, tag):
        node = self._at
        while node is not self.root and node.tag != tag:
            node = node.parent
        if node is not self.root:
            self._at = node.parent

    def handle_data(self, data):
        self._at.children.append(data)


def parse(html: str) -> Node:
    tree = Tree()
    tree.feed(html)
    tree.close()
    return tree.root


def installer_url(version: str) -> str:
    return f"https://github.com/{REPO}/releases/download/v{version}/Blowhorn-{version}-x64-setup.exe"


def one(found: list[str], nodes: list[Node], what: str) -> Node | None:
    if len(nodes) != 1:
        found.append(f"expected exactly one {what}, found {len(nodes)}")
        return None
    return nodes[0]


def windows_problems(page: Node, windows_recorded: bool) -> list[str]:
    state, other = ("preview", "soon") if windows_recorded else ("soon", "preview")
    card = {"preview": "download-card-windows", "soon": "download-card-soon"}
    found = []
    if len(page.find(cls=card[state])) != 1:
        found.append(f"expected exactly one {card[state]} card")
    if page.find(cls=card[other]):
        found.append(f"unexpected {card[other]} card for this pinned release")
    forms = page.find("form", id="windows-notify-form")
    if len(forms) != 1:
        return found + [f"expected exactly one windows-notify-form, found {len(forms)}"]
    form = forms[0]
    toggle, done = WORDING[state]
    if form.attrs.get("method") != "post" or form.attrs.get("action") != ENDPOINT:
        found.append(f"form must post to {ENDPOINT}")
    if form.attrs.get("data-done") != done:
        found.append(f"form data-done must be {done!r}")
    toggles = page.find("button", id="windows-notify-toggle")
    if not toggles or toggles[0].text() != toggle:
        found.append(f"toggle label must be {toggle!r}")
    if not page.find("button", id="windows-notify-toggle", type="button", hidden=None):
        found.append("the toggle must be a hidden-by-default button")
    if not form.find("input", type="hidden", name="topic", value="windows"):
        found.append('missing hidden topic "windows"')
    if not form.find("input", name="website", type="text", tabindex="-1"):
        found.append("missing honeypot field")
    if not page.find("label", **{"for": "windows-notify-email"}) or not form.find("input", id="windows-notify-email", type="email", placeholder="Email address"):
        found.append("the email field needs its label and placeholder")
    if not form.find("p", id="windows-notify-status", role="status", tabindex="-1"):
        found.append("missing status line")
    return found


def hero_problems(page: Node, windows_recorded: bool, version: str) -> list[str]:
    found: list[str] = []
    start = one(found, page.find(cls="download-start"), "setup panel (.download-start)")
    if start is None:
        return found
    switch = one(found, start.find(cls="download-step", **{"data-os-switch": None}), "step 1 switch (.download-step[data-os-switch])")
    if switch is None:
        return found
    macs = switch.find(**{"data-os": "mac"})
    if len(macs) != 1 or "hidden" in macs[0].attrs:
        found.append("step 1 needs exactly one visible Mac option")
    elif THANKS not in macs[0].hrefs():
        found.append(f"step 1's Mac Download must go to {THANKS}")
    windows = switch.find(**{"data-os": "windows"})
    if windows_recorded:
        if len(windows) != 1 or "hidden" not in windows[0].attrs:
            found.append("with the Windows preview recorded, step 1 needs exactly one hidden Windows option")
        elif installer_url(version) not in windows[0].hrefs():
            found.append(f"step 1's Windows Download must be {installer_url(version)}")
    elif windows:
        found.append("without the Windows preview recorded, step 1 must have no Windows option")
    return found


def mac_problems(page: Node, version: str) -> list[str]:
    found: list[str] = []
    card = one(found, page.find(id="download-status"), "Mac card (#download-status)")
    if card is None:
        return found
    if card.attrs.get("data-version") != version:
        found.append(f"#download-status data-version must be the pinned {version}")
    if card.attrs.get("data-repo") != REPO or card.attrs.get("data-asset") != "Blowhorn-mac.dmg":
        found.append(f"#download-status must name data-repo {REPO} and data-asset Blowhorn-mac.dmg")
    if THANKS not in card.hrefs():
        found.append(f"the Mac card's Download must go to {THANKS}")
    return found


def tool_problems(page: Node) -> list[str]:
    found: list[str] = []
    if any(h.text() == OLD_COMMAND_TITLE for tag in ("h2", "h3", "h4") for h in page.find(tag)):
        found.append(f"the combined {OLD_COMMAND_TITLE!r} card is back; the CLI and blowhorn-axi have a card each")
    cli = one(found, page.find(cls="download-card-cli"), "Blowhorn CLI card (.download-card-cli)")
    if cli is not None:
        for href in (CLI_GUIDE, CLI_REFERENCE):
            if href not in cli.hrefs():
                found.append(f"the CLI card must link {href}")
    axi = one(found, page.find(cls="download-card-axi"), "blowhorn-axi card (.download-card-axi)")
    if axi is not None:
        if not any(AXI_INSTALL in code.text() for code in axi.find("code")):
            found.append(f"the blowhorn-axi card must show {AXI_INSTALL!r}")
        if not any(code.text() == AXI_RUN for code in axi.find("code", **{"data-copy": None})):
            found.append(f"the blowhorn-axi card must show {AXI_RUN!r} as a copyable command (code[data-copy])")
        if AXI_DOCS not in axi.hrefs():
            found.append(f"the blowhorn-axi card must link its docs, {AXI_DOCS}")
        if len(axi.find(**{"data-release": "axi-version"})) != 1:
            found.append('the blowhorn-axi card needs one [data-release="axi-version"] for its version')
    pointers = one(found, page.find(cls="download-card-pointers"), "Windows pointers card (.download-card-pointers)")
    if pointers is not None and POINTERS_ZIP not in pointers.hrefs():
        found.append(f"the Windows pointers card must link {POINTERS_ZIP}")
    return found


def problems(html: str, windows_recorded: bool, version: str) -> list[str]:
    page = parse(html)
    main = page.find("main")
    if not main:
        return ["no <main>"]
    page = main[0]
    return (
        hero_problems(page, windows_recorded, version)
        + mac_problems(page, version)
        + windows_problems(page, windows_recorded)
        + tool_problems(page)
    )


def main(argv: list[str]) -> int:
    build = Path(argv[1] if len(argv) > 1 else "public")
    data = Path(argv[2]) if len(argv) > 2 else ROOT / "data" / "download.json"
    try:
        pinned = json.loads(data.read_text(encoding="utf-8"))
        html = (build / "download" / "index.html").read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        print(f"check_download_page: {error}", file=sys.stderr)
        return 2
    recorded = bool(pinned.get("windows"))
    found = problems(html, recorded, str(pinned.get("version", "")))
    for item in found:
        print(f"::error::download/index.html: {item}")
    if found:
        return 1
    print(
        f"check_download_page: setup steps, Mac card, the {'preview' if recorded else 'coming-soon'} "
        "Windows card and its waitlist form, the CLI and blowhorn-axi cards and the pointers card are intact"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
