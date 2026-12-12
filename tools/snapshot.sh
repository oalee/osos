#!/bin/sh
# Freeze a build as a version of the whole platform: site/_build/snapshots/<name>/ (hard-linked against the previous snapshot,
# so unchanged files take no space) and regenerate /versions/ and /osos-versions.json in the current build.
#   tools/snapshot.sh [SRC]            SRC = built site folder (default site/_build/staging/html); called by tools/promote_staging.sh
#                                      on the release folder that is about to go live, so the snapshot is exactly what goes live.
#      SNAP_PREVIEW=1   only add the version bar and the /versions/ page to SRC (for the staging preview); no snapshot
# Env: SNAP_COMMIT, SNAP_DATE (YYYY-MM-DD), SNAP_MSG, SNAP_NOTE, SNAP_NAME  describe the version (default: from Git, now)
#      SNAP_NO_INDEX=1  only add the snapshot (backfill)
#      SNAP_KEEP=5      keep the newest N full copies (default 5); older folders are removed, their .json stays as a record
#                       and the version can be rebuilt from Git with tools/build_version.sh
#      SNAP_KEEP_THIS=1 mark this snapshot "keep": true (never pruned). Publishes are pruned like any other (the author, 2026-12-12: free old copies automatically)
#      SNAP_WARN_GB     print a warning when the snapshots folder is bigger than this (default 10); never stops the build
# Served by deploy/site.Caddyfile when the cookie osos_version=<name> is set.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-$ROOT/site/_build/staging/html}"
SNAPS="$ROOT/site/_build/snapshots"; WARN_GB="${SNAP_WARN_GB:-10}"; KEEP_N="${SNAP_KEEP:-5}"
mkdir -p "$SNAPS"
cp "$ROOT/tools/osos-version-bar.js" "$SRC/osos-version-bar.js"
python3 "$ROOT/tools/inject_bar.py" "$SRC"
if [ -n "$SNAP_PREVIEW" ]; then python3 "$ROOT/tools/versions_page.py" "$SNAPS" "$SRC"; exit 0; fi

COMMIT="${SNAP_COMMIT:-$(git -C "$ROOT" rev-parse --short HEAD)}"
DATE="${SNAP_DATE:-$(date +%Y-%m-%d)}"
if [ -z "$SNAP_MSG" ]; then
  SNAP_MSG="$(git -C "$ROOT" log -1 --format=%s)"
  [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ] && SNAP_MSG="$SNAP_MSG (plus changes not yet committed)"
fi
NAME="${SNAP_NAME:-$DATE-$COMMIT}"
[ -e "$SNAPS/$NAME" ] && NAME="$NAME-$(date +%H%M)"

PREV="$(ls -1dt "$SNAPS"/*/ 2>/dev/null | head -1 || true)"
LINK=""; [ -n "$PREV" ] && LINK="--link-dest=$PREV"
rsync -a --checksum $LINK "$SRC/" "$SNAPS/$NAME/"
# the folders served separately from the current build must not be needed inside a snapshot
rm -f "$SNAPS/$NAME/osos-version-bar.js.tmp"
SNAP_NAME_USED="$NAME" SNAP_COMMIT="$COMMIT" SNAP_DATE="$DATE" SNAP_MSG="$SNAP_MSG" python3 - "$SNAPS/$NAME/.." <<'PY'
import json, os, sys, time
d = os.path.join(sys.argv[1], os.environ["SNAP_NAME_USED"])
json.dump({"name": os.environ["SNAP_NAME_USED"], "date": os.environ["SNAP_DATE"], "commit": os.environ["SNAP_COMMIT"],
           "message": os.environ["SNAP_MSG"], "note": os.environ.get("SNAP_NOTE", ""), "created": int(time.time()),
           "keep": bool(os.environ.get("SNAP_KEEP_THIS"))},
          open(os.path.join(d, "..", os.environ["SNAP_NAME_USED"] + ".json"), "w"), indent=1)
PY
echo "snapshot: $NAME"
python3 "$ROOT/tools/snapshot_prune.py" "$SNAPS" "$KEEP_N"
[ -n "$SNAP_NO_INDEX" ] || python3 "$ROOT/tools/versions_page.py" "$SNAPS" "$SRC"
echo "snapshots disk use (hard links counted once):"; du -sh "$SNAPS"; du -sh "$SNAPS"/*/ | sed 's/^/  /'
USED_KB=$(du -sk "$SNAPS" | cut -f1)
[ "$USED_KB" -gt $((WARN_GB * 1024 * 1024)) ] && echo "WARNING: $SNAPS is over ${WARN_GB} GB; lower SNAP_KEEP or mark fewer snapshots keep" >&2 || true
