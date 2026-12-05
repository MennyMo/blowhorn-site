#!/usr/bin/env python3
"""Fetch and verify the Windows preview build for the public vX.Y.Z release.

publish-dmg.yml step `make dmg-windows`. Public releases are immutable, so the
Windows installer must be on the draft before it is published; this step stages
it next to the DMG and release.sh uploads it with the DMG.

Without WINDOWS_RUN_ID it writes windows=false and stages nothing: a release
without a Windows build publishes exactly as before. With one, it stages
dist/windows/ only when every check below holds, and fails otherwise, so the
release is never created with a Windows build nobody verified:

- the run is this repository's build-windows.yml, started by workflow_dispatch
  on master, and it completed with success;
- the latest attempt's "Windows build" and "Windows smoke" jobs both succeeded
  (a skipped smoke is not a verified installer);
- the run name, "Build Windows preview <version> <ref>", names this release's
  version and the product commit desktop-v<version> (or
  refs/releases/desktop-v<version>) points at, the same rule a signed DMG build
  follows (build-dmg/require_signed_ref.py);
- the run's blowhorn-windows-preview artifact holds exactly
  Blowhorn-<version>-x64-setup.exe and its .sha256, and that .sha256 names the
  installer and matches its bytes;
- the installer's Authenticode signature block carries Blowhorn-Preview.cer,
  the public preview certificate kept next to this script, whose sha256
  (CERT_SHA256) is pinned here.

It stages dist/windows/ with the installer, its .sha256 and
Blowhorn-Preview.cer, and writes windows=true plus windows_installer,
windows_sha256 and windows_size to GITHUB_OUTPUT.

Env: WINDOWS_RUN_ID (empty or a run id), VERSION (vX.Y.Z, as resolve.sh
validated it), GH_TOKEN (actions: read on this repository), GH_REPO,
PRODUCT_TOKEN (the read-only product source token; sent only to
api.github.com), GITHUB_OUTPUT. Run through make (see the dmg-* targets).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "build-dmg"))
from require_signed_ref import RefError, peel, require_signed_ref  # noqa: E402

WORKFLOW_PATH = ".github/workflows/build-windows.yml"
BRANCH = "master"
ARTIFACT = "blowhorn-windows-preview"
JOBS = ("Windows build", "Windows smoke")
CERT = HERE / "Blowhorn-Preview.cer"
# sha256 of the DER certificate, which is also its SHA-256 fingerprint
# (A5:53:31:8C:...:B0:A9, CN=Blowhorn Preview, valid to 2029-11-23).
CERT_SHA256 = "a553318cecc2b1953887af99afc0009bdb87973337cba9fa8bff63facb75b0a9"
RUN_ID = re.compile(r"[1-9][0-9]{0,19}")
VERSION = re.compile(r"v([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.]+)?)")
TITLE = re.compile(r"Build Windows preview (\S+) ([0-9a-f]{40})")
SHA256_LINE = re.compile(r"([0-9a-f]{64})  (\S+)\n?")
OUT = Path("dist") / "windows"
# PE optional header magic -> offset of its data directories; the security
# (certificate table) entry is the fifth, and holds a file offset, not an RVA.
DATA_DIRECTORIES = {0x10B: 96, 0x20B: 112}
SECURITY_ENTRY = 4


class WindowsError(ValueError):
    pass


def installer_name(version: str) -> str:
    return f"Blowhorn-{version}-x64-setup.exe"


def gh_json(*args: str) -> dict:
    done = subprocess.run(["gh", *args], capture_output=True, text=True)
    if done.returncode != 0:
        raise WindowsError(f"gh {args[0]} {args[1]} failed (exit {done.returncode}): {done.stderr.strip()[:300]}")
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError:
        raise WindowsError(f"gh {args[0]} {args[1]} did not answer JSON") from None


def check_run(run: dict, repo: str, version: str) -> str:
    """The product commit the run built, once the run is a successful build-windows.yml run for version."""
    for field, want in (
        ("path", WORKFLOW_PATH),
        ("event", "workflow_dispatch"),
        ("head_branch", BRANCH),
        ("status", "completed"),
        ("conclusion", "success"),
    ):
        if run.get(field) != want:
            raise WindowsError(f"run {field} is {run.get(field)!r}, expected {want!r}")
    for field in ("repository", "head_repository"):
        name = (run.get(field) or {}).get("full_name")
        if name != repo:
            raise WindowsError(f"run {field} is {name!r}, expected {repo!r}")
    match = TITLE.fullmatch(str(run.get("display_title", "")))
    if not match:
        raise WindowsError(f"run name {run.get('display_title')!r} is not 'Build Windows preview <version> <ref>'")
    built, ref = match.groups()
    if built != version:
        raise WindowsError(f"the run built version {built}, not {version}")
    return ref


def check_jobs(jobs: dict) -> None:
    listed = jobs.get("jobs")
    if not isinstance(listed, list):
        raise WindowsError("the run's job list is missing")
    for name in JOBS:
        found = [job for job in listed if job.get("name") == name]
        if len(found) != 1:
            raise WindowsError(f"the run has {len(found)} '{name}' jobs, expected 1")
        if found[0].get("conclusion") != "success":
            raise WindowsError(f"'{name}' concluded {found[0].get('conclusion')!r}, expected 'success'")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_files(folder: Path, version: str) -> tuple[Path, str]:
    """The installer and its verified sha256, once the artifact holds exactly the installer and a matching .sha256."""
    exe = installer_name(version)
    names = sorted(path.name for path in folder.iterdir())
    if names != sorted([exe, f"{exe}.sha256"]):
        raise WindowsError(f"the artifact holds {names}, expected exactly {exe} and {exe}.sha256")
    match = SHA256_LINE.fullmatch((folder / f"{exe}.sha256").read_text(encoding="ascii", errors="replace"))
    if not match or match.group(2) != exe:
        raise WindowsError(f"{exe}.sha256 is not '<sha256>  {exe}'")
    actual = sha256_file(folder / exe)
    if actual != match.group(1):
        raise WindowsError(f"{exe} hashes to {actual}, but its .sha256 says {match.group(1)}")
    return folder / exe, actual


def signature_block(path: Path) -> bytes:
    """The PE file's Authenticode certificate table (its WIN_CERTIFICATE entries)."""
    size = path.stat().st_size
    with path.open("rb") as handle:
        head = handle.read(4096)
        if len(head) < 0x40 or head[:2] != b"MZ":
            raise WindowsError(f"{path.name} is not a Windows executable")
        pe = struct.unpack_from("<I", head, 0x3C)[0]
        handle.seek(pe)
        header = handle.read(24 + 112 + 8 * (SECURITY_ENTRY + 1))
        if header[:4] != b"PE\0\0" or len(header) < 26:
            raise WindowsError(f"{path.name} has no PE header")
        magic = struct.unpack_from("<H", header, 24)[0]
        if magic not in DATA_DIRECTORIES:
            raise WindowsError(f"{path.name} has an unknown optional header ({magic:#x})")
        count = struct.unpack_from("<I", header, 24 + DATA_DIRECTORIES[magic] - 4)[0]
        if count <= SECURITY_ENTRY:
            raise WindowsError(f"{path.name} has no certificate table entry")
        offset, length = struct.unpack_from("<II", header, 24 + DATA_DIRECTORIES[magic] + 8 * SECURITY_ENTRY)
        if not offset or not length or offset + length > size:
            raise WindowsError(f"{path.name} is not signed")
        handle.seek(offset)
        return handle.read(length)


def check_signer(exe: Path, cert: Path = CERT) -> None:
    if sha256_file(cert) != CERT_SHA256:
        raise WindowsError(f"{cert.name} is not the pinned preview certificate (sha256 {CERT_SHA256})")
    if cert.read_bytes() not in signature_block(exe):
        raise WindowsError(f"{exe.name} is not signed with {cert.name}")


def write_outputs(path: str, values: dict) -> None:
    with open(path, "a", encoding="utf-8") as out:
        for key, value in values.items():
            out.write(f"{key}={value}\n")


def fetch(env: dict, lookup=peel) -> dict:
    run_id = env.get("WINDOWS_RUN_ID", "").strip()
    if not run_id:
        print("windows: no build-windows run given; the release carries the Mac build only")
        return {"windows": "false"}
    if not RUN_ID.fullmatch(run_id):
        raise WindowsError(f"WINDOWS_RUN_ID must be a run id (digits), got {run_id!r}")
    match = VERSION.fullmatch(env.get("VERSION", ""))
    if not match:
        raise WindowsError(f"VERSION must look like v1.2.3, got {env.get('VERSION', '')!r}")
    version = match.group(1)
    repo = env.get("GH_REPO", "")
    if not repo:
        raise WindowsError("GH_REPO is required")
    token = env.get("PRODUCT_TOKEN", "")
    if not token:
        raise WindowsError(f"PRODUCT_TOKEN (DMG_SOURCE_TOKEN) is required to read product tag desktop-v{version}")
    if OUT.exists():
        raise WindowsError(f"{OUT} already exists; start from a clean dist/")

    ref = check_run(gh_json("api", f"repos/{repo}/actions/runs/{run_id}"), repo, version)
    check_jobs(gh_json("api", f"repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100"))
    try:
        tag = require_signed_ref(ref, version, token, lookup=lookup)
    except RefError as error:
        raise WindowsError(f"run {run_id} built product commit {ref}, which is not desktop-v{version}: {error}") from None
    print(f"windows: run {run_id} built {version} from {tag} ({ref}); build and smoke succeeded")

    with tempfile.TemporaryDirectory(prefix="windows-preview-") as tmp:
        folder = Path(tmp) / "artifact"
        done = subprocess.run(
            ["gh", "run", "download", run_id, "--repo", repo, "--name", ARTIFACT, "--dir", str(folder)],
            capture_output=True,
            text=True,
        )
        if done.returncode != 0:
            raise WindowsError(
                f"could not download artifact {ARTIFACT} from run {run_id} (it is kept 1 day; rebuild with the same ref and version): "
                + done.stderr.strip()[:300]
            )
        exe, digest = check_files(folder, version)
        check_signer(exe)
        staged = Path(tmp) / "staged"
        staged.mkdir()
        for path in (exe, exe.with_name(exe.name + ".sha256"), CERT):
            shutil.copyfile(path, staged / path.name)
        size = exe.stat().st_size
        OUT.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(staged), OUT)
    print(f"windows: staged {exe.name} ({size} bytes, sha256 {digest}), its .sha256 and {CERT.name}")
    return {"windows": "true", "windows_installer": exe.name, "windows_sha256": digest, "windows_size": str(size)}


def main() -> int:
    try:
        outputs = fetch(dict(os.environ))
    except WindowsError as error:
        print(f"::error::windows: {error}", file=sys.stderr)
        return 1
    if os.environ.get("GITHUB_OUTPUT"):
        write_outputs(os.environ["GITHUB_OUTPUT"], outputs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
