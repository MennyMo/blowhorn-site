#!/usr/bin/env python3
"""Pins the rules publish-dmg.yml must keep for the Windows preview build: an optional
windows_run_id in both triggers, the Windows build fetched and verified before the DMG and
before any release exists, least privilege for the token that reads the run, the product
token only where it is needed, and the post-publish jobs unchanged."""

import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "publish-dmg.yml"


class PublishDmgWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text()
        cls.doc = yaml.safe_load(cls.text)
        cls.triggers = cls.doc.get(True) or cls.doc.get("on")
        cls.fetch = cls.doc["jobs"]["fetch"]
        cls.steps = {step.get("name") or step.get("uses"): step for step in cls.fetch["steps"]}
        cls.order = [step.get("name") or step.get("uses") for step in cls.fetch["steps"]]

    def test_windows_run_id_is_optional_in_both_triggers(self):
        manual = self.triggers["workflow_dispatch"]["inputs"]["windows_run_id"]
        self.assertFalse(manual.get("required", False))
        self.assertEqual(manual["default"], "")
        self.assertEqual(self.triggers["repository_dispatch"]["types"], ["publish-dmg"])
        resolve = self.steps["Resolve inputs"]["env"]["IN_WINDOWS_RUN_ID"]
        self.assertIn("github.event.inputs.windows_run_id", resolve)
        self.assertIn("github.event.client_payload.windows_run_id", resolve)

    def test_the_windows_build_is_verified_before_the_dmg_and_staged_into_the_artifact(self):
        windows = self.order.index("Fetch and verify the Windows preview build")
        self.assertLess(self.order.index("Resolve inputs"), windows)
        self.assertLess(windows, self.order.index("Download DMG"))
        upload = [step for step in self.fetch["steps"] if str(step.get("uses", "")).startswith("actions/upload-artifact")]
        self.assertEqual(len(upload), 1)
        self.assertEqual(upload[0]["with"]["path"], "dist/")
        step = self.steps["Fetch and verify the Windows preview build"]
        self.assertEqual(step["run"], "make dmg-windows")
        self.assertEqual(step["id"], "windows")
        self.assertEqual(step["env"]["WINDOWS_RUN_ID"], "${{ steps.resolve.outputs.windows_run_id }}")
        self.assertEqual(step["env"]["VERSION"], "${{ steps.resolve.outputs.version }}")
        self.assertEqual(self.fetch["outputs"]["windows"], "${{ steps.windows.outputs.windows }}")

    def test_the_fetch_token_reads_runs_and_writes_nothing(self):
        self.assertEqual(self.fetch["permissions"], {"contents": "read", "actions": "read"})
        self.assertEqual(self.doc["permissions"], {"contents": "read"})
        self.assertEqual(self.doc["jobs"]["publish"]["permissions"], {"contents": "write"})
        for job in self.doc["jobs"].values():
            for step in job["steps"]:
                if str(step.get("uses", "")).startswith("actions/checkout") and job is self.fetch:
                    self.assertFalse(step["with"]["persist-credentials"])

    def test_the_product_token_reaches_only_the_dmg_download_and_the_windows_step(self):
        holders = sorted(
            f"{job_name}/{step.get('name') or step.get('uses')}"
            for job_name, job in self.doc["jobs"].items()
            for step in job["steps"]
            if "DMG_SOURCE_TOKEN" in str(step)
        )
        self.assertEqual(holders, ["fetch/Download DMG", "fetch/Fetch and verify the Windows preview build"])
        token = self.steps["Fetch and verify the Windows preview build"]["env"]["PRODUCT_TOKEN"]
        self.assertEqual(token, "${{ steps.resolve.outputs.windows_run_id != '' && secrets.DMG_SOURCE_TOKEN || '' }}")
        self.assertEqual(self.steps["Fetch and verify the Windows preview build"]["env"]["GH_TOKEN"], "${{ github.token }}")

    def test_nothing_here_signs_or_holds_a_windows_signing_secret(self):
        for name, job in self.doc["jobs"].items():
            self.assertNotIn("environment", job, name)
            self.assertNotIn("self-hosted", str(job.get("runs-on")), name)
            for step in job["steps"]:
                for key in (step.get("env") or {}):
                    self.assertFalse(key.startswith("WINDOWS_PREVIEW"), f"{name}: {key}")
                for key in (step.get("with") or {}):
                    self.assertFalse(key.startswith("WINDOWS_PREVIEW"), f"{name}: {key}")
        self.assertFalse(any(key.startswith("WINDOWS_PREVIEW") for key in (self.doc.get("env") or {})))

    def test_the_post_publish_jobs_still_run_after_a_public_release(self):
        pin = self.doc["jobs"]["pin"]
        docs = self.doc["jobs"]["docs"]
        self.assertEqual(pin["needs"], ["fetch", "publish"])
        self.assertEqual(docs["needs"], ["fetch", "publish"])
        self.assertEqual(
            pin["if"],
            "needs.publish.result == 'success' && needs.fetch.outputs.draft == 'false' && needs.fetch.outputs.prerelease == 'false'",
        )
        self.assertEqual(docs["if"], "needs.publish.result == 'success' && needs.fetch.outputs.draft == 'false'")
        self.assertIn("make dmg-pin-download", pin["steps"][-1]["run"])
        self.assertEqual(docs["steps"][-1]["run"], "make dmg-sync-docs")

    def test_the_make_target_runs_the_windows_script(self):
        planned = subprocess.run(["make", "--no-print-directory", "-n", "-C", str(ROOT), "dmg-windows"], capture_output=True, text=True, check=True)
        self.assertEqual(planned.stdout.strip(), "python3 .github/scripts/publish-dmg/windows.py")


if __name__ == "__main__":
    unittest.main()
