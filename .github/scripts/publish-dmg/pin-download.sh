#!/usr/bin/env bash
# After a public desktop release, pin blowhorn.ai's downloads to it: set
# data/download.json to VERSION on master, push, and start site.yml so the
# site redeploys (a push made with github.token starts no workflow).
#
# Every download URL on the site is built from data/download.json, never from
# /releases/latest, because blowhorn-axi releases on this repository can hold
# GitHub's Latest. A draft or a prerelease changes nothing, and so does a
# version that is not newer than the one already pinned, so a rerun or a late
# re-publish of an older release never moves the site backwards.
#
# The file's optional `windows` field (the download page's Windows preview
# card) is read from the published release itself, never from the publish
# run's inputs: it is written only when release VERSION carries
# Blowhorn-<version>-x64-setup.exe, with a sha256 digest, and its .sha256, so
# the page never links an installer that is not there. A release without them
# pins the version with no `windows` field, and the card shows "coming soon".
# If the pin is already correct, check whether the current master revision
# has a successful or pending production site run before dispatching again.
#
# Run in a checkout of master that can push to origin.
# Inputs (environment): VERSION (v1.2.3, as resolve.sh validated it), DRAFT and
# PRERELEASE (true|false), GH_TOKEN (github.token in CI).
set -euo pipefail
: "${VERSION:?VERSION is required}"
if [ "${DRAFT:-true}" != "false" ] || [ "${PRERELEASE:-true}" != "false" ]; then
  echo "pin-download: draft or prerelease; data/download.json unchanged"
  exit 0
fi
want="${VERSION#v}"
file=data/download.json
installer="Blowhorn-${want}-x64-setup.exe"

# The pinned file this release should leave on master: the version, plus the
# Windows installer's sha256 and size when the published release carries it.
desired_file() {
  local release windows
  if ! release="$(gh release view "$VERSION" --json isDraft,assets)"; then
    echo "::error::pin-download: could not read release $VERSION" >&2
    return 1
  fi
  windows="$(jq -c --arg exe "$installer" '
    if .isDraft then error("release is still a draft") else . end
    | [.assets[] | select(.name == $exe)] as $exes
    | [.assets[] | select(.name == ($exe + ".sha256"))] as $sums
    | if ($exes | length) == 1 and ($sums | length) == 1
         and (($exes[0].digest // "") | test("^sha256:[0-9a-f]{64}$"))
         and (($exes[0].size // 0) > 0)
      then {sha256: ($exes[0].digest | ltrimstr("sha256:")), size: $exes[0].size}
      else null end' <<<"$release")" || return 1
  if [ "$windows" = "null" ] && jq -e --arg exe "$installer" 'any(.assets[]; .name == $exe)' <<<"$release" >/dev/null; then
    echo "::warning::pin-download: release $VERSION has $installer but no digest or no .sha256; the download page will not list it" >&2
  fi
  jq -cn --arg v "$want" --argjson w "$windows" \
    '{"$schema": "../schemas/download.schema.json", version: $v} + (if $w == null then {} else {windows: $w} end)' || return 1
}

desired=""
for attempt in 1 2 3; do
  git fetch -q origin master
  git checkout -q -B master origin/master
  have=$(jq -r .version "$file")
  if [ "$have" != "$want" ] && [ "$(printf '%s\n%s\n' "$have" "$want" | sort -V | tail -n1)" = "$have" ]; then
    echo "pin-download: $file pins $have, newer than $want; unchanged"
    exit 0
  fi
  if [ -z "$desired" ]; then
    desired="$(desired_file)" || exit 1
  fi
  if jq -e --argjson want "$desired" '. == $want' "$file" >/dev/null; then
    echo "pin-download: $file already pins $want"
    commit=$(git rev-parse HEAD)
    if ! runs=$(gh run list --workflow site.yml --branch master --commit "$commit" --json event,status,conclusion); then
      echo "::error::pin-download: could not check site.yml runs for $commit" >&2
      exit 1
    fi
    deploy_exists=$(jq 'any(.[];
      (.event == "push" or .event == "workflow_dispatch") and
      (.status == "queued" or .status == "in_progress" or .status == "requested" or
       .status == "waiting" or .status == "pending" or
       (.status == "completed" and .conclusion == "success")))' <<<"$runs")
    if [ "$deploy_exists" = "true" ]; then
      echo "pin-download: site.yml has a successful or pending run for $commit"
      exit 0
    fi
    echo "pin-download: requesting site.yml for the existing pin on master ($commit)"
    exec gh workflow run site.yml --ref master
  fi
  printf '%s' "$desired" >"$file"
  if jq -e '.windows' "$file" >/dev/null; then
    windows_note="It lists the Windows preview installer $installer, which the release carries."
  else
    windows_note="The release carries no Windows preview installer, so the Windows card shows coming soon."
  fi
  git add "$file"
  git commit -q -s -m "Pin blowhorn.ai downloads to v$want" -m "publish-dmg.yml published v$want, so data/download.json moves from $have to $want. $windows_note"
  if git push -q origin HEAD:master; then
    echo "pin-download: $file $have -> $want pushed ($(jq -c '.windows // "no windows"' "$file"))"
    exec gh workflow run site.yml --ref master
  fi
  echo "pin-download: push rejected (attempt $attempt); refetching"
done
echo "::error::pin-download: could not push the $file bump to $want"
exit 1
