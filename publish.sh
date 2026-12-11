#!/usr/bin/env bash
# Usage: ./publish.sh "commit message" [--dry-run]
# Commits all changes (refusing on privacy-grep hits), pushes to forge,
# builds into staging (build-sites.sh; a failing build stops here) and then goes live through tools/promote_staging.sh. With --dry-run: check + show only.
set -euo pipefail
cd "$(dirname "$0")"
MSG="${1:-}"; DRY="${2:-}"
# A message that looks like a flag is a mistake (e.g. ./publish.sh --dry-run "msg"): refuse.
case "$MSG" in -*) echo "usage: ./publish.sh \"message\" [--dry-run]" >&2; exit 2;; esac
[ -n "$MSG" ] || { echo "usage: $0 \"message\" [--dry-run]" >&2; exit 2; }

# Stage everything (provenance/ included); .gitignore keeps private files out.
git add -A

# Privacy check on staged content (case-sensitive except password).
hits=0
# publish.sh is excluded (it names generic patterns). provenance/ holds verbatim
# prompts that legitimately mention the words "password"/"Username:" as rules, so the
# two generic-word patterns skip it; identity patterns apply everywhere.
EX=(':!publish.sh')
# Identity words are read from a private, git-ignored list so they are never published.
while IFS= read -r pat; do
  [ -z "$pat" ] && continue
  case "$pat" in "Username:"|"password") continue;; esac
  n=$(git grep --cached -I -i -F -l -- "$pat" -- . "${EX[@]}" | wc -l || true); hits=$((hits+n))
  [ "$n" -eq 0 ] || echo "PRIVACY HIT: word #$(grep -nxF -- "$pat" .privacy-words.txt | cut -d: -f1) in:" $(git grep --cached -I -i -F -l -- "$pat" -- . "${EX[@]}")
done < .privacy-words.txt
for pat in "@gmail" ; do
  n=$(git grep --cached -I -c -- "$pat" -- . "${EX[@]}" | wc -l || true); hits=$((hits+n))
  [ "$n" -eq 0 ] || echo "PRIVACY HIT: '$pat' in:" $(git grep --cached -I -l -- "$pat" -- . "${EX[@]}")
done
for pat in "Username:" "password"; do
  n=$(git grep --cached -I -i -c -- "$pat" -- . "${EX[@]}" ':!provenance' | wc -l || true); hits=$((hits+n))
  [ "$n" -eq 0 ] || echo "PRIVACY HIT: '$pat' in:" $(git grep --cached -I -i -l -- "$pat" -- . "${EX[@]}" ':!provenance')
done
# Review marks written by the online editor (comments and suggestions carry a thread id, e.g. {>>c7k2m<<}) stay private (A-017):
# threads live outside this repository; the marks in the text must be accepted, rejected or resolved before publishing.
n=$(git grep --cached -I -l -E '\{>>[cs][a-z0-9]{4,8}<<\}' -- '*.md' ':!publish.sh' ':!docs' | wc -l || true); hits=$((hits+n))
[ "$n" -eq 0 ] || echo "REVIEW MARKS (unresolved comments or suggestions of the editor) in:" $(git grep --cached -I -l -E '\{>>[cs][a-z0-9]{4,8}<<\}' -- '*.md' ':!publish.sh' ':!docs')
if [ "$hits" -ne 0 ]; then
  git reset -q; echo "Refusing to commit: $hits privacy hit(s)." >&2; exit 1
fi
echo "Privacy check: 0 hits."

if [ "$DRY" = "--dry-run" ]; then
  echo "[dry-run] would commit:"; git status --short | head -50
  echo "[dry-run] would push to forge and rebuild site"; git reset -q; exit 0
fi

if git diff --cached --quiet; then echo "Nothing to commit."; else
  git commit -q -m "$MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
fi

PW=$(grep '^Password: ' test-accounts.txt | tail -1 | cut -d' ' -f2)
git -c credential.helper= push "http://osos-admin:${PW}@127.0.0.1:3001/osos/osos.git" main
# Off-machine copy on GitHub (public, the author's choice 2026-12-11): same branch, never fatal.
git remote get-url github >/dev/null 2>&1 && { git push -q github main || echo "github: push failed (not fatal)" >&2; }
# The WLF paper has its own repository (the case's History and Source links point there): same word check on its committed files, then push; failure is not fatal.
PAPER=/home/al/claude/osos-projects/wlf-propaganda
if [ -d "$PAPER/.git" ]; then
  ph=0
  while IFS= read -r pat; do
    [ -z "$pat" ] && continue
    case "$pat" in "Username:"|"password") continue;; esac
    n=$(git -C "$PAPER" grep -I -i -F -l -- "$pat" HEAD | wc -l || true); ph=$((ph+n))
  done < .privacy-words.txt
  n=$(git -C "$PAPER" grep -I -l -e "@gmail" HEAD | wc -l || true); ph=$((ph+n))
  if [ "$ph" -eq 0 ]; then
    git -C "$PAPER" -c credential.helper= push -q "http://osos-admin:${PW}@127.0.0.1:3001/osos/wlf-propaganda.git" main || echo "paper repository: push failed (not fatal)" >&2
  else
    echo "paper repository: $ph privacy hit(s), not pushed" >&2
  fi
fi
# One public repository per project (projects/repos.yml); same privacy check; failure is not fatal.
python3 tools/mirror_projects.py --run || echo "project mirrors: some failed (see above); main push succeeded" >&2
# build into staging (stops here, set -e, when the build or a build hook fails), then the one step that changes the live site
/home/al/claude/osos/build-sites.sh
OSOS_PUBLISH=1 /home/al/claude/osos/tools/promote_staging.sh
