#!/usr/bin/env bash
# Validate the release inputs and write them to $GITHUB_OUTPUT.
# Env: IN_VERSION, IN_URL, IN_ARCH, IN_DRAFT, optional IN_NOTES, optional
# IN_WINDOWS_RUN_ID (a build-windows.yml run id; empty publishes the Mac build
# only), GITHUB_OUTPUT.
# Writes notes.md (the release notes) in the current directory.
# Run through make (see the dmg-* targets); publish-dmg.yml calls the same targets.
set -euo pipefail
if [[ ! "$IN_VERSION" =~ ^v[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$ ]]; then
  echo "::error::version must look like v1.2.3 or v1.2.3-beta.1 (got '$IN_VERSION')"
  exit 1
fi
if [[ ! "$IN_URL" =~ ^https://[^/]+/ ]]; then
  echo "::error::dmg_url must be an https:// URL with a host and a path"
  exit 1
fi
arch="${IN_ARCH:-universal}"
case "$arch" in universal|arm64|x64) ;; *) echo "::error::arch must be universal, arm64, or x64"; exit 1 ;; esac
prerelease=false
[[ "$IN_VERSION" == *-* ]] && prerelease=true
draft=true
[[ "${IN_DRAFT,,}" == "false" ]] && draft=false
windows_run_id="${IN_WINDOWS_RUN_ID:-}"
if [[ -n "$windows_run_id" && ! "$windows_run_id" =~ ^[1-9][0-9]{0,19}$ ]]; then
  echo "::error::windows_run_id must be a build-windows.yml run id (digits) or empty (got '$windows_run_id')"
  exit 1
fi
{
  echo "version=$IN_VERSION"
  echo "arch=$arch"
  echo "prerelease=$prerelease"
  echo "draft=$draft"
  echo "windows_run_id=$windows_run_id"
} >>"$GITHUB_OUTPUT"
printf '%s' "${IN_NOTES:-}" >notes.md
echo "Publishing $IN_VERSION ($arch) draft=$draft prerelease=$prerelease windows_run_id=${windows_run_id:-none}"
