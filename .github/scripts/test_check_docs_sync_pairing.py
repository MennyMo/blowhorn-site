#!/usr/bin/env python3
"""Unit tests for the docs-sync pairing check.

Run with `make test-scripts` (CI runs it too).
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_docs_sync_pairing as check


class DocsPaths(unittest.TestCase):
    def test_only_the_synced_docs_tree_counts(self):
        self.assertEqual(
            check.docs_paths([
                "content/en/docs/_index.md",
                "content/en/docs/how-to/install.md",
                "content/en/blog/hello.md",
                "content/en/docs",
                "docs/how-to/install.md",
                "content/en/documentation/foo.md",
            ]),
            [
                "content/en/docs/_index.md",
                "content/en/docs/how-to/install.md",
                "content/en/docs",
            ],
        )

    def test_blowhorn_site_issue_is_not_a_product_pr(self):
        self.assertFalse(check.has_matching_blowhorn_pr("See blowhorn-site#123"))
        self.assertFalse(check.has_matching_blowhorn_pr("See acme/blowhorn#123"))
        self.assertFalse(check.has_matching_blowhorn_pr("See blowhorn-ai/blowhorn-site#123"))
        self.assertFalse(check.has_matching_blowhorn_pr("https://github.com/blowhorn-ai/blowhorn-site/pull/123"))
        self.assertFalse(check.has_matching_blowhorn_pr("https://github.com/blowhorn-ai/blowhorn/issues/123"))

    def test_accepted_link_forms(self):
        self.assertTrue(check.has_matching_blowhorn_pr(
            "Paired with https://github.com/blowhorn-ai/blowhorn/pull/123"))
        self.assertTrue(check.has_matching_blowhorn_pr(
            "Paired with https://github.com/blowhorn-ai/blowhorn/pull/123#issuecomment-1"))
        self.assertTrue(check.has_matching_blowhorn_pr("See blowhorn-ai/blowhorn#99"))
        self.assertTrue(check.has_matching_blowhorn_pr("See blowhorn#99 for the product change."))
        self.assertTrue(check.has_matching_blowhorn_pr("See (blowhorn#99)."))


class Pairing(unittest.TestCase):
    docs = ["content/en/docs/how-to/install.md"]

    def test_no_docs_change_passes_without_a_link(self):
        self.assertEqual(check.check(["content/en/blog/x.md"], "", [], "feature"), [])

    def test_docs_change_without_link_or_label_fails(self):
        failures = check.check(self.docs, "Please review.", [], "feature")
        self.assertEqual(len(failures), 1)
        self.assertIn("content/en/docs/how-to/install.md", failures[0])
        self.assertIn("site-only", failures[0])
        self.assertIn("https://github.com/blowhorn-ai/blowhorn/pull/123", failures[0])
        self.assertNotIn("\u2014", failures[0])

    def test_site_only_label_passes(self):
        self.assertEqual(check.check(self.docs, "", ["area/docs", "site-only"], "feature"), [])

    def test_matching_link_passes(self):
        self.assertEqual(
            check.check(self.docs, "Pairs with blowhorn#42", [], "feature"),
            [],
        )

    def test_official_docs_sync_passes(self):
        body = (
            "Syncs the user docs from blowhorn-ai/blowhorn@master.\n"
            "Source: blowhorn-ai/blowhorn@abc123.\n"
        )
        self.assertEqual(check.check(self.docs, body, [], "docs-sync"), [])
        # A random branch named docs-sync without the official source line does not pass.
        self.assertTrue(check.check(self.docs, "please merge", [], "docs-sync"))
        # Official wording on some other branch still needs a PR link or label.
        self.assertTrue(check.check(self.docs, body, [], "my-docs-sync"))

    def test_main_event_and_paths_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            paths = root / "paths.txt"
            paths.write_text("content/en/docs/_index.md\n", encoding="utf-8")
            event = root / "event.json"
            event.write_text(json.dumps({
                "pull_request": {
                    "body": "No product link.",
                    "head": {"ref": "feature", "sha": "a" * 40},
                    "base": {"sha": "b" * 40},
                    "labels": [],
                }
            }), encoding="utf-8")
            env = {
                "GITHUB_EVENT_PATH": str(event),
                "PR_PATHS_FILE": str(paths),
            }
            for key in ("PR_BODY", "PR_BODY_FILE", "PR_LABELS", "PR_HEAD_REF"):
                os.environ.pop(key, None)
            with mock.patch.dict(os.environ, env, clear=False):
                self.assertEqual(check.main([]), 1)
            event.write_text(json.dumps({
                "pull_request": {
                    "body": "See blowhorn-ai/blowhorn#7",
                    "head": {"ref": "feature", "sha": "a" * 40},
                    "base": {"sha": "b" * 40},
                    "labels": [],
                }
            }), encoding="utf-8")
            with mock.patch.dict(os.environ, env, clear=False):
                self.assertEqual(check.main([]), 0)


if __name__ == "__main__":
    unittest.main()
