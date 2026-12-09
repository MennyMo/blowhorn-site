#!/usr/bin/env python3
"""Brand page Cast (#cast) card layout regression tests.

Ensures .troop-grid cards stack character titles and descriptions above the
download pills so wide labels ("PNG, no background") do not overlap copy or
overflow the card bounds. Run with `make test-scripts-site` or `make test-scripts`.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRAND_HTML = ROOT / "layouts" / "brand.html"
SITE_CSS = ROOT / "assets" / "css" / "site.css"


def _rule_body(css: str, selector: str) -> str:
    pattern = re.compile(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", re.MULTILINE)
    matches = pattern.findall(css)
    if not matches:
        raise AssertionError(f"Selector {selector!r} not found in {SITE_CSS}")
    return "\n".join(matches)


class BrandCastLayoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = BRAND_HTML.read_text(encoding="utf-8")
        cls.css = SITE_CSS.read_text(encoding="utf-8")

    def test_brand_troop_grid_uses_troop_grid_class(self):
        self.assertIn('<ul class="mascot-grid troop-grid">', self.html)
        for group in (".Params.troops", ".Params.recruits", ".Params.troublemakers"):
            self.assertIn(f'partial "brand-troop-grid.html" (dict "items" {group})', self.html)

    def test_troop_grid_rules_override_mascot_grid_nowrap(self):
        mascot_pos = self.css.find(".mascot-grid .asset-meta")
        troop_pos = self.css.find(".troop-grid .asset-meta")
        self.assertGreater(mascot_pos, -1, ".mascot-grid .asset-meta must exist")
        self.assertGreater(
            troop_pos,
            mascot_pos,
            ".troop-grid .asset-meta must appear after .mascot-grid .asset-meta to override it",
        )

        body = _rule_body(self.css, ".troop-grid .asset-meta")
        self.assertRegex(body, r"flex-direction\s*:\s*column\s*;")
        self.assertRegex(body, r"align-items\s*:\s*stretch\s*;")
        self.assertRegex(body, r"gap\s*:")

    def test_troop_grid_copy_uses_full_card_width_and_wraps(self):
        div_body = _rule_body(self.css, ".troop-grid .asset-meta > div")
        self.assertRegex(div_body, r"width\s*:\s*100%\s*;")
        self.assertRegex(div_body, r"min-width\s*:\s*0\s*;")

        p_body = _rule_body(self.css, ".troop-grid .asset-meta p")
        self.assertRegex(p_body, r"overflow-wrap\s*:\s*break-word\s*;")

    def test_troop_grid_download_pills_wrap_and_stay_contained(self):
        gets_body = _rule_body(self.css, ".troop-grid .asset-gets")
        self.assertRegex(gets_body, r"flex-wrap\s*:\s*wrap\s*;")
        self.assertRegex(gets_body, r"justify-content\s*:\s*flex-start\s*;")
        self.assertRegex(gets_body, r"width\s*:\s*100%\s*;")

        get_body = _rule_body(self.css, ".troop-grid .asset-get")
        self.assertRegex(get_body, r"max-width\s*:\s*100%\s*;")


if __name__ == "__main__":
    unittest.main()
