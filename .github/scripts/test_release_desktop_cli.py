#!/usr/bin/env python3
"""Behavioral tests for attaching the CLI tarball to a draft public release and stamping the cask."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys

sys.path.insert(0, str(HERE / "release-desktop"))
import attach_dmg  # noqa: E402
import stamp_cask  # noqa: E402

REF = "0123456789abcdef0123456789abcdef01234567"


class AttachCliTarballTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.dmg = self.dir / "Blowhorn-2.15.0-universal.dmg"
        payload = b"dmg-bytes-\xff\x00 not utf-8"
        self.dmg.write_bytes(payload)
        self.digest = attach_dmg.sha256_of(self.dmg)
        self.manifest = self.dir / "build-dmg-manifest.json"
        self.manifest.write_text(json.dumps({
            "version": "2.15.0",
            "ref": REF,
            "signing_mode": "developer-id",
            "sha256": self.digest,
            "size_bytes": len(payload),
            "dmg_name": "Blowhorn-2.15.0-universal.dmg",
        }))
        self.tarball = self.dir / "blowhorn-cli-2.15.0-macos-universal.tar.gz"
        self.tarball.write_bytes(b"cli-tarball-bytes")
        self.tarball_digest = attach_dmg.sha256_of(self.tarball)
        self.tarball_sha = self.dir / "blowhorn-cli-2.15.0-macos-universal.tar.gz.sha256"
        self.tarball_sha.write_text(f"{self.tarball_digest}  {self.tarball.name}\n")
        self.uploads = []

    def tearDown(self):
        self.tmp.cleanup()

    def _run_gh(self, draft="true"):
        def run_gh(args, token, timeout=120):
            self.uploads.append((tuple(args), token))
            if args[:2] == ["release", "view"] and "isDraft" in args:
                return draft
            return ""
        return run_gh

    def _digest(self):
        def digest(repo, tag, name, token):
            if name == "Blowhorn-2.15.0-universal.dmg":
                return (self.dmg.stat().st_size, self.digest)
            if name == "blowhorn-cli-2.15.0-macos-universal.tar.gz":
                return (self.tarball.stat().st_size, self.tarball_digest)
            raise AssertionError(f"unexpected asset {name}")
        return digest

    def _attach(self, **kwargs):
        args = dict(
            dmg=self.dmg,
            manifest_path=self.manifest,
            version="2.15.0",
            site_tag="v2.15.0",
            product_token="product-token",
            site_token="site-token",
            cli_tarball=self.tarball,
            cli_sha256_file=self.tarball_sha,
            run_gh=self._run_gh("true"),
            read_digest=self._digest(),
        )
        args.update(kwargs)
        return attach_dmg.attach(**args)

    def test_uploads_cli_assets_to_a_draft_and_then_publishes_it(self):
        result = self._attach()
        self.assertEqual(result["product_tag"], "desktop-v2.15.0")
        self.assertEqual(result["cli_tarball"], "blowhorn-cli-2.15.0-macos-universal.tar.gz")
        commands = [args for args, _ in self.uploads]
        self.assertIn(("release", "edit", "desktop-v2.15.0", "--repo", "blowhorn-ai/blowhorn", "--draft=false"), commands)
        self.assertIn(("release", "edit", "v2.15.0", "--repo", "blowhorn-ai/blowhorn-site", "--draft=false"), commands)
        site_uploads = [
            args for args, token in self.uploads
            if token == "site-token" and args[:3] == ("release", "upload", "v2.15.0")
        ]
        joined = " ".join(" ".join(str(part) for part in args) for args in site_uploads)
        self.assertIn("blowhorn-cli-2.15.0-macos-universal.tar.gz", joined)
        self.assertIn(".sha256", joined)
        self.assertIn("SHA256SUMS.txt", joined)
        private_uploads = [
            args for args, token in self.uploads
            if token == "product-token" and args[:3] == ("release", "upload", "desktop-v2.15.0")
        ]
        private_joined = " ".join(" ".join(str(part) for part in args) for args in private_uploads)
        self.assertNotIn("blowhorn-cli-", private_joined)
        self.assertNotIn("SHA256SUMS.txt", private_joined)

    def test_refuses_when_the_public_release_is_already_published(self):
        with self.assertRaises(attach_dmg.AttachError) as caught:
            self._attach(run_gh=self._run_gh("false"))
        self.assertIn("already published", str(caught.exception))
        self.assertEqual([args for args, _ in self.uploads if args[:2] == ("release", "upload")], [])

    def test_refuses_a_stable_cut_without_the_cli_tarball(self):
        with self.assertRaises(attach_dmg.AttachError) as caught:
            self._attach(cli_tarball=None, cli_sha256_file=None)
        self.assertIn("CLI tarball", str(caught.exception))

    def test_a_prerelease_publishes_the_draft_without_a_tarball(self):
        payload = self.dmg.read_bytes()
        pre_dmg = self.dir / "Blowhorn-2.15.0-rc.1-universal.dmg"
        pre_dmg.write_bytes(payload)
        digest = attach_dmg.sha256_of(pre_dmg)
        manifest = self.dir / "pre-manifest.json"
        manifest.write_text(json.dumps({
            "version": "2.15.0-rc.1",
            "ref": REF,
            "signing_mode": "developer-id",
            "sha256": digest,
            "size_bytes": len(payload),
            "dmg_name": "Blowhorn-2.15.0-rc.1-universal.dmg",
        }))

        def digest_lookup(repo, tag, name, token):
            self.assertEqual(name, "Blowhorn-2.15.0-rc.1-universal.dmg")
            return (pre_dmg.stat().st_size, digest)

        result = attach_dmg.attach(
            dmg=pre_dmg,
            manifest_path=manifest,
            version="2.15.0-rc.1",
            site_tag="v2.15.0-rc.1",
            product_token="product-token",
            site_token="site-token",
            run_gh=self._run_gh("true"),
            read_digest=digest_lookup,
        )
        self.assertNotIn("cli_tarball", result)
        commands = [args for args, _ in self.uploads]
        self.assertIn(("release", "edit", "v2.15.0-rc.1", "--repo", "blowhorn-ai/blowhorn-site", "--draft=false", "--prerelease"), commands)
        site_uploads = " ".join(" ".join(str(part) for part in args) for args, token in self.uploads if token == "site-token")
        self.assertNotIn("blowhorn-cli-", site_uploads)



class StampCaskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.product = self.root / "product"
        seed_dir = self.product / "release/homebrew/Casks"
        seed_dir.mkdir(parents=True)
        (seed_dir / "blowhorn.rb").write_text(
            '# DRAFT seed. A comment may mention cask "blowhorn" in backticks.\n'
            'cask "blowhorn" do\n'
            '  version "__VERSION__"\n'
            '  sha256 "__SHA256__"\n'
            "end\n",
            encoding="utf-8",
        )
        bumper = self.product / "release/homebrew/bump-formula.py"
        bumper.write_text(
            "import argparse, pathlib, sys\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--formula')\n"
            "p.add_argument('--version')\n"
            "p.add_argument('--sha256')\n"
            "p.add_argument('--check', action='store_true')\n"
            "a = p.parse_args()\n"
            "path = pathlib.Path(a.formula)\n"
            "text = path.read_text()\n"
            "if a.check:\n"
            "    sys.exit(1 if '__VERSION__' in text or '__SHA256__' in text else 0)\n"
            "path.write_text(text.replace('__VERSION__', a.version.lstrip('v')).replace('__SHA256__', a.sha256))\n",
            encoding="utf-8",
        )
        self.tap = self.root / "tap"
        (self.tap / "Casks").mkdir(parents=True)
        self.calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def test_stamps_the_template_and_strips_the_draft_header_without_pushing(self):
        sha = "a" * 64

        def run(args, cwd=None, env=None, timeout=120):
            self.calls.append((list(args), cwd, env))
            if args[0] == sys.executable or args[0].endswith("python") or args[0].endswith("python3"):
                import subprocess
                result = subprocess.run(args, check=False)
                if result.returncode != 0:
                    raise stamp_cask.StampError("bumper failed")
            return ""

        dest = stamp_cask.stamp(
            product_dir=self.product,
            version="v2.16.0",
            sha256=sha,
            tap_dir=self.tap,
            tap_token="tap-token",
            push=False,
            run=run,
        )
        text = dest.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Generated by tools/scripts/release/publish-cli-formula.sh"))
        self.assertIn('\ncask "blowhorn" do\n', "\n" + text)
        self.assertNotIn("DRAFT seed", text)
        self.assertIn('version "2.16.0"', text)
        self.assertIn(f'sha256 "{sha}"', text)
        self.assertNotIn("__VERSION__", text)
        self.assertFalse(any(call[0][0] == "git" for call in self.calls))

    def test_refuses_a_missing_seed(self):
        (self.product / "release/homebrew/Casks/blowhorn.rb").unlink()
        with self.assertRaises(stamp_cask.StampError):
            stamp_cask.stamp(
                product_dir=self.product,
                version="2.16.0",
                sha256="a" * 64,
                tap_dir=self.tap,
                push=False,
            )


# stamp() calls run() with sys.executable for the bumper. Import sys for the test helper.
import sys  # noqa: E402


if __name__ == "__main__":
    unittest.main()
