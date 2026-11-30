#!/usr/bin/env python3
"""Encrypt a failed Mac build's private logs for build-dmg-mac's upload step.

`make build-dmg-encrypt-log` runs this only when a step of the build-dmg-mac
action failed. The phases that run product code write their whole output to
private logs under RUNNER_TEMP/build-dmg/ (timed_run.py, run_build.py): the
desktop install (install.log), the signing keychain import (import.log) and
the build itself, preflight through package and verify (build.log). This
script joins whichever of them exist, each under a fixed header, and hands
them to the shared encrypted_log.encrypt, which writes only age ciphertext to
the upload directory (see encrypted-log/encrypted_log.py). The plaintext goes
to age on stdin and is never written anywhere new.

Secrets, a second guard: the build never prints key material (the keychain
import passes the passphrase only as argv to `security`, release-mac.mjs logs
the notarytool argv with the .p8's path and never its contents, and the
diagnostics key hook says only that it wrote the key). Even so, before
encrypting, every line that holds a staged secret's value is replaced with a
fixed marker, so the ciphertext never holds key material either. The values
are read from the files the signed job stages (SECRET_FILES); a value too
short to match safely refuses the whole upload instead of guessing. Apple's
public identifiers (team id, API key id, issuer) and file paths are not key
material and stay in the log.

One secret is scoped to one phase (PHASE_SCOPED_SECRETS): the p12 passphrase
is read only by the keychain import, and the action deletes it as soon as the
import succeeds, so no later phase (preflight, build, package, verify) can
read it. A scoped secret that is too short to match safely, or that is
already gone, does not refuse the upload: the logs written while it was
staged (install.log, import.log) are withheld whole (one fixed line in their
place, no redaction by guess), and every other log is encrypted with the
usual redaction. A scoped
secret long enough to match, and still staged, is matched in every log like
any other.

Usage: encrypt_logs.py --job signed|adhoc --log-dir DIR --encrypted-dir DIR --secrets-root DIR
Exit status: 0 whether or not a log was encrypted (the job has already
failed; the public line says which), 2 on bad arguments.
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "encrypted-log"))
import encrypted_log  # noqa: E402

#: The private logs, in the order the action writes them; any other *.log in
#: the directory follows, by name.
PHASE_LOGS = ("install.log", "import.log", "build.log")
#: Text files holding key material, relative to --secrets-root (RUNNER_TEMP):
#: what materialize_signing.sh, the product's keychain import and
#: stage_diagnostics_key.sh write. test_build_dmg.py fails when the staging
#: scripts write a file that is in none of these tables.
SECRET_FILES = (
    "blowhorn-signing/p12-passphrase",
    "blowhorn-signing/api-key.p8",
    "blowhorn-signing/keychain.pass",
    "blowhorn-diagnostics/key",
)
#: Secrets read by one phase only: (the private logs written while the secret
#: is staged, the log of the one phase that reads it). The keychain import is
#: the only reader of the p12 passphrase; it is staged before the desktop
#: install, and build-dmg-mac deletes it once the import succeeds, so the
#: build's own log is written after it is gone.
PHASE_SCOPED_SECRETS = {
    "blowhorn-signing/p12-passphrase": (("install.log", "import.log"), "import.log"),
}
#: Binary key material: matched in its base64 forms (one line, and wrapped at
#: 64 and 76 columns), the only way it could reach a text log.
BINARY_SECRET_FILES = ("blowhorn-signing/developer-id.p12",)
#: Staged files deliberately not matched, and why.
UNMATCHED_FILES = {
    "blowhorn-signing/env.sh": "file paths and Apple's public identifiers, which signed binaries carry anyway",
    "blowhorn-signing/github.env": "the same values as env.sh",
    "blowhorn-signing/ci-signing.keychain-db": "a binary keychain locked with keychain.pass, which is matched",
}
#: The shortest value matched. A shorter secret would match unrelated lines,
#: so it refuses the upload rather than redact by guess.
MIN_SECRET_LEN = 8
REMOVED = b"[build-dmg: line removed before encryption: it held a staged secret value]"
WITHHELD = (b"[build-dmg: log withheld before encryption: this phase could read a staged secret "
            b"too short to redact safely, or one already deleted]")


class TooShort(Exception):
    """A staged secret too short to redact without guessing.

    *name* is the staged file's path relative to --secrets-root (for example
    blowhorn-signing/p12-passphrase). It is never a secret value.
    """

    def __init__(self, name: str):
        super().__init__(name)
        self.name = name


def _check(value: bytes, name: str) -> bytes:
    if len(value) < MIN_SECRET_LEN:
        raise TooShort(name)
    return value


def withheld_logs(root: Path, present: set[str]) -> set[str]:
    """The phase logs withheld whole: those written while a scoped secret no needle covers was staged.

    *present* names the private logs that exist. A scoped secret covers its
    phases' logs only when it is still staged and long enough to match
    (secret_needles then matches it in every log). When it is staged but too
    short, those logs are withheld. When it is gone, it was either never
    staged (the adhoc job: no import ran, nothing to withhold) or deleted
    after a successful import (import.log exists): its logs are withheld,
    since nothing is left to match them against.
    """
    withheld: set[str] = set()
    for rel, (logs, reader) in PHASE_SCOPED_SECRETS.items():
        path = root / rel
        if path.is_file():
            if len(path.read_bytes().strip()) >= MIN_SECRET_LEN:
                continue
        elif reader not in present:
            continue
        withheld.update(logs)
    return withheld & present


def secret_needles(root: Path) -> set[bytes]:
    """Every byte string whose presence in a log line means that line holds a staged secret.

    A phase-scoped secret too short to match is not a needle and does not
    refuse: withheld_logs withholds the logs of the phases that could read it.
    """
    needles: set[bytes] = set()
    for rel in SECRET_FILES:
        path = root / rel
        if not path.is_file():
            continue
        value = path.read_bytes().strip()
        if not value:
            continue
        if rel in PHASE_SCOPED_SECRETS and len(value) < MIN_SECRET_LEN:
            continue
        needles.add(_check(value, rel))
        lines = [line.strip() for line in value.splitlines() if line.strip()]
        if len(lines) > 1:
            # A PEM key: each body line, and the body unwrapped onto one line.
            needles.update(line for line in lines if len(line) >= MIN_SECRET_LEN)
            body = b"".join(line for line in lines if not line.startswith(b"-----"))
            if body:
                needles.add(_check(body, rel))
        if rel == "blowhorn-diagnostics/key" and b"." in value:
            # key_id.secret: the secret half alone is key material too, when
            # it is long enough to match safely. A shorter half is still
            # covered by the full key_id.secret needle above; it is not added
            # on its own and does not refuse the upload.
            half = value.split(b".", 1)[1]
            if len(half) >= MIN_SECRET_LEN:
                needles.add(half)
    for rel in BINARY_SECRET_FILES:
        path = root / rel
        if not path.is_file():
            continue
        data = path.read_bytes()
        if not data:
            continue
        encoded = _check(base64.b64encode(data), rel)
        needles.add(encoded)
        for width in (64, 76):
            needles.update(chunk for chunk in (encoded[i:i + width] for i in range(0, len(encoded), width))
                           if len(chunk) >= MIN_SECRET_LEN)
    return needles


def redact(data: bytes, needles: set[bytes]) -> tuple[bytes, int]:
    """*data* with every line that holds a needle replaced by REMOVED, and how many were."""
    if not needles:
        return data, 0
    # One alternation, longest first, so a build log of many lines is scanned once per line.
    pattern = re.compile(b"|".join(re.escape(n) for n in sorted(needles, key=len, reverse=True)))
    kept, removed = [], 0
    for line in data.split(b"\n"):
        if pattern.search(line):
            kept.append(REMOVED)
            removed += 1
        else:
            kept.append(line)
    return b"\n".join(kept), removed


def phase_logs(log_dir: Path) -> list[Path]:
    """The private logs that exist, in phase order."""
    if not log_dir.is_dir():
        return []
    known = [log_dir / name for name in PHASE_LOGS if (log_dir / name).is_file()]
    others = sorted(p for p in log_dir.glob("*.log") if p.is_file() and p.name not in PHASE_LOGS)
    return known + others


def encrypt_logs(job: str, log_dir: Path, encrypted_dir: Path, secrets_root: Path, env: dict[str, str],
                 out=sys.stdout) -> bool:
    """Join, redact and encrypt the job's logs; print one fixed line (two when lines were removed)."""
    kind = encrypted_log.BUILD_DMG
    secret_dirs = {(secrets_root / rel).parent for rel in SECRET_FILES + BINARY_SECRET_FILES}
    refusal = encrypted_log.upload_dir_refusal(encrypted_dir, (log_dir, *sorted(secret_dirs)))
    if refusal:
        return encrypted_log.unavailable(refusal, out)
    logs = phase_logs(log_dir)
    if not logs:
        return encrypted_log.unavailable("no private build log was written before the failure", out)
    try:
        needles = secret_needles(secrets_root)
        withheld = withheld_logs(secrets_root, {log.name for log in logs})
    except TooShort as exc:
        return encrypted_log.unavailable(
            f"a staged secret ({exc.name}) is shorter than {MIN_SECRET_LEN} characters, too short to redact safely",
            out)
    except OSError as exc:
        return encrypted_log.unavailable(f"a staged secret could not be read: {type(exc).__name__}", out)
    parts, removed = [], 0
    for log in logs:
        if log.name in withheld:
            parts.append(b"===== " + log.name.encode() + b" =====\n" + WITHHELD + b"\n")
            continue
        text, count = redact(log.read_bytes(), needles)
        removed += count
        parts.append(b"===== " + log.name.encode() + b" =====\n" + text + (b"" if text.endswith(b"\n") else b"\n"))
    if removed:
        print(f"Encrypted log: removed {removed} line(s) holding a staged secret value before encryption.",
              file=out, flush=True)
    return encrypted_log.encrypt(b"".join(parts), kind, job, encrypted_dir, env, out=out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--job", required=True, choices=encrypted_log.BUILD_DMG.names)
    parser.add_argument("--log-dir", required=True, type=Path, help="the private logs (RUNNER_TEMP/build-dmg)")
    parser.add_argument("--encrypted-dir", required=True, type=Path, help="the upload directory, ciphertext only")
    parser.add_argument("--secrets-root", required=True, type=Path,
                        help="where the signed job staged its secrets (RUNNER_TEMP)")
    args = parser.parse_args(argv)
    encrypt_logs(args.job, args.log_dir, args.encrypted_dir, args.secrets_root, dict(os.environ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
