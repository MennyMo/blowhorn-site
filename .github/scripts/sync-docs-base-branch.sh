#!/usr/bin/env bash
# Check out the docs-sync branch on the latest published state.
#
# Builds on the open sync pull request's branch, or on origin/master when
# there is none: a docs-sync branch left behind by a merged or closed PR is
# stale. `gh pr list --head` matches the branch name only, so fork PRs from
# a branch of the same name are dropped. The open PR's number (empty when
# none) goes to GITHUB_OUTPUT as open_pr, or to stdout outside Actions. Run
# it through make (see the docs-sync-base target); sync-docs.yml calls the
# same target.
#
# The open PR's branch also takes master in (a merge commit, no rewrite): a branch
# that falls behind master goes red on checks that read files master has since
# changed, and then never merges (PR #910, the MCP URL). If that merge conflicts,
# the branch restarts from origin/master: the sync rewrites content/en/docs from
# the product anyway.
#
# Usage: sync-docs-base-branch.sh [BRANCH]  (default: docs-sync)
#
# Switches the current checkout to BRANCH. Needs GH_TOKEN (github.token in
# CI) and an `origin` remote.
set -euo pipefail
branch="${1:-docs-sync}"
open_pr="$(gh pr list --head "$branch" --base master --state open \
  --json number,isCrossRepository \
  --jq 'map(select(.isCrossRepository | not))[0].number // empty')"
echo "open_pr=$open_pr" >> "${GITHUB_OUTPUT:-/dev/stdout}"
git fetch origin "$branch" 2>/dev/null || true
if [ -n "$open_pr" ] && git rev-parse --verify --quiet "origin/$branch" >/dev/null; then
  git checkout -B "$branch" "origin/$branch"
  git fetch origin master
  if ! git -c user.name=github-actions -c user.email=github-actions@users.noreply.github.com \
    merge --no-edit origin/master; then
    git merge --abort
    git checkout -B "$branch" origin/master
  fi
else
  git fetch origin master
  git checkout -B "$branch" origin/master
fi
