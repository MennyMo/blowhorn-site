"""The Windows smoke's stand-in Cloud fills the contract suite's time placeholders, so an engine that reads run
events typed is answered real timestamps (an unfilled one made the claimed-report tick end as if the store were down)."""

import json
import sys
import unittest
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "build-windows"))
import tick_stub  # noqa: E402


class FilledTest(unittest.TestCase):
    def test_days_and_hours_before_now_in_the_suites_form(self):
        now = datetime(2026, 12, 2, 1, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(tick_stub.filled('"{now_minus_14d_6h}"', now), '"2026-11-17T19:00:00Z"')
        self.assertEqual(tick_stub.filled('"{now_minus_2d}" {other}', now), '"2026-11-30T01:00:00Z" {other}')

    def test_no_answer_the_stand_in_sends_carries_a_placeholder(self):
        stand = tick_stub.Stand().start()
        try:
            for route in tick_stub.ROUTES:
                if route["method"] != "GET":
                    continue
                with urllib.request.urlopen(stand.base + route["path"], timeout=10) as answer:
                    text = answer.read().decode()
                self.assertNotIn("{now_minus", text, route["path"])
                json.loads(text)
        finally:
            stand.stop()


if __name__ == "__main__":
    unittest.main()
