#!/usr/bin/env python3
"""Unit tests for the pull request em dash guard.

Run with `make test-scripts` (CI runs it too).
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_pr_emdash as check


class ContainsEmDash(unittest.TestCase):
    def test_real_em_dash_is_flagged(self):
        self.assertTrue(check.contains_em_dash("Wait\u2014what?"))

    def test_named_and_numeric_entities_are_flagged(self):
        self.assertTrue(check.contains_em_dash("Wait&mdash;what?"))
        self.assertTrue(check.contains_em_dash("Wait&#8212;what?"))
        self.assertTrue(check.contains_em_dash("Wait&#x2014;what?"))
        self.assertTrue(check.contains_em_dash("Wait&MDASH;what?"))
        self.assertTrue(check.contains_em_dash("Wait&#x2014;what?".replace("x", "X")))

    def test_hyphen_and_double_hyphen_flags_pass(self):
        self.assertFalse(check.contains_em_dash("Wait - what?"))
        self.assertFalse(check.contains_em_dash("blowhorn setup --yes"))
        self.assertFalse(check.contains_em_dash("<!-- comment -->"))

    def test_en_dash_and_empty_pass(self):
        self.assertFalse(check.contains_em_dash("2019\u20132020"))
        self.assertFalse(check.contains_em_dash(""))
        self.assertFalse(check.contains_em_dash(None))

    def test_literal_escape_is_not_the_character(self):
        self.assertFalse(check.contains_em_dash(r"use \u2014 in a string"))


class CheckAndMain(unittest.TestCase):
    def test_title_or_body_fails_with_hyphen_guidance(self):
        failures = check.check("Wait\u2014what?", "fine")
        self.assertEqual(len(failures), 1)
        self.assertIn("hyphen", failures[0])
        self.assertNotIn("\u2014", failures[0])
        self.assertEqual(check.check("Fine title", "body with &mdash; here"), failures)

    def test_clean_title_and_body_pass(self):
        self.assertEqual(check.check("Add a hyphen rule", "See blowhorn setup --yes."), [])

    def test_main_reads_event_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            event = Path(tmp) / "event.json"
            event.write_text(json.dumps({
                "pull_request": {
                    "title": "Wait\u2014what?",
                    "body": "A normal body.",
                }
            }), encoding="utf-8")
            env = {"GITHUB_EVENT_PATH": str(event)}
            with mock.patch.dict(os.environ, env, clear=False):
                # Drop any leftover title/body from the caller.
                for key in ("PR_TITLE", "PR_BODY", "PR_BODY_FILE"):
                    os.environ.pop(key, None)
                self.assertEqual(check.main([]), 1)

    def test_main_cli_overrides_and_passes(self):
        self.assertEqual(check.main(["--title", "Clean title", "--body", "Clean body."]), 0)


if __name__ == "__main__":
    unittest.main()
