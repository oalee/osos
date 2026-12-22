#!/usr/bin/env bash
# Push main's current tree to GitHub as one new commit on top of GitHub's main: a fast-forward, never a force push.
# Why: commits from 2026-12-20 carry malformed trees (docs/board, "GitHub history" decision) that GitHub's fsck refuses,
# while the forge keeps the full history. Today's tree is clean, so GitHub gets the same files with a pointer to the forge commit.
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch -q github main
base=$(git rev-parse github/main); head=$(git rev-parse main)
[ "$(git rev-parse github/main^{tree})" = "$(git rev-parse main^{tree})" ] && { echo "github: up to date"; exit 0; }
msg="Sync with the forge at ${head:0:8}

Same files as main on https://ososcience.duckdns.org/git/osos/osos (commit $head).
The full history is on the forge; some older commits there have trees GitHub cannot store."
c=$(git commit-tree "main^{tree}" -p "$base" -m "$msg")
git push -q github "$c:refs/heads/main"
echo "github: main -> ${c:0:8} (tree of ${head:0:8})"
