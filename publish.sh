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
# Unknown or extra arguments are refused before anything is staged: only "--dry-run" may follow the message (BUGHUNT-01 item 14).
{ [ $# -le 2 ] && { [ -z "$DRY" ] || [ "$DRY" = "--dry-run" ]; }; } || { echo "usage: $0 \"message\" [--dry-run]  (unknown argument refused, nothing staged)" >&2; exit 2; }
# A real publish builds and goes live exactly what it built (item 5): a custom staging folder is for tests of build-sites.sh only.
if [ "$DRY" != "--dry-run" ]; then
  [ -z "${OSOS_STAGING:-}" ] || { echo "publish: OSOS_STAGING is set; a publish only goes live from the default staging. Unset it." >&2; exit 2; }
  # One lock for build AND promote (build-sites.sh and promote_staging.sh see OSOS_LOCKED and do not take it again), so no other build can replace staging in between.
  OSOS_BUILD_LOCK="${OSOS_BUILD_LOCK:-$PWD/site/_build/build.lock}"
  if [ -z "${OSOS_LOCKED:-}" ]; then mkdir -p "$(dirname "$OSOS_BUILD_LOCK")"; export OSOS_BUILD_LOCK; OSOS_LOCKED=1 exec flock -o "$OSOS_BUILD_LOCK" "$0" "$@"; fi
  # the marker of this run: build-sites.sh writes it into staging, promote_staging.sh compares it
  export OSOS_RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
  export OSOS_EXPECT_RUN="$OSOS_RUN_ID"
fi

# A dry run works on a temporary copy of the index, so the caller's staged hunks are never touched (item 14).
if [ "$DRY" = "--dry-run" ]; then
  REAL_INDEX="$(git rev-parse --git-path index)"
  TMP_INDEX="$(mktemp "${TMPDIR:-/tmp}/osos-publish-index.XXXXXX")"
  trap 'rm -f "$TMP_INDEX"' EXIT
  [ ! -f "$REAL_INDEX" ] || cp "$REAL_INDEX" "$TMP_INDEX"
  export GIT_INDEX_FILE="$TMP_INDEX"
fi

# Stage everything (provenance/ included); .gitignore keeps private files out.
git add -A

# Privacy check on staged content (case-sensitive except password).
hits=0
# publish.sh is excluded (it names generic patterns). provenance/ holds verbatim
# prompts that legitimately mention the words "password"/"Username:" as rules, so the
# two generic-word patterns skip it; identity patterns apply everywhere.
# editor/static/pdfjs/ is the verified PDF.js release (its password form says "Username:"), skipped the same way.
EX=(':!publish.sh')
# Identity words are read from a private, git-ignored list so they are never published. The words themselves are never printed.
# OSOS_PRIVACY_WORDS overrides the file (tests use an invented list).
WORDS_FILE="${OSOS_PRIVACY_WORDS:-.privacy-words.txt}"
[ -f "$WORDS_FILE" ] || { echo "Refusing: the privacy word list is missing." >&2; git reset -q 2>/dev/null || true; exit 1; }
WORDS=(); WNUM=()
ln=0
while IFS= read -r pat || [[ -n "$pat" ]]; do   # the last entry may lack a trailing newline
  ln=$((ln+1)); pat="${pat%$'\r'}"
  [ -z "$pat" ] && continue
  case "$pat" in "Username:"|"password") continue;; esac
  WORDS+=("$pat"); WNUM+=("$ln")
done < "$WORDS_FILE"
if [ ${#WORDS[@]} -eq 0 ]; then echo "Refusing: the privacy word list has no effective entry (an empty list would check nothing)." >&2; git reset -q 2>/dev/null || true; exit 1; fi
# git grep: exit 0 = matches, 1 = none; anything else is a failed scan and aborts (a Git error is never "clean"). Output in GG_OUT, count in GG_N.
gg() {
  local rc=0
  GG_OUT=$("$@") || rc=$?
  if [ "$rc" -gt 1 ]; then echo "Refusing: the privacy scan failed (git exit $rc); nothing was committed." >&2; git reset -q 2>/dev/null || true; exit 3; fi
  if [ -n "$GG_OUT" ]; then GG_N=$(printf '%s\n' "$GG_OUT" | wc -l); else GG_N=0; fi
}
for i in "${!WORDS[@]}"; do
  gg git grep --cached -I -i -F -l -- "${WORDS[$i]}" -- . "${EX[@]}"; hits=$((hits+GG_N))
  [ "$GG_N" -eq 0 ] || echo "PRIVACY HIT: word #${WNUM[$i]} in:" $GG_OUT
done
for pat in "@gmail" ; do
  gg git grep --cached -I -l -- "$pat" -- . "${EX[@]}"; hits=$((hits+GG_N))
  [ "$GG_N" -eq 0 ] || echo "PRIVACY HIT: '$pat' in:" $GG_OUT
done
for pat in "Username:" "password[[:space:]]*[:=][[:space:]]*[\"'][^\"'[:space:]]{8,}[\"']"; do
  gg git grep --cached -I -i -l -E -- "$pat" -- . "${EX[@]}" ':!provenance' ':!editor/static/pdfjs'; hits=$((hits+GG_N))
  [ "$GG_N" -eq 0 ] || echo "PRIVACY HIT: '$pat' in:" $GG_OUT
done
# Review marks written by the online editor (comments and suggestions carry a thread id, e.g. {>>c7k2m<<}) stay private (A-017):
# threads live outside this repository; the marks in the text must be accepted, rejected or resolved before publishing.
gg git grep --cached -I -l -E '\{>>[cs][a-z0-9]{4,8}<<\}' -- '*.md' ':!publish.sh' ':!docs'; hits=$((hits+GG_N))
[ "$GG_N" -eq 0 ] || echo "REVIEW MARKS (unresolved comments or suggestions of the editor) in:" $GG_OUT
# The WLF paper has its own repository (the case's History and Source links point there): same word check on its committed files, before anything is committed.
PAPER=/home/al/claude/osos-projects/wlf-propaganda
PAPER_HITS=0
if [ -d "$PAPER/.git" ]; then
  for i in "${!WORDS[@]}"; do
    gg git -C "$PAPER" grep -I -i -F -l -- "${WORDS[$i]}" HEAD; PAPER_HITS=$((PAPER_HITS+GG_N))
  done
  gg git -C "$PAPER" grep -I -l -e "@gmail" HEAD; PAPER_HITS=$((PAPER_HITS+GG_N))
fi
if [ "$hits" -ne 0 ]; then
  if [ "$DRY" != "--dry-run" ]; then git reset -q; fi
  echo "Refusing to commit: $hits privacy hit(s)." >&2; exit 1
fi
echo "Privacy check: 0 hits."

if [ "$DRY" = "--dry-run" ]; then
  echo "[dry-run] would commit:"; git status --short | head -50
  echo "[dry-run] paper repository: $PAPER_HITS privacy hit(s)"
  echo "[dry-run] would push to forge and rebuild site"; exit 0
fi

# INFRA-09 resume only after the same privacy gate. Never commit over a reviewed candidate.
if [ "${OSOS_RELEASE_GATE:-0}" = 1 ] && [ -n "${OSOS_RELEASE_ID:-}" ]; then
  git diff --cached --quiet || { echo "Reviewed release requires a clean index." >&2; exit 1; }
  exec python3 -B tools/release.py publish "$OSOS_RELEASE_ID"
fi

if git diff --cached --quiet; then echo "Nothing to commit."; else
  git commit -q -m "$MSG

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
fi

# Stop before credentials or pushes. Approval is a separate human operation.
if [ "${OSOS_RELEASE_GATE:-0}" = 1 ]; then
  exec python3 -B tools/release.py prepare
fi

PW=$(grep '^Password: ' test-accounts.txt | tail -1 | cut -d' ' -f2)
git -c credential.helper= push "http://osos-admin:${PW}@127.0.0.1:3001/osos/osos.git" main
# Off-machine copy on GitHub (public, the author's choice 2026-12-11): same branch, never fatal.
git remote get-url github >/dev/null 2>&1 && { tools/github_sync.sh || echo "github: sync failed (not fatal)" >&2; }
# The WLF paper (same word check already done above, before the commit): push only when it had no hit; failure is not fatal.
if [ -d "$PAPER/.git" ]; then
  if [ "$PAPER_HITS" -eq 0 ]; then
    git -C "$PAPER" -c credential.helper= push -q "http://osos-admin:${PW}@127.0.0.1:3001/osos/wlf-propaganda.git" main || echo "paper repository: push failed (not fatal)" >&2
  else
    echo "paper repository: $PAPER_HITS privacy hit(s), not pushed" >&2
  fi
fi
# One public repository per project (projects/repos.yml); same privacy check; failure is not fatal.
python3 tools/mirror_projects.py --run || echo "project mirrors: some failed (see above); main push succeeded" >&2
# build into staging (stops here, set -e, when the build or a build hook fails), then the one step that changes the live site
/home/al/claude/osos/build-sites.sh
OSOS_PUBLISH=1 /home/al/claude/osos/tools/promote_staging.sh
# The editor's browser bundle (editor/static/app.js, git-ignored) is served from this checkout: rebuild it from the
# committed sources so editor screen changes go live with the release. Needs Node and the cached editor dependencies.
( export NODE_PATH="${NODE_PATH:-$PWD/editor/node_modules}"; command -v node >/dev/null || export NODE="$PWD/tools/node-docker.sh"; sh editor/build.sh --offline ) || echo "editor bundle: rebuild failed; the previous bundle is still served" >&2
