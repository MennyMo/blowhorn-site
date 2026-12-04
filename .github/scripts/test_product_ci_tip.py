"""Pins .github/scripts/product-ci-tip/dispatch_tip.py and its workflow."""

import datetime
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".github" / "scripts" / "product-ci-tip"))

import dispatch_tip  # noqa: E402

TIP = "a" * 40
NOW = datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc)
OLD = "2026-12-04T11:30:00Z"


def run(sha=TIP, status="completed", conclusion="success", run_id=1):
    return {"id": run_id, "display_title": f"Product CI {sha}", "status": status, "conclusion": conclusion}


class DecideTest(unittest.TestCase):
    def test_a_settled_tip_with_no_run_is_dispatched(self):
        self.assertTrue(dispatch_tip.decide(TIP, OLD, [], NOW)[0])

    def test_a_young_tip_waits_for_the_merges_to_settle(self):
        dispatch, reason = dispatch_tip.decide(TIP, "2026-12-04T11:55:00Z", [], NOW)
        self.assertFalse(dispatch)
        self.assertIn("settle", reason)

    def test_a_tip_that_is_not_a_full_sha_is_never_dispatched(self):
        self.assertFalse(dispatch_tip.decide("abc", OLD, [], NOW)[0])

    def test_queued_running_green_and_red_runs_for_the_tip_are_left_alone(self):
        for existing in (run(status="queued", conclusion=None), run(status="in_progress", conclusion=None), run(), run(conclusion="failure")):
            self.assertFalse(dispatch_tip.decide(TIP, OLD, [existing], NOW)[0], existing)

    def test_a_cancelled_run_is_dispatched_again(self):
        self.assertTrue(dispatch_tip.decide(TIP, OLD, [run(conclusion="cancelled")], NOW)[0])

    def test_a_run_for_another_commit_does_not_count(self):
        self.assertTrue(dispatch_tip.decide(TIP, OLD, [run(sha="b" * 40)], NOW)[0])

    def test_two_active_runs_hold_the_next_dispatch_back(self):
        busy = [run(sha="b" * 40, status="in_progress", conclusion=None, run_id=2), run(sha="c" * 40, status="queued", conclusion=None, run_id=3)]
        dispatch, reason = dispatch_tip.decide(TIP, OLD, busy, NOW)
        self.assertFalse(dispatch)
        self.assertIn("already active", reason)


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / ".github" / "workflows" / "product-ci-tip.yml").read_text()
        self.workflow = yaml.safe_load(self.text)
        self.triggers = self.workflow.get("on") or self.workflow.get(True)

    def test_it_runs_on_a_schedule_and_by_hand_and_nothing_else(self):
        self.assertEqual(set(self.triggers), {"schedule", "workflow_dispatch"})

    def test_it_can_dispatch_workflows_and_nothing_else(self):
        self.assertEqual(self.workflow["permissions"], {"contents": "read", "actions": "write"})

    def test_the_source_token_reaches_only_the_decide_step(self):
        job = next(iter(self.workflow["jobs"].values()))
        holders = [step.get("name") for step in job["steps"] if "DMG_SOURCE_TOKEN" in yaml.safe_dump(step)]
        self.assertEqual(holders, ["Dispatch Product CI for the product tip when it has no run"])
        self.assertNotIn("secrets.", yaml.safe_dump({k: v for k, v in job.items() if k != "steps"}))

    def test_a_second_run_never_overlaps_the_first(self):
        self.assertEqual(self.workflow["concurrency"]["cancel-in-progress"], False)


if __name__ == "__main__":
    unittest.main()
