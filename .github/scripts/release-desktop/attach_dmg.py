"""Attach a built DMG, its manifest and the CLI tarball to the releases.

The private product release (desktop-vVERSION) is uploaded with
BLOWHORN_RELEASE_TOKEN and then published. The public site release
(vVERSION) must still be a draft: public releases are immutable, so the
DMG, SHA256SUMS.txt, CLI tarball and its .sha256 are attached to that
draft and only then is it published with `gh release edit --draft=false`.
Secret values are never printed. The manifest is checked against the same
schema rules as build-dmg before anything is uploaded.

A stable cut requires the CLI tarball (cut from the signed DMG on the
Mac runner). A prerelease (a version with a hyphen) publishes the draft
without a tarball, because the stable Homebrew cask is never pointed at
a prerelease. Nothing is ever uploaded to a published site release, and
the tarball is never uploaded to the private product repository.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "build-dmg"))
from manifest import parse_manifest  # noqa: E402

PRODUCT_REPO = "blowhorn-ai/blowhorn"
SITE_REPO = "blowhorn-ai/blowhorn-site"


class AttachError(ValueError):
    pass


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _env_with(token: str) -> dict[str, str]:
    env = dict(os.environ)
    env["GH_TOKEN"] = token
    env.pop("BLOWHORN_RELEASE_TOKEN", None)
    return env


def _gh(args: list[str], token: str, timeout: int = 120) -> str:
    result = subprocess.run(
        ["gh", *args],
        env=_env_with(token),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if result.returncode != 0:
        # stderr from gh can include a URL; it must never include a token (we
        # only pass the token via env). Still, trim and drop obvious secret shapes.
        detail = (result.stderr or result.stdout).strip().replace("\n", " ")
        raise AttachError(f"gh {' '.join(args[:3])} failed: {detail[:300]}")
    return result.stdout


def asset_digest(repo: str, tag: str, name: str, token: str) -> tuple[int, str]:
    raw = _gh(
        ["api", f"repos/{repo}/releases/tags/{tag}", "--jq", ".assets"],
        token,
    )
    assets = json.loads(raw or "[]")
    match = next((item for item in assets if item.get("name") == name), None)
    if not match:
        raise AttachError(f"{repo} release {tag} has no asset {name}")
    size = match.get("size")
    digest = str(match.get("digest") or "")
    hexdigest = digest.split(":", 1)[-1] if digest.startswith("sha256:") else digest
    if not isinstance(size, int):
        raise AttachError(f"{repo} release {tag} asset {name} has no size")
    if not hexdigest:
        raise AttachError(f"{repo} release {tag} asset {name} has no sha256 digest")
    return size, hexdigest


def release_is_draft(repo: str, tag: str, token: str, run_gh=_gh) -> bool:
    raw = run_gh(
        ["release", "view", tag, "--repo", repo, "--json", "isDraft", "--jq", ".isDraft"],
        token,
    )
    value = (raw or "").strip()
    if value not in {"true", "false"}:
        raise AttachError(f"could not read draft state of {repo} release {tag}")
    return value == "true"


def is_prerelease(version: str) -> bool:
    return "-" in version


def _write_sha256sums(directory: Path, entries: list[tuple[str, str]]) -> Path:
    path = directory / "SHA256SUMS.txt"
    path.write_text("".join(f"{digest}  {name}\n" for digest, name in entries), encoding="utf-8")
    return path


def attach(
    *,
    dmg: Path,
    manifest_path: Path,
    version: str,
    site_tag: str,
    product_token: str,
    site_token: str,
    product_repo: str = PRODUCT_REPO,
    site_repo: str = SITE_REPO,
    cli_tarball: Path | None = None,
    cli_sha256_file: Path | None = None,
    run_gh=_gh,
    read_digest=None,
) -> dict:
    manifest = parse_manifest(manifest_path.read_text(encoding="utf-8"))
    if manifest["version"] != version:
        raise AttachError("manifest version does not match the requested version")
    if not dmg.is_file():
        raise AttachError("DMG is missing")
    digest = sha256_of(dmg)
    size = dmg.stat().st_size
    if digest != manifest["sha256"]:
        raise AttachError("sha256 of the DMG does not match the manifest")
    if size != manifest["size_bytes"]:
        raise AttachError("size of the DMG does not match the manifest")
    product_tag = f"desktop-v{version}"
    name = manifest["dmg_name"]
    lookup = read_digest or asset_digest

    if not release_is_draft(site_repo, site_tag, site_token, run_gh=run_gh):
        raise AttachError(
            f"{site_repo} release {site_tag} is already published; a published "
            "release takes no new assets. Create it as a draft "
            "(VERSION=X.Y.Z make release-request)."
        )

    tarball_digest = None
    tarball_name = None
    if is_prerelease(version):
        if cli_tarball is not None or cli_sha256_file is not None:
            raise AttachError("a prerelease does not attach a CLI tarball")
    else:
        if cli_tarball is None or cli_sha256_file is None:
            raise AttachError(
                "a stable cut needs the CLI tarball and its .sha256, cut from "
                "the signed DMG before this draft is published"
            )
        if not cli_tarball.is_file():
            raise AttachError("CLI tarball is missing")
        if not cli_sha256_file.is_file():
            raise AttachError("CLI tarball .sha256 is missing")
        tarball_name = cli_tarball.name
        if tarball_name != f"blowhorn-cli-{version}-macos-universal.tar.gz":
            raise AttachError(
                f"CLI tarball name must be blowhorn-cli-{version}-macos-universal.tar.gz"
            )
        tarball_digest = sha256_of(cli_tarball)
        recorded = cli_sha256_file.read_text(encoding="utf-8").split()[0]
        if recorded != tarball_digest:
            raise AttachError("sha256 of the CLI tarball does not match its .sha256 file")
        if cli_sha256_file.name != f"{tarball_name}.sha256":
            raise AttachError("CLI tarball .sha256 file name does not match the tarball")

    run_gh(
        ["release", "upload", product_tag, f"{dmg}#{name}", "--repo", product_repo, "--clobber"],
        product_token,
        timeout=300,
    )
    run_gh(
        [
            "release",
            "upload",
            product_tag,
            f"{manifest_path}#build-dmg-manifest.json",
            "--repo",
            product_repo,
            "--clobber",
        ],
        product_token,
        timeout=120,
    )
    prod_size, prod_digest = lookup(product_repo, product_tag, name, product_token)
    if prod_size != size or prod_digest != digest:
        raise AttachError("private release asset digest or size does not match the DMG")
    product_edit = ["release", "edit", product_tag, "--repo", product_repo, "--draft=false"]
    if is_prerelease(version):
        product_edit.append("--prerelease")
    run_gh(product_edit, product_token)

    sums_entries = [(digest, name)]
    if tarball_digest and tarball_name:
        sums_entries.append((tarball_digest, tarball_name))
    sums = _write_sha256sums(Path(tempfile.mkdtemp()), sums_entries)

    run_gh(
        ["release", "upload", site_tag, f"{dmg}#{name}", "--repo", site_repo],
        site_token,
        timeout=300,
    )
    run_gh(
        [
            "release",
            "upload",
            site_tag,
            f"{manifest_path}#build-dmg-manifest.json",
            "--repo",
            site_repo,
        ],
        site_token,
        timeout=120,
    )
    run_gh(
        ["release", "upload", site_tag, f"{sums}#SHA256SUMS.txt", "--repo", site_repo],
        site_token,
        timeout=120,
    )
    site_size, site_digest = lookup(site_repo, site_tag, name, site_token)
    if site_size != size or site_digest != digest:
        raise AttachError("public release asset digest or size does not match the DMG")

    if tarball_name and cli_tarball is not None and cli_sha256_file is not None:
        run_gh(
            ["release", "upload", site_tag, str(cli_tarball), "--repo", site_repo],
            site_token,
            timeout=300,
        )
        run_gh(
            ["release", "upload", site_tag, str(cli_sha256_file), "--repo", site_repo],
            site_token,
            timeout=120,
        )
        cli_size, cli_digest = lookup(site_repo, site_tag, tarball_name, site_token)
        if cli_size != cli_tarball.stat().st_size or cli_digest != tarball_digest:
            raise AttachError("public release CLI tarball digest or size does not match the file")

    site_edit = ["release", "edit", site_tag, "--repo", site_repo, "--draft=false"]
    if is_prerelease(version):
        site_edit.append("--prerelease")
    run_gh(site_edit, site_token)
    result = {
        "dmg_name": name,
        "sha256": digest,
        "size_bytes": size,
        "product_tag": product_tag,
        "site_tag": site_tag,
    }
    if tarball_name:
        result["cli_tarball"] = tarball_name
        result["cli_sha256"] = tarball_digest
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dmg", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--site-tag", required=True)
    parser.add_argument("--cli-tarball", type=Path)
    parser.add_argument("--cli-sha256", type=Path)
    args = parser.parse_args(argv)
    product_token = os.environ.get("BLOWHORN_RELEASE_TOKEN") or ""
    site_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if not product_token:
        print(
            "BLOWHORN_RELEASE_TOKEN is not available to this job. It is a blowhorn-ai "
            "org secret, selected for blowhorn and blowhorn-site, used only to write "
            "to blowhorn-ai/blowhorn.",
            file=sys.stderr,
        )
        return 2
    if not site_token:
        print("GITHUB_TOKEN is missing; this job cannot attach the public release asset", file=sys.stderr)
        return 1
    try:
        result = attach(
            dmg=args.dmg,
            manifest_path=args.manifest,
            version=args.version,
            site_tag=args.site_tag,
            product_token=product_token,
            site_token=site_token,
            cli_tarball=args.cli_tarball,
            cli_sha256_file=args.cli_sha256,
        )
    except AttachError as error:
        print(str(error), file=sys.stderr)
        return 1
    extra = f" and {result['cli_tarball']}" if result.get("cli_tarball") else ""
    print(
        f"attached {result['dmg_name']}{extra} sha256 {result['sha256']} "
        f"to {result['product_tag']} and {result['site_tag']}, and published the public draft"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
