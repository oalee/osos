#!/bin/sh
# Rebuild an old version of the platform on demand from Git (author's machine only; no public trigger).
#   tools/build_version.sh <snapshot-name | git commit>     e.g. 2026-12-09-0347ea8  or  0347ea8
# What it does: takes the build lock (waits if a live build runs), checks the commit out as a temporary `git worktree`
# (and the paper repo at the commit nearest by date, as a second worktree), runs that commit's build-sites.sh there with
# its output kept inside the worktree (the live site is never touched; the Docker restarts and the
# snapshot step are cut out), copies the result to site/_build/snapshots/<name>/ (+ <name>.json, "keep": true so retention
# leaves it alone), removes the worktrees, and regenerates /versions/ in the live build.
# Limits: old commits are built with today's Docker images, node/mystmd (npx -y, unpinned) and the network; they may fail
# or look slightly different. Files that are not in Git (sources/, private data) are missing from the rebuild.
# Env: PAPER_REPO (default /home/al/claude/osos-projects/wlf-propaganda), KEEP_WORK=1 keeps the worktree for inspection.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ARG="${1:?usage: build_version.sh <snapshot-name|commit>}"
PAPER="${PAPER_REPO:-/home/al/claude/osos-projects/wlf-propaganda}"
SNAPS="$ROOT/site/_build/snapshots"
LOCK="${OSOS_BUILD_LOCK:-$ROOT/site/_build/build.lock}"
if [ -z "$OSOS_LOCKED" ]; then mkdir -p "$(dirname "$LOCK")"; OSOS_LOCKED=1 exec flock -o "$LOCK" "$0" "$@"; fi

if [ -f "$SNAPS/$ARG.json" ]; then
  NAME="$ARG"; COMMIT="$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['commit'])" "$SNAPS/$ARG.json")"
else
  COMMIT="$ARG"; NAME=""
fi
FULL="$(git -C "$ROOT" rev-parse --verify "$COMMIT^{commit}")" || { echo "build_version: unknown commit $COMMIT" >&2; exit 1; }
SHORT="$(git -C "$ROOT" rev-parse --short "$FULL")"
CDATE="$(git -C "$ROOT" log -1 --format=%cs "$FULL")"; CTS="$(git -C "$ROOT" log -1 --format=%ct "$FULL")"
MSG="$(git -C "$ROOT" log -1 --format=%s "$FULL")"
[ -n "$NAME" ] || NAME="$CDATE-$SHORT"
if [ -d "$SNAPS/$NAME" ]; then echo "build_version: $NAME is already stored"; exit 0; fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/osos-version.XXXXXX")"
WT="$TMP/osos"; PWT=""
cleanup() {
  [ -n "$KEEP_WORK" ] && { echo "kept work folder: $TMP"; return; }
  git -C "$ROOT" worktree remove --force "$WT" 2>/dev/null || true
  [ -n "$PWT" ] && git -C "$PAPER" worktree remove --force "$PWT" 2>/dev/null || true
  rm -rf "$TMP"; git -C "$ROOT" worktree prune
}
trap cleanup EXIT
git -C "$ROOT" worktree add --detach -q "$WT" "$FULL"
if [ -d "$PAPER/.git" ] || [ -f "$PAPER/.git" ]; then
  PC="$(git -C "$PAPER" rev-list -1 --before="$CTS" HEAD 2>/dev/null || true)"
  [ -n "$PC" ] || PC="$(git -C "$PAPER" rev-list --max-parents=0 HEAD | tail -1)"
  PWT="$TMP/paper"; git -C "$PAPER" worktree add --detach -q "$PWT" "$PC"
  echo "paper repo at $(git -C "$PAPER" rev-parse --short "$PC") (nearest at or before the commit date)"
fi

# files the build needs that are not in Git (private word list for the privacy filter)
[ -f "$ROOT/.privacy-words.txt" ] && cp "$ROOT/.privacy-words.txt" "$WT/.privacy-words.txt"
# the build script of that commit, with: paper path -> paper worktree, no snapshot step, no container restarts
B="$WT/build-sites.sh"
[ -n "$PWT" ] && sed -i "s|$PAPER|$PWT|g" "$B"
sed -i -e '/tools\/snapshot.sh/d' -e '/docker start osos-site/d' -e '/docker restart osos-mcp/d' -e '/SNAP_PREVIEW/d' -e '/osos-site-preview/d' -e '/flock "\$OSOS_BUILD_LOCK"/d' "$B"
# the tools of that commit may expect git history for "history" links; the worktree has it
echo "building $SHORT ($CDATE) in $WT ..."
if ! OSOS_LOCKED=1 sh "$B"; then echo "build_version: the build of $SHORT FAILED with today's tools (see the output above); nothing stored" >&2; exit 1; fi
OUT="$WT/site/_build/staging/html"; [ -d "$OUT" ] || OUT="$WT/site/_build/html"   # new commits build into staging/html, old ones into html
[ -f "$OUT/en/index.html" ] || { echo "build_version: build finished but $OUT/en/index.html is missing; nothing stored" >&2; exit 1; }
cp "$ROOT/tools/osos-version-bar.js" "$OUT/osos-version-bar.js"
python3 "$ROOT/tools/inject_bar.py" "$OUT"
rsync -a "$OUT/" "$SNAPS/$NAME/"
SNAP_NAME_USED="$NAME" SNAP_COMMIT="$SHORT" SNAP_DATE="$CDATE" SNAP_MSG="$MSG" python3 - "$SNAPS" <<'PY'
import json, os, sys, time
n = os.environ["SNAP_NAME_USED"]; f = os.path.join(sys.argv[1], n + ".json")
old = json.load(open(f)) if os.path.exists(f) else {}
old.update({"name": n, "date": old.get("date", os.environ["SNAP_DATE"]), "commit": os.environ["SNAP_COMMIT"],
            "message": old.get("message", os.environ["SNAP_MSG"]), "note": old.get("note", "") or "rebuilt from Git on demand",
            "created": old.get("created", int(time.time())), "keep": True})
json.dump(old, open(f, "w"), indent=1)
PY
python3 "$ROOT/tools/versions_page.py" "$SNAPS" "$ROOT/site/_build/html"
echo "stored: $SNAPS/$NAME  (view with cookie osos_version=$NAME)"; du -sh "$SNAPS/$NAME"
