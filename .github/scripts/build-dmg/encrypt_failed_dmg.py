#!/usr/bin/env python3
"""Encrypt the DMG a failed signed build left behind, so a verify failure does not cost another build.

The signed Mac build runs build, sign, notarize, staple and the DMG verification in one step. When that
step (or a later one) fails, the DMG is usually already built, notarized and stapled, and the failure is a
gate such as the quiet-run focus gate. This repository is public, so the DMG can leave the runner only as
age ciphertext to the maintainers' public recipient (encrypted_log.LOG_RECIPIENT); the private key is in
no repository, secret or runner. The upload is a separate artifact from the log and from the verified
`blowhorn-desktop-dmg` artifact, so nothing that reads the verified artifact can pick it up and a failed
build is never published by this path.

The public line says whether the stapled ticket validates, because a failure before notarization leaves
an unsigned or un-notarized DMG and that must not be mistaken for a good one. It never prints the DMG's
contents. The upload directory holds nothing but age output that starts with the age header; any other
outcome prints one fixed line and uploads nothing.

Usage: encrypt_failed_dmg.py --release-dir DIR --version X.Y.Z --encrypted-dir DIR
Exit status: 0 whether or not a DMG was encrypted (the job has already failed), 2 on bad arguments.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "encrypted-log"))
import encrypted_log  # noqa: E402

SEMVER = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
STAPLER_TIMEOUT_S = 60


def dmg_name(version: str) -> str:
    return f"Blowhorn-{version}-universal.dmg"


def artifact_name(attempt: str | None = None) -> str:
    return f"build-dmg-signed-failed-dmg-attempt{encrypted_log.run_attempt(attempt)}"


def none(reason: str, out) -> bool:
    print(f"Encrypted DMG: none ({reason}).", file=out, flush=True)
    return False


def staple_state(dmg: Path, env: dict[str, str]) -> str:
    xcrun = shutil.which("xcrun", path=env.get("PATH"))
    if xcrun is None:
        return "not checked (xcrun is not on this runner)"
    try:
        status = subprocess.run((xcrun, "stapler", "validate", str(dmg)), env=env, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=STAPLER_TIMEOUT_S).returncode
    except (subprocess.TimeoutExpired, OSError):
        return "not checked (stapler did not answer)"
    return "valid" if status == 0 else "not valid"


def encrypt_dmg(release_dir: Path, version: str, encrypted_dir: Path, env: dict[str, str], out=sys.stdout) -> bool:
    """Encrypt <release_dir>/Blowhorn-<version>-universal.dmg as <encrypted_dir>/<that name>.age; print fixed lines."""
    if not SEMVER.match(version):
        return none("the version is not X.Y.Z", out)
    refusal = encrypted_log.upload_dir_refusal(encrypted_dir, (release_dir,))
    if refusal:
        return none(refusal, out)
    dmg = release_dir / dmg_name(version)
    if dmg.is_symlink() or not dmg.is_file():
        return none("no DMG was built before the failure", out)
    age = shutil.which("age", path=env.get("PATH"))
    if age is None:
        return none("age is not installed on this runner", out)
    encrypted_dir = encrypted_dir.resolve()
    encrypted_dir.mkdir(parents=True, exist_ok=True)
    target = encrypted_dir / f"{dmg.name}.age"
    partial = encrypted_dir / f".{target.name}.partial"
    for stale in (target, partial):
        stale.unlink(missing_ok=True)
    try:
        status = subprocess.run((age, "--encrypt", "--recipient", encrypted_log.LOG_RECIPIENT, "--output", str(partial),
                                 str(dmg)), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=encrypted_log.AGE_TIMEOUT_S).returncode
        reason = "" if status == 0 else f"age failed with exit {status}"
    except subprocess.TimeoutExpired:
        reason = f"age timed out after {encrypted_log.AGE_TIMEOUT_S} s"
    except OSError as exc:
        reason = f"age could not start: {type(exc).__name__}"
    if not reason:
        try:
            with partial.open("rb") as written:
                if written.read(len(encrypted_log.AGE_HEADER)) != encrypted_log.AGE_HEADER:
                    reason = "age wrote something that is not age ciphertext"
        except OSError:
            reason = "age wrote no output"
    if reason:
        partial.unlink(missing_ok=True)
        return none(reason, out)
    os.replace(partial, target)
    print(f"Encrypted DMG: available as artifact {artifact_name()}, readable only with the maintainers' key. "
          f"It was not accepted by the build: stapled ticket {staple_state(dmg, env)}. "
          f"It is not published by any workflow.", file=out, flush=True)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--release-dir", required=True, type=Path, help="product/desktop/release-prod")
    parser.add_argument("--version", required=True)
    parser.add_argument("--encrypted-dir", required=True, type=Path, help="the upload directory, ciphertext only")
    args = parser.parse_args(argv)
    encrypt_dmg(args.release_dir, args.version, args.encrypted_dir, dict(os.environ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
