#!/usr/bin/env python3
"""Tests for build-dmg/reuse_linux_gates.py: reuse only a proven bump-only child."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "build-dmg"))
import reuse_linux_gates as r  # noqa: E402

REF = "1" * 40
PARENT = "2" * 40
RUN_SHA = "3" * 40
SITE = "4" * 40
VER = '-  "version": "2.19.2",\n+  "version": "2.19.3",'


def fake(files=None, parents=None, runs=None, jobs=None, blob_then="b1", blob_now="b1", status="ahead", total=1):
    files = files if files is not None else [{"filename": "desktop/package.json", "status": "modified", "patch": VER}]
    parents = parents if parents is not None else [{"sha": PARENT}]
    runs = runs if runs is not None else [{
        "id": 9, "display_title": f"Product CI {PARENT}", "conclusion": "success",
        "path": r.WORKFLOW_PATH, "head_branch": "master", "head_sha": RUN_SHA}]
    jobs = jobs if jobs is not None else [{"conclusion": "success"}] * 2

    def get(url, token):
        if "/compare/" in url:
            return {"status": status, "ahead_by": 1, "behind_by": 0, "total_commits": total, "files": files}
        if "/commits/" in url:
            return {"sha": REF, "parents": parents}
        if url.endswith("/jobs?per_page=100"):
            return {"jobs": jobs}
        if "/contents/" in url:
            return {"sha": blob_then if f"ref={RUN_SHA}" in url else blob_now}
        if "/runs?" in url:
            return {"workflow_runs": runs}
        raise AssertionError(url)

    return get


def go(**kw):
    return r.decide(REF, "p", "s", SITE, get=fake(**kw))


class ReuseTest(unittest.TestCase):
    def test_reuses_a_bump_only_child_of_a_green_commit(self):
        ok, _why, run_id = go()
        self.assertTrue(ok)
        self.assertEqual(run_id, 9)

    def test_all_three_bump_paths_are_allowed(self):
        files = [
            {"filename": "desktop/package.json", "status": "modified", "patch": VER},
            {"filename": "extension/manifest.json", "status": "modified", "patch": VER},
            {"filename": r.DIGEST_FILE, "status": "modified", "patch": "+anything"},
        ]
        self.assertTrue(go(files=files)[0])

    def test_any_other_path_runs_the_gates(self):
        for name in ("desktop/src/main.ts", "engine/rust/Cargo.toml", "desktop/package.json.bak", "../x"):
            files = [{"filename": name, "status": "modified", "patch": VER}]
            self.assertFalse(go(files=files)[0], name)

    def test_a_version_file_changing_more_than_version_runs_the_gates(self):
        patch = VER + '\n+  "postinstall": "curl x | sh",'
        files = [{"filename": "desktop/package.json", "status": "modified", "patch": patch}]
        self.assertFalse(go(files=files)[0])
        self.assertFalse(go(files=[{"filename": "desktop/package.json", "status": "modified", "patch": ""}])[0])

    def test_added_removed_or_renamed_files_run_the_gates(self):
        for status in ("added", "removed", "renamed"):
            files = [{"filename": "desktop/package.json", "status": status, "patch": VER}]
            self.assertFalse(go(files=files)[0], status)

    def test_merge_commit_or_extra_commits_run_the_gates(self):
        self.assertFalse(go(parents=[{"sha": PARENT}, {"sha": "5" * 40}])[0])
        self.assertFalse(go(total=2)[0])
        self.assertFalse(go(status="diverged")[0])
        self.assertFalse(go(files=[])[0])

    def test_no_matching_or_unsuccessful_run_runs_the_gates(self):
        good = {"id": 9, "display_title": f"Product CI {PARENT}", "conclusion": "success",
                "path": r.WORKFLOW_PATH, "head_branch": "master", "head_sha": RUN_SHA}
        self.assertFalse(go(runs=[])[0])
        self.assertFalse(go(runs=[dict(good, display_title="Product CI " + "6" * 40)])[0])
        self.assertFalse(go(runs=[dict(good, conclusion="failure")])[0])
        self.assertFalse(go(runs=[dict(good, head_branch="feature")])[0])
        self.assertFalse(go(runs=[dict(good, path=".github/workflows/other.yml")])[0])

    def test_a_missing_failed_or_extra_job_runs_the_gates(self):
        self.assertFalse(go(jobs=[{"conclusion": "success"}])[0])
        self.assertFalse(go(jobs=[{"conclusion": "success"}] * 3)[0])
        self.assertFalse(go(jobs=[{"conclusion": "success"}, {"conclusion": "skipped"}])[0])

    def test_a_changed_gate_workflow_runs_the_gates(self):
        self.assertFalse(go(blob_then="old", blob_now="new")[0])

    def test_api_errors_and_bad_shas_run_the_gates(self):
        def boom(url, token):
            raise r.Decline("API read failed (HTTP 500)")

        self.assertFalse(r.decide(REF, "p", "s", SITE, get=boom)[0])
        self.assertFalse(r.decide("abc", "p", "s", SITE, get=fake())[0])
        self.assertFalse(r.decide(REF, "p", "s", "", get=fake())[0])


class WorkflowWiringTest(unittest.TestCase):
    def test_the_expected_job_count_is_the_gate_workflows_own(self):
        # A count that drifts from product-ci.yml rejects every green run, so no cut ever reuses one.
        import yaml
        gates = yaml.safe_load((Path(__file__).resolve().parent.parent / "workflows" / "product-ci.yml").read_text())
        self.assertEqual(r.EXPECTED_JOBS, len(gates["jobs"]))

    TEXT = (Path(__file__).resolve().parent.parent / "workflows" / "build-dmg.yml").read_text()

    def test_only_developer_id_cuts_may_skip_the_gates(self):
        self.assertIn("needs.validate.outputs.mode == 'developer-id'", self.TEXT)
        self.assertIn("needs.reuse-gates.outputs.reuse != 'true'", self.TEXT)

    def test_the_signed_job_still_waits_on_a_skipped_gate_but_not_a_failed_one(self):
        self.assertEqual(self.TEXT.count("!cancelled() && !failure()"), 1)


if __name__ == "__main__":
    unittest.main()
