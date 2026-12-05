#!/usr/bin/env python3
"""Tests for .github/scripts/publish-dmg/release.sh.

The script always creates a draft. A public stable release is published only
after blowhorn-cli-X.Y.Z-macos-universal.tar.gz and its .sha256 exist on that
draft. When dmg-windows staged dist/windows/, the Windows installer, its
.sha256 and Blowhorn-Preview.cer go on the draft with the DMG, and the release
is published only after their digests on the draft match the staged files.
These tests drive the script with a stub `gh` on PATH and never talk to GitHub.
"""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "publish-dmg" / "release.sh"
SHA = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
VERSION = "v1.2.3"
TARBALL = "blowhorn-cli-1.2.3-macos-universal.tar.gz"
SHAFILE = f"{TARBALL}.sha256"
DMG = "Blowhorn-1.2.3-mac-universal.dmg"
EXE = "Blowhorn-1.2.3-x64-setup.exe"
CER = "Blowhorn-Preview.cer"
WINDOWS = (EXE, f"{EXE}.sha256", CER)


STUB_GH = r"""#!/usr/bin/env bash
set -euo pipefail
STATE="${GH_STUB_STATE:?}"
LOG="${GH_STUB_LOG:?}"
printf '%s\n' "$*" >>"$LOG"
cmd="${1:-}"
sub="${2:-}"
if [[ "$cmd" != "release" ]]; then
  echo "unexpected gh $*" >&2
  exit 2
fi
case "$sub" in
  view)
    if [[ ! -f "$STATE/created" ]]; then
      exit 1
    fi
    if [[ "$*" == *"--json"* ]]; then
      jq_prog=""
      prev=""
      for arg in "$@"; do
        if [[ "$prev" == "--jq" ]]; then
          jq_prog="$arg"
        fi
        prev="$arg"
      done
      payload="$(python3 -c '
import json, os
from pathlib import Path
state = Path(os.environ["GH_STUB_STATE"])
assets = json.loads((state / "assets").read_text())
draft = (state / "draft").read_text().strip() == "true"
views = state / "views"
n = int(views.read_text()) if views.exists() else 0
views.write_text(str(n + 1))
after = int(os.environ.get("GH_STUB_TARBALL_AFTER_VIEWS", "9999"))
if n >= after:
    names = {item["name"] for item in assets}
    for extra in os.environ.get("GH_STUB_EXTRA_ASSETS", "").split(","):
        if extra and extra not in names:
            assets.append({"name": extra})
    (state / "assets").write_text(json.dumps(assets))
print(json.dumps({"isDraft": draft, "assets": assets}))
')"
      if [[ -n "$jq_prog" ]]; then
        printf '%s
' "$payload" | jq -r "$jq_prog"
      else
        printf '%s
' "$payload"
      fi
    fi
    exit 0
    ;;
  create)
    if [[ " $* " != *" --draft "* ]]; then
      echo "create must be a draft" >&2
      exit 3
    fi
    mkdir -p "$STATE"
    echo true >"$STATE/draft"
    python3 -c '
import hashlib, json, os, sys
from pathlib import Path
state = Path(os.environ["GH_STUB_STATE"])
bad = os.environ.get("GH_STUB_BAD_DIGEST", "")
assets = []
for arg in sys.argv[1:]:
    path = Path(arg)
    if arg.startswith("-") or not arg.startswith("dist/") or not path.is_file():
        continue
    data = path.read_bytes()
    digest = hashlib.sha256(data + (b"x" if path.name == bad else b"")).hexdigest()
    assets.append({"name": path.name, "size": len(data), "digest": "sha256:" + digest})
state.joinpath("assets").write_text(json.dumps(assets))
' -- "$@"
    echo created >"$STATE/created"
    exit 0
    ;;
  edit)
    if [[ "$*" != *"--draft=false"* ]]; then
      echo "unexpected edit $*" >&2
      exit 3
    fi
    echo false >"$STATE/draft"
    echo edited >"$STATE/published"
    exit 0
    ;;
  *)
    echo "unexpected gh $*" >&2
    exit 2
    ;;
esac
"""


class ReleaseShTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        self.log = self.root / "gh.log"
        self.log.write_text("")
        bindir = self.root / "bin"
        bindir.mkdir()
        stub = bindir / "gh"
        stub.write_text(STUB_GH)
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        dist = self.root / "dist"
        dist.mkdir()
        (dist / DMG).write_text("dmg")
        (dist / "SHA256SUMS.txt").write_text(f"deadbeef  {DMG}\n")
        self.env = {
            **os.environ,
            "PATH": f"{bindir}:{os.environ['PATH']}",
            "GH_TOKEN": "test-token",
            "GH_REPO": "blowhorn-ai/blowhorn-site",
            "VERSION": VERSION,
            "PRERELEASE": "false",
            "DRAFT": "false",
            "GITHUB_SHA": SHA,
            "CLI_TARBALL_WAIT": "4",
            "CLI_TARBALL_POLL": "1",
            "GH_STUB_STATE": str(self.state),
            "GH_STUB_LOG": str(self.log),
            "GH_STUB_EXTRA_ASSETS": f"{TARBALL},{SHAFILE}",
            "GH_STUB_TARBALL_AFTER_VIEWS": "9999",
        }
        self.env.pop("GITHUB_STEP_SUMMARY", None)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, **env):
        merged = {**self.env, **env}
        return subprocess.run(
            ["bash", str(SCRIPT)],
            cwd=self.root,
            env=merged,
            capture_output=True,
            text=True,
        )

    def gh_log(self) -> str:
        return self.log.read_text()

    def stage_windows(self, skip: str = ""):
        folder = self.root / "dist" / "windows"
        folder.mkdir()
        exe = b"MZ fake installer"
        for name, data in (
            (EXE, exe),
            (f"{EXE}.sha256", f"{hashlib.sha256(exe).hexdigest()}  {EXE}\n".encode()),
            (CER, b"certificate"),
        ):
            if name != skip:
                (folder / name).write_bytes(data)

    def notes(self) -> str:
        return (self.root / "release-notes.md").read_text()

    def created_assets(self) -> list[str]:
        import json

        # The CLI tarball and its .sha256 join later, as the product repo uploads them.
        return [a["name"] for a in json.loads((self.state / "assets").read_text()) if a["name"] not in (TARBALL, SHAFILE)]

    def test_a_requested_draft_is_created_and_not_published(self):
        result = self.run_script(DRAFT="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.gh_log()
        self.assertIn("release create", log)
        self.assertIn("--draft", log)
        self.assertNotIn("--draft=false", log)
        self.assertFalse((self.state / "published").exists())

    def test_a_prerelease_publishes_without_waiting_for_the_tarball(self):
        result = self.run_script(PRERELEASE="true", VERSION="v1.2.3-beta.1")
        self.assertEqual(result.returncode, 0, result.stderr)
        log = self.gh_log()
        self.assertIn("--draft", log)
        self.assertIn("--draft=false", log)
        self.assertTrue((self.state / "published").exists())

    def test_a_public_release_publishes_only_after_the_cli_tarball_is_on_the_draft(self):
        result = self.run_script(GH_STUB_TARBALL_AFTER_VIEWS="1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        log = self.gh_log()
        create_at = log.find("release create")
        publish_at = log.find("--draft=false")
        self.assertGreater(create_at, -1)
        self.assertGreater(publish_at, create_at)
        self.assertIn(DMG, log)
        self.assertIn("SHA256SUMS.txt", log)
        self.assertTrue((self.state / "published").exists())

    def test_a_public_release_stays_a_draft_when_the_tarball_never_arrives(self):
        result = self.run_script(CLI_TARBALL_WAIT="1", CLI_TARBALL_POLL="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("leaving it a draft", result.stderr + result.stdout)
        self.assertNotIn("--draft=false", self.gh_log())
        self.assertFalse((self.state / "published").exists())
        self.assertEqual((self.state / "draft").read_text().strip(), "true")

    def test_without_windows_the_release_is_the_mac_build_and_the_notes_say_so(self):
        result = self.run_script(GH_STUB_TARBALL_AFTER_VIEWS="1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(self.created_assets(), [DMG, "SHA256SUMS.txt"])
        self.assertIn("- Windows: no preview build in this release.", self.notes())
        self.assertNotIn(".exe", self.gh_log())
        self.assertTrue((self.state / "published").exists())

    def test_a_staged_windows_build_goes_on_the_draft_and_is_checked_before_publishing(self):
        self.stage_windows()
        result = self.run_script(GH_STUB_TARBALL_AFTER_VIEWS="1")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertEqual(self.created_assets(), [DMG, "SHA256SUMS.txt", *WINDOWS])
        log = self.gh_log()
        create_at = log.find("release create")
        check_at = log.find("release view v1.2.3 --json assets\n")
        publish_at = log.find("--draft=false")
        self.assertGreater(check_at, create_at)
        self.assertGreater(publish_at, check_at)
        for name in WINDOWS:
            self.assertIn(f"windows: {name} on the draft matches", result.stdout)
        notes = self.notes()
        self.assertIn(f"- Windows (preview, 64-bit Windows 10 or 11): `{EXE}`", notes)
        self.assertIn(f"https://github.com/blowhorn-ai/blowhorn-site/releases/download/{VERSION}/{EXE}", notes)
        self.assertIn("https://blowhorn.ai/docs/how-to/set-up/install-on-windows-preview/", notes)
        self.assertIn(f"{hashlib.sha256(b'MZ fake installer').hexdigest()}  {EXE}", notes)
        self.assertIn(f"{hashlib.sha256(b'certificate').hexdigest()}  {CER}", notes)
        self.assertNotIn("no preview build", notes)
        self.assertTrue((self.state / "published").exists())

    def test_a_bad_windows_digest_on_the_draft_leaves_it_a_draft(self):
        self.stage_windows()
        result = self.run_script(GH_STUB_TARBALL_AFTER_VIEWS="0", GH_STUB_BAD_DIGEST=EXE)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"holds {EXE}", result.stdout + result.stderr)
        self.assertIn("leaving it a draft", result.stdout + result.stderr)
        self.assertNotIn("--draft=false", self.gh_log())
        self.assertFalse((self.state / "published").exists())

    def test_a_partial_windows_build_is_refused_before_anything_is_created(self):
        self.stage_windows(skip=CER)
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"missing {CER}", result.stdout + result.stderr)
        self.assertNotIn("release create", self.gh_log())

    def test_a_requested_draft_still_checks_the_windows_digests(self):
        self.stage_windows()
        result = self.run_script(DRAFT="true")
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertIn("release view v1.2.3 --json assets\n", self.gh_log())
        self.assertNotIn("--draft=false", self.gh_log())

    def test_an_existing_release_is_not_overwritten(self):
        (self.state / "created").write_text("yes")
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr + result.stdout)
        self.assertNotIn("release create", self.gh_log())


if __name__ == "__main__":
    unittest.main()
