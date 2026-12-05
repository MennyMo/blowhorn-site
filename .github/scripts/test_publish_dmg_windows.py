#!/usr/bin/env python3
"""Tests for publish-dmg/windows.py (make dmg-windows) and resolve.sh's windows_run_id.

The Windows preview build goes on the public vX.Y.Z release only from a
build-windows.yml run that is verified end to end: the run itself, its build
and smoke jobs, the product tag it was built from, the artifact's files and
sha256, and the installer's signer. Without a run id nothing happens. These
tests drive the script with a stub `gh` on PATH and an injected product-tag
lookup, and never talk to GitHub.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "publish-dmg"))
import windows  # noqa: E402

REPO = "blowhorn-ai/blowhorn-site"
REF = "83f9b1f174ac6989f2cbbd5a10b2fc0fb094bcdb"
OTHER = "f3f140cdc84b6f2e65c896858d18bf7d01bab702"
RUN_ID = "47494262873"
EXE = "Blowhorn-3.0.5-x64-setup.exe"
CERT = windows.CERT.read_bytes()


def make_pe(cert: bytes | None = CERT, magic: int = 0x10B, entries: int = 16) -> bytes:
    """A minimal PE file whose certificate table holds a WIN_CERTIFICATE around cert."""
    directories = windows.DATA_DIRECTORIES[magic]
    pe = 0x80
    head = bytearray(pe + 24 + directories + 16 * 8)
    head[:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, pe)
    head[pe : pe + 4] = b"PE\0\0"
    struct.pack_into("<H", head, pe + 24, magic)
    struct.pack_into("<I", head, pe + 24 + directories - 4, entries)
    body = bytes(head) + b"\0" * 512
    if cert is None:
        return body
    blob = struct.pack("<IHH", 8 + 4 + len(cert) + 4, 0x200, 2) + b"\x30\x82\x00\x00" + cert + b"tail"
    struct.pack_into("<II", head, pe + 24 + directories + 8 * windows.SECURITY_ENTRY, len(body), len(blob))
    return bytes(head) + b"\0" * 512 + blob


def good_run(**changes) -> dict:
    run = {
        "path": ".github/workflows/build-windows.yml",
        "event": "workflow_dispatch",
        "head_branch": "master",
        "status": "completed",
        "conclusion": "success",
        "display_title": f"Build Windows preview 3.0.5 {REF}",
        "repository": {"full_name": REPO},
        "head_repository": {"full_name": REPO},
    }
    run.update(changes)
    return run


def good_jobs(smoke: str = "success") -> dict:
    return {"jobs": [{"name": "Windows build", "conclusion": "success"}, {"name": "Windows smoke", "conclusion": smoke}]}


def write_artifact(folder: Path, exe_bytes: bytes, sha_line: str | None = None, extra: str | None = None) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / EXE).write_bytes(exe_bytes)
    digest = hashlib.sha256(exe_bytes).hexdigest()
    (folder / f"{EXE}.sha256").write_text(sha_line if sha_line is not None else f"{digest}  {EXE}\n")
    if extra:
        (folder / extra).write_text("x")


class RunAndJobChecksTest(unittest.TestCase):
    def test_a_successful_master_dispatch_of_build_windows_gives_its_product_ref(self):
        self.assertEqual(windows.check_run(good_run(), REPO, "3.0.5"), REF)

    def test_each_run_property_must_match(self):
        for change in (
            {"path": ".github/workflows/windows-msix-lab.yml"},
            {"event": "push"},
            {"head_branch": "feature"},
            {"status": "in_progress"},
            {"conclusion": "failure"},
            {"repository": {"full_name": "someone/fork"}},
            {"head_repository": {"full_name": "someone/fork"}},
            {"display_title": "Build Windows preview 3.0.5"},
            {"display_title": f"Build Windows preview 3.0.4 {REF}"},
        ):
            with self.subTest(change=change), self.assertRaises(windows.WindowsError):
                windows.check_run(good_run(**change), REPO, "3.0.5")

    def test_build_and_smoke_must_both_succeed(self):
        windows.check_jobs(good_jobs())
        for jobs in (
            good_jobs(smoke="skipped"),
            good_jobs(smoke="failure"),
            {"jobs": [{"name": "Windows build", "conclusion": "success"}]},
            {"jobs": good_jobs()["jobs"] + [{"name": "Windows smoke", "conclusion": "success"}]},
            {},
        ):
            with self.subTest(jobs=jobs), self.assertRaises(windows.WindowsError):
                windows.check_jobs(jobs)


class FileAndSignerChecksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name) / "artifact"

    def test_the_installer_and_a_matching_sha256_pass(self):
        exe = make_pe()
        write_artifact(self.folder, exe)
        path, digest = windows.check_files(self.folder, "3.0.5")
        self.assertEqual(path.name, EXE)
        self.assertEqual(digest, hashlib.sha256(exe).hexdigest())

    def test_a_sha256_that_does_not_match_fails(self):
        write_artifact(self.folder, make_pe(), sha_line=f"{'0' * 64}  {EXE}\n")
        with self.assertRaisesRegex(windows.WindowsError, "hashes to"):
            windows.check_files(self.folder, "3.0.5")

    def test_a_sha256_naming_another_file_fails(self):
        exe = make_pe()
        write_artifact(self.folder, exe, sha_line=f"{hashlib.sha256(exe).hexdigest()}  other.exe\n")
        with self.assertRaises(windows.WindowsError):
            windows.check_files(self.folder, "3.0.5")

    def test_an_extra_file_or_another_version_fails(self):
        write_artifact(self.folder, make_pe(), extra="Blowhorn-3.0.5.appx")
        with self.assertRaisesRegex(windows.WindowsError, "expected exactly"):
            windows.check_files(self.folder, "3.0.5")
        with self.assertRaisesRegex(windows.WindowsError, "expected exactly"):
            windows.check_files(self.folder, "3.0.6")

    def test_an_installer_signed_with_the_preview_certificate_passes_in_both_pe_formats(self):
        for magic in (0x10B, 0x20B):
            path = Path(self.tmp.name) / f"signed-{magic:x}.exe"
            path.write_bytes(make_pe(magic=magic))
            windows.check_signer(path)

    def test_an_unsigned_or_differently_signed_installer_fails(self):
        cases = {
            "unsigned": make_pe(cert=None),
            "other signer": make_pe(cert=b"\x30\x82" + b"another certificate" * 20),
            "no certificate entry": make_pe(entries=4),
            "not a PE file": b"#!/bin/sh\n",
        }
        for label, data in cases.items():
            path = Path(self.tmp.name) / "installer.exe"
            path.write_bytes(data)
            with self.subTest(label), self.assertRaises(windows.WindowsError):
                windows.check_signer(path)

    def test_the_committed_certificate_is_the_pinned_one(self):
        self.assertEqual(hashlib.sha256(CERT).hexdigest(), windows.CERT_SHA256)
        forged = Path(self.tmp.name) / "Blowhorn-Preview.cer"
        forged.write_bytes(CERT + b"x")
        path = Path(self.tmp.name) / "installer.exe"
        path.write_bytes(make_pe(cert=CERT + b"x"))
        with self.assertRaisesRegex(windows.WindowsError, "pinned"):
            windows.check_signer(path, cert=forged)


STUB_GH = r"""#!/usr/bin/env python3
import json, os, shutil, sys
from pathlib import Path
state = Path(os.environ["GH_STUB_STATE"])
with open(state / "log", "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\n")
args = sys.argv[1:]
if args[:1] == ["api"]:
    path = args[1]
    name = "jobs.json" if path.split("?")[0].endswith("/jobs") else "run.json"
    if not (state / name).exists():
        sys.stderr.write("HTTP 404: Not Found\n")
        sys.exit(1)
    print((state / name).read_text())
    sys.exit(0)
if args[:2] == ["run", "download"]:
    source = state / "artifact"
    if not source.exists():
        sys.stderr.write("no valid artifacts found to download\n")
        sys.exit(1)
    dest = Path(args[args.index("--dir") + 1])
    shutil.copytree(source, dest)
    sys.exit(0)
sys.stderr.write("unexpected gh " + " ".join(args) + "\n")
sys.exit(2)
"""


class FetchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        bindir = self.root / "bin"
        bindir.mkdir()
        stub = bindir / "gh"
        stub.write_text(STUB_GH)
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        self.work = self.root / "work"
        self.work.mkdir()
        (self.state / "run.json").write_text(json.dumps(good_run()))
        (self.state / "jobs.json").write_text(json.dumps(good_jobs()))
        self.exe = make_pe()
        write_artifact(self.state / "artifact", self.exe)
        self.env = {
            "WINDOWS_RUN_ID": RUN_ID,
            "VERSION": "v3.0.5",
            "GH_REPO": REPO,
            "GH_TOKEN": "test",
            "PRODUCT_TOKEN": "product-test",
            "GH_STUB_STATE": str(self.state),
            "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}",
        }
        self.lookups: list[str] = []
        self._cwd = os.getcwd()
        os.chdir(self.work)
        self.addCleanup(os.chdir, self._cwd)
        self._path = os.environ["PATH"]
        os.environ["PATH"] = self.env["PATH"]
        os.environ["GH_STUB_STATE"] = str(self.state)
        self.addCleanup(os.environ.__setitem__, "PATH", self._path)
        self.addCleanup(os.environ.pop, "GH_STUB_STATE", None)

    def lookup(self, points_at: str = REF):
        def peel(token, name):
            self.assertEqual(token, "product-test")
            self.lookups.append(name)
            return points_at if name == "tags/desktop-v3.0.5" else None

        return peel

    def staged(self) -> list[str]:
        out = self.work / "dist" / "windows"
        return sorted(p.name for p in out.iterdir()) if out.exists() else []

    def test_no_run_id_stages_nothing_and_calls_nothing(self):
        outputs = windows.fetch({**self.env, "WINDOWS_RUN_ID": ""}, lookup=self.lookup())
        self.assertEqual(outputs, {"windows": "false"})
        self.assertFalse((self.state / "log").exists())
        self.assertEqual(self.lookups, [])
        self.assertEqual(self.staged(), [])

    def test_a_verified_run_stages_the_installer_its_sha256_and_the_certificate(self):
        outputs = windows.fetch(self.env, lookup=self.lookup())
        self.assertEqual(self.staged(), sorted([EXE, f"{EXE}.sha256", "Blowhorn-Preview.cer"]))
        digest = hashlib.sha256(self.exe).hexdigest()
        self.assertEqual(
            outputs,
            {"windows": "true", "windows_installer": EXE, "windows_sha256": digest, "windows_size": str(len(self.exe))},
        )
        self.assertEqual((self.work / "dist" / "windows" / "Blowhorn-Preview.cer").read_bytes(), CERT)
        self.assertEqual(self.lookups, ["tags/desktop-v3.0.5"])
        log = (self.state / "log").read_text().splitlines()
        self.assertEqual(log[0], f"api repos/{REPO}/actions/runs/{RUN_ID}")
        self.assertEqual(log[1], f"api repos/{REPO}/actions/runs/{RUN_ID}/jobs?filter=latest&per_page=100")
        self.assertEqual(log[2], f"run download {RUN_ID} --repo {REPO} --name blowhorn-windows-preview --dir {log[2].split('--dir ')[1]}")

    def test_a_run_built_from_another_commit_than_the_tag_stages_nothing(self):
        with self.assertRaisesRegex(windows.WindowsError, "not desktop-v3.0.5"):
            windows.fetch(self.env, lookup=self.lookup(points_at=OTHER))
        self.assertEqual(self.staged(), [])
        self.assertNotIn("run download", (self.state / "log").read_text())

    def test_a_skipped_smoke_stages_nothing(self):
        (self.state / "jobs.json").write_text(json.dumps(good_jobs(smoke="skipped")))
        with self.assertRaisesRegex(windows.WindowsError, "Windows smoke"):
            windows.fetch(self.env, lookup=self.lookup())
        self.assertEqual(self.staged(), [])

    def test_an_expired_artifact_says_so(self):
        import shutil

        shutil.rmtree(self.state / "artifact")
        with self.assertRaisesRegex(windows.WindowsError, "kept 1 day"):
            windows.fetch(self.env, lookup=self.lookup())
        self.assertEqual(self.staged(), [])

    def test_a_tampered_installer_stages_nothing(self):
        (self.state / "artifact" / EXE).write_bytes(self.exe + b"x")
        with self.assertRaisesRegex(windows.WindowsError, "hashes to"):
            windows.fetch(self.env, lookup=self.lookup())
        self.assertEqual(self.staged(), [])

    def test_inputs_are_validated_before_any_call(self):
        for change in ({"WINDOWS_RUN_ID": "12; rm -rf /"}, {"VERSION": "3.0.5"}, {"PRODUCT_TOKEN": ""}, {"GH_REPO": ""}):
            with self.subTest(change=change), self.assertRaises(windows.WindowsError):
                windows.fetch({**self.env, **change}, lookup=self.lookup())
        self.assertFalse((self.state / "log").exists())

    def test_an_existing_staging_folder_is_refused(self):
        (self.work / "dist" / "windows").mkdir(parents=True)
        with self.assertRaisesRegex(windows.WindowsError, "already exists"):
            windows.fetch(self.env, lookup=self.lookup())

    def test_main_writes_the_outputs_and_reports_errors(self):
        out = self.root / "github_output"
        env = {**os.environ, **self.env, "WINDOWS_RUN_ID": "", "GITHUB_OUTPUT": str(out)}
        script = HERE / "publish-dmg" / "windows.py"
        done = subprocess.run([sys.executable, str(script)], env=env, cwd=self.work, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(out.read_text(), "windows=false\n")
        env["WINDOWS_RUN_ID"] = "abc"
        done = subprocess.run([sys.executable, str(script)], env=env, cwd=self.work, capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("::error::windows: WINDOWS_RUN_ID must be a run id", done.stderr)


def bash_major() -> int:
    done = subprocess.run(["bash", "-c", "echo ${BASH_VERSINFO[0]}"], capture_output=True, text=True)
    return int(done.stdout.strip() or 0)


@unittest.skipUnless(bash_major() >= 4, "resolve.sh needs bash 4 or newer (docs/distribution.md, Local checks)")
class ResolveWindowsRunIdTest(unittest.TestCase):
    """resolve.sh passes windows_run_id through to the Windows step, and refuses anything but digits."""

    def resolve(self, run_id: str | None):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            env = {
                **os.environ,
                "IN_VERSION": "v3.0.5",
                "IN_URL": "https://example.com/Blowhorn.dmg",
                "IN_ARCH": "universal",
                "IN_DRAFT": "false",
                "GITHUB_OUTPUT": str(out),
            }
            env.pop("IN_WINDOWS_RUN_ID", None)
            if run_id is not None:
                env["IN_WINDOWS_RUN_ID"] = run_id
            done = subprocess.run(
                ["bash", str(HERE / "publish-dmg" / "resolve.sh")], env=env, cwd=tmp, capture_output=True, text=True
            )
            return done, (out.read_text() if out.exists() else "")

    def test_a_run_id_is_passed_on(self):
        done, out = self.resolve(RUN_ID)
        self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
        self.assertIn(f"windows_run_id={RUN_ID}\n", out)

    def test_no_run_id_is_an_empty_output(self):
        for value in (None, ""):
            done, out = self.resolve(value)
            self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
            self.assertIn("windows_run_id=\n", out)

    def test_anything_else_is_refused(self):
        for value in ("abc", "12 34", "-1", "0", "1" * 21):
            done, out = self.resolve(value)
            self.assertNotEqual(done.returncode, 0, value)
            self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
