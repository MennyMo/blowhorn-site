#!/usr/bin/env python3
"""Docs footer edit/view link selector alignment tests.

Ensures every edit/view link class rendered by layouts/_partials/page-edit-link.html
and layouts/_partials/docs-page-edit-link.html shares the muted dotted-underline
and hover styles in assets/css/site.css without being shadowed by inline rules
in layouts/docs/internal.html. Run with `make test-scripts-site` or `make test-scripts`.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE_CSS = ROOT / "assets" / "css" / "site.css"
INTERNAL_LAYOUT = ROOT / "layouts" / "docs" / "internal.html"
PUBLIC_EDIT_PARTIAL = ROOT / "layouts" / "_partials" / "docs-page-edit-link.html"
INTERNAL_EDIT_PARTIAL = ROOT / "layouts" / "_partials" / "page-edit-link.html"


def _find_rule_blocks(css: str) -> list[tuple[list[str], str]]:
    cleaned = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    blocks = []
    for m in re.finditer(r"([^{}@]+)\{([^{}]*)\}", cleaned):
        selectors = [s.strip() for s in m.group(1).split(",") if s.strip()]
        blocks.append((selectors, m.group(2)))
    return blocks


def _declarations_for(blocks: list[tuple[list[str], str]], selector: str) -> str:
    matched = [body for sels, body in blocks if selector in sels]
    if not matched:
        raise AssertionError(f"Selector {selector!r} not found in {SITE_CSS}")
    return "\n".join(matched)


class DocsFooterLinksTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = SITE_CSS.read_text(encoding="utf-8")
        cls.blocks = _find_rule_blocks(cls.css)
        cls.internal_layout = INTERNAL_LAYOUT.read_text(encoding="utf-8")
        cls.public_partial = PUBLIC_EDIT_PARTIAL.read_text(encoding="utf-8")
        cls.internal_partial = INTERNAL_EDIT_PARTIAL.read_text(encoding="utf-8")

    def test_partials_render_expected_classes(self):
        self.assertIn('class="docs-page-edit-link"', self.public_partial)
        self.assertIn('class="docs-page-meta-edit"', self.internal_partial)
        self.assertIn('class="docs-page-meta-view"', self.internal_partial)

    def test_all_footer_edit_and_view_links_share_site_css_styles(self):
        for cls_name in (".docs-page-edit-link", ".docs-page-meta-edit", ".docs-page-meta-view"):
            with self.subTest(selector=cls_name):
                body = _declarations_for(self.blocks, cls_name)
                self.assertRegex(body, r"color\s*:\s*var\(--ink-muted\)\s*;")
                self.assertRegex(body, r"text-decoration\s*:\s*underline\s*;")
                self.assertRegex(body, r"text-decoration-style\s*:\s*dotted\s*;")
                self.assertRegex(body, r"text-decoration-thickness\s*:\s*0\.5px\s*;")
                self.assertRegex(body, r"text-underline-offset\s*:\s*2px\s*;")

                hover_body = _declarations_for(self.blocks, f"{cls_name}:hover")
                self.assertRegex(hover_body, r"color\s*:\s*var\(--link\)\s*;")

    def test_internal_layout_does_not_shadow_footer_link_hover(self):
        self.assertNotRegex(
            self.internal_layout,
            r"\.docs-page-meta\s+a(?::hover)?\s*\{",
            "layouts/docs/internal.html must not shadow site.css footer link styles",
        )


if __name__ == "__main__":
    unittest.main()
