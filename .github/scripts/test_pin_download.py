#!/usr/bin/env python3
"""Tests for publish-dmg/pin-download.sh: run it in a clone of a throwaway remote.

After a public desktop release, data/download.json on master must pin the new
version and site.yml must run so the site redeploys. An already-pinned version
can still need a deploy. Draft, prerelease and older versions do nothing.
The optional `windows` field is written from the published release itself:
only when it carries Blowhorn-<version>-x64-setup.exe with a digest and its
.sha256. Real git and jq run; gh is a stand-in that records its arguments and
returns release data and deployment runs keyed by commit.

Run with `make test-scripts` (CI runs it too).
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("publish-dmg") / "pin-download.sh"
PINNED = '{"$schema":"../schemas/download.schema.json","version":"1.27.3"}'
SHA = "a439afe889e9fd7123dbd12d69f563716abffd730e1530411d2ec83dd261bb62"
SITE_RUN = "workflow run site.yml --ref master"


def release(version="1.28.0", windows=True, draft=False, sums=True, digest=f"sha256:{SHA}"):
    assets = [{"name": f"Blowhorn-{version}-mac-universal.dmg", "size": 274000000, "digest": "sha256:" + "b" * 64}]
    if windows:
        assets.append({"name": f"Blowhorn-{version}-x64-setup.exe", "size": 145991768, "digest": digest})
        if sums:
            assets.append({"name": f"Blowhorn-{version}-x64-setup.exe.sha256", "size": 96, "digest": "sha256:" + "c" * 64})
        assets.append({"name": "Blowhorn-Preview.cer", "size": 1088, "digest": "sha256:" + "d" * 64})
    return {"isDraft": draft, "assets": assets}


@unittest.skipUnless(shutil.which("git") and shutil.which("jq"), "needs git and jq")
class PinDownloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        bindir = self.tmp / "bin"
        bindir.mkdir()
        self.calls = self.tmp / "gh-calls"
        self.release = self.tmp / "release.json"
        self.deploy_runs = self.tmp / "deploy-runs.json"
        self.next_deploy_runs = self.tmp / "next-deploy-runs.json"
        self.fail_dispatch = self.tmp / "fail-dispatch"
        gh = bindir / "gh"
        gh.write_text(
            f'''#!/bin/sh
echo "$@" >> "{self.calls}"
case "$1 $2" in
  "release view") cat "{self.release}" ;;
  "run list")
    commit=
    while [ "$#" -gt 1 ]; do
      if [ "$1" = "--commit" ]; then
        commit=$2
        break
      fi
      shift
    done
    [ -n "$commit" ] || exit 2
    jq --arg commit "$commit" '.[$commit] // []' "{self.deploy_runs}"
    ;;
  "workflow run")
    if [ -f "{self.fail_dispatch}" ]; then
      rm "{self.fail_dispatch}"
      echo "workflow dispatch returned HTTP 500" >&2
      exit 1
    fi
    commit=$(git rev-parse origin/master) || exit 1
    jq --arg commit "$commit" '
      .[$commit] += [{{event: "workflow_dispatch", status: "queued", conclusion: ""}}]
    ' "{self.deploy_runs}" > "{self.next_deploy_runs}" || exit 1
    mv "{self.next_deploy_runs}" "{self.deploy_runs}"
    ;;
  *) exit 2 ;;
esac
'''
        )
        gh.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.com",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com",
            "GH_TOKEN": "test",
        }
        self.origin = self.tmp / "origin.git"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "master", str(self.origin))
        self.work = self.tmp / "work"
        self.git(self.tmp, "clone", "-q", str(self.origin), str(self.work))
        (self.work / "data").mkdir()
        (self.work / "data" / "download.json").write_text(PINNED)
        self.git(self.work, "add", ".")
        self.git(self.work, "commit", "-q", "-m", "seed")
        self.git(self.work, "push", "-q", "origin", "master")
        self.site_run_history({"event": "push", "status": "completed", "conclusion": "success"})

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def pin(self, version, draft="false", prerelease="false", published=None):
        if published is None:
            published = release(version.lstrip("v"), windows=False)
        if published is False:
            self.release.unlink(missing_ok=True)
        else:
            self.release.write_text(json.dumps(published))
        env = {**self.env, "VERSION": version, "DRAFT": draft, "PRERELEASE": prerelease}
        return subprocess.run([str(SCRIPT)], cwd=self.work, env=env, capture_output=True, text=True, timeout=60)

    def origin_file(self):
        return json.loads(self.git(self.tmp, "--git-dir", str(self.origin), "show", "master:data/download.json"))

    def origin_version(self):
        return self.origin_file()["version"]

    def gh_calls(self):
        return self.calls.read_text() if self.calls.exists() else ""

    def site_runs(self):
        return [line for line in self.gh_calls().splitlines() if line.startswith("workflow run")]

    def site_run_history(self, *runs):
        history = json.loads(self.deploy_runs.read_text()) if self.deploy_runs.exists() else {}
        history[self.origin_head()] = list(runs)
        self.deploy_runs.write_text(json.dumps(history))

    def origin_head(self):
        return self.git(self.tmp, "--git-dir", str(self.origin), "rev-parse", "master")

    def test_a_public_release_pins_master_and_redeploys(self):
        result = self.pin("v1.28.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_version(), "1.28.0")
        self.assertEqual(self.gh_calls(), f"release view v1.28.0 --json isDraft,assets\n{SITE_RUN}\n")
        self.assertNotIn("windows", self.origin_file())

    def test_the_file_keeps_its_schema_reference(self):
        self.pin("v1.28.0")
        blob = self.git(self.tmp, "--git-dir", str(self.origin), "show", "master:data/download.json")
        self.assertEqual(json.loads(blob)["$schema"], "../schemas/download.schema.json")

    def test_a_draft_changes_nothing(self):
        self.assertEqual(self.pin("v1.28.0", draft="true").returncode, 0)
        self.assertEqual(self.origin_version(), "1.27.3")
        self.assertEqual(self.gh_calls(), "")

    def test_a_prerelease_changes_nothing(self):
        self.assertEqual(self.pin("v1.28.0-rc.1", prerelease="true").returncode, 0)
        self.assertEqual(self.origin_version(), "1.27.3")
        self.assertEqual(self.gh_calls(), "")

    def test_the_pinned_version_with_a_successful_deploy_is_a_no_op(self):
        result = self.pin("v1.27.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already pins", result.stdout)
        self.assertIn(f"run list --workflow site.yml --branch master --commit {self.origin_head()} ", self.gh_calls())
        self.assertEqual(self.site_runs(), [])

    def test_rerun_dispatches_after_a_failed_request_without_another_commit(self):
        deployed_head = self.origin_head()
        self.fail_dispatch.touch()
        first = self.pin("v1.28.0")
        self.assertNotEqual(first.returncode, 0)
        self.assertIn("HTTP 500", first.stderr)
        self.assertEqual(self.origin_version(), "1.28.0")
        self.assertEqual(self.site_runs(), [SITE_RUN])
        pinned_head = self.origin_head()
        self.assertNotEqual(pinned_head, deployed_head)

        retry = self.pin("v1.28.0")
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertEqual(self.site_runs(), [SITE_RUN, SITE_RUN])
        self.assertEqual(self.origin_head(), pinned_head)

    def test_a_running_site_deploy_is_not_dispatched_twice(self):
        self.site_run_history({"event": "workflow_dispatch", "status": "in_progress", "conclusion": ""})
        result = self.pin("v1.27.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.site_runs(), [])

    def test_a_failed_deploy_or_a_pr_preview_does_not_block_recovery(self):
        self.site_run_history(
            {"event": "workflow_dispatch", "status": "completed", "conclusion": "failure"},
            {"event": "pull_request", "status": "completed", "conclusion": "success"},
        )
        result = self.pin("v1.27.3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.site_runs(), [SITE_RUN])

    def test_a_failed_workflow_lookup_exits_with_an_error(self):
        self.deploy_runs.unlink()
        result = self.pin("v1.27.3")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("could not check site.yml runs", result.stderr)
        self.assertEqual(self.site_runs(), [])

    def test_an_older_release_never_moves_the_site_back(self):
        result = self.pin("v1.27.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_version(), "1.27.3")
        self.assertEqual(self.gh_calls(), "")

    def test_numeric_order_not_string_order(self):
        result = self.pin("v1.100.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_version(), "1.100.0")

    def test_a_release_with_the_windows_preview_records_it(self):
        result = self.pin("v1.28.0", published=release())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.origin_file(),
            {"$schema": "../schemas/download.schema.json", "version": "1.28.0", "windows": {"sha256": SHA, "size": 145991768}},
        )
        self.assertEqual(self.site_runs(), [SITE_RUN])
        message = self.git(self.tmp, "--git-dir", str(self.origin), "log", "-1", "--format=%B", "master")
        self.assertIn("Windows preview installer Blowhorn-1.28.0-x64-setup.exe", message)

    def test_a_windows_installer_without_its_sha256_or_digest_is_not_recorded(self):
        for published in (release(sums=False), release(digest=None), release(digest="sha256:nothex")):
            with self.subTest(published=published):
                result = self.pin("v1.28.0", published=published)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("will not list it", result.stderr)
                self.assertNotIn("windows", self.origin_file())

    def test_a_release_still_a_draft_or_unreadable_pins_nothing(self):
        for published in (release(draft=True), False):
            with self.subTest(published=published):
                result = self.pin("v1.28.0", published=published)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.origin_version(), "1.27.3")
                self.assertEqual(self.site_runs(), [])

    def test_the_pinned_version_gains_the_windows_preview_on_a_rerun(self):
        result = self.pin("v1.27.3", published=release("1.27.3"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_file()["windows"], {"sha256": SHA, "size": 145991768})
        self.assertEqual(self.site_runs(), [SITE_RUN])
        again = self.pin("v1.27.3", published=release("1.27.3"))
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("already pins", again.stdout)
        self.assertEqual(self.site_runs(), [SITE_RUN])

    def test_a_newer_release_without_windows_drops_the_old_record(self):
        self.pin("v1.27.3", published=release("1.27.3"))
        result = self.pin("v1.28.0", published=release("1.28.0", windows=False))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_file(), {"$schema": "../schemas/download.schema.json", "version": "1.28.0"})

    def test_a_master_that_moved_on_is_rebased_onto(self):
        other = self.tmp / "other"
        self.git(self.tmp, "clone", "-q", str(self.origin), str(other))
        (other / "README.md").write_text("later\n")
        self.git(other, "add", ".")
        self.git(other, "commit", "-q", "-m", "later")
        self.git(other, "push", "-q", "origin", "master")
        result = self.pin("v1.28.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.origin_version(), "1.28.0")
        self.git(self.tmp, "--git-dir", str(self.origin), "show", "master:README.md")


if __name__ == "__main__":
    unittest.main()
