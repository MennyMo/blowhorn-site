#!/usr/bin/env bash
# Lets LaunchServices start Google Chrome on a GitHub-hosted Mac (blowhorn#4397 item 1).
#
# Why: the hosted macos-26 image carries Chrome with the com.apple.quarantine attribute (set by
# Homebrew Cask). `open -na "Google Chrome"`, which is how the engine starts Chrome on macOS, never
# starts it there: macos-chrome-lab run 47252992274 saw no Local State in 65 s in four variants,
# while the Chrome binary started directly wrote it in 2 s and `open` on a copy without the
# attribute wrote it in 2 s. The onboarding walk's open-google-chrome step then timed out.
#
# What: remove that one attribute from the image's Chrome, then prove `open` starts it by waiting
# up to 60 s for Local State on a throwaway profile. A failure names the step and stops the job
# early. It touches only a hosted runner's own image and never runs elsewhere.
set -euo pipefail

if [[ "${RUNNER_ENVIRONMENT:-}" != "github-hosted" ]]; then
  echo "prepare-chrome: skipped, not a GitHub-hosted runner"
  exit 0
fi

app="/Applications/Google Chrome.app"
if [[ ! -d "$app" ]]; then
  echo "prepare-chrome: skipped, Google Chrome is not installed on this image"
  exit 0
fi

if xattr "$app" | grep -q '^com.apple.quarantine$'; then
  xattr -dr com.apple.quarantine "$app"
  echo "prepare-chrome: quarantine attribute removed"
else
  echo "prepare-chrome: no quarantine attribute present"
fi

tree="$(mktemp -d "${RUNNER_TEMP:-/tmp}/prepare-chrome.XXXXXX")"
open -g -W -na "Google Chrome" --args "--user-data-dir=$tree" --no-first-run --no-default-browser-check >/dev/null 2>&1 &
launcher=$!
start=$SECONDS
ok=no
while (( SECONDS - start < 60 )); do
  if [[ -f "$tree/Local State" ]]; then ok=yes; break; fi
  sleep 0.2
done
echo "prepare-chrome: LaunchServices start wrote Local State: $ok after $((SECONDS - start)) s"

# Stop only the processes whose command line names this tree, by exact PID.
for _ in 1 2; do
  while read -r pid; do
    [[ -n "$pid" ]] && kill "$pid" 2>/dev/null || true
  done < <(pgrep -f -- "--user-data-dir=$tree" || true)
  sleep 2
done
kill "$launcher" 2>/dev/null || true
wait "$launcher" 2>/dev/null || true
rm -rf "$tree"

if [[ "$ok" != yes ]]; then
  echo "prepare-chrome: Chrome did not start through LaunchServices within 60 s on this runner"
  exit 1
fi
