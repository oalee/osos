#!/bin/sh
# Freeze a build as a version of the whole platform: site/_build/snapshots/<name>/ (hard-linked against the previous snapshot,
# so unchanged files take no space) and regenerate /versions/ and /osos-versions.json in the current build.
#   tools/snapshot.sh [SRC]            SRC = built site folder (default site/_build/html)
# Env: SNAP_COMMIT, SNAP_DATE (YYYY-MM-DD), SNAP_MSG, SNAP_NOTE, SNAP_NAME  describe the version (default: from Git, now)
#      SNAP_NO_INDEX=1  only add the snapshot (backfill); SNAP_CAP_GB (default 10)
# Served by deploy/site.Caddyfile when the cookie osos_version=<name> is set.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-$ROOT/site/_build/html}"
SNAPS="$ROOT/site/_build/snapshots"; CAP_GB="${SNAP_CAP_GB:-10}"
mkdir -p "$SNAPS"
cp "$ROOT/tools/osos-version-bar.js" "$ROOT/site/_build/html/osos-version-bar.js"
python3 "$ROOT/tools/inject_bar.py" "$SRC"

COMMIT="${SNAP_COMMIT:-$(git -C "$ROOT" rev-parse --short HEAD)}"
DATE="${SNAP_DATE:-$(date +%Y-%m-%d)}"
if [ -z "$SNAP_MSG" ]; then
  SNAP_MSG="$(git -C "$ROOT" log -1 --format=%s)"
  [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ] && SNAP_MSG="$SNAP_MSG (plus changes not yet committed)"
fi
NAME="${SNAP_NAME:-$DATE-$COMMIT}"
[ -e "$SNAPS/$NAME" ] && NAME="$NAME-$(date +%H%M)"

USED_KB=$(du -sk "$SNAPS" | cut -f1)
if [ "$USED_KB" -gt $((CAP_GB * 1024 * 1024)) ]; then
  echo "snapshot: $SNAPS is over ${CAP_GB} GB; thin old snapshots first (rm -rf the oldest folders)" >&2; exit 1
fi

PREV="$(ls -1dt "$SNAPS"/*/ 2>/dev/null | head -1 || true)"
LINK=""; [ -n "$PREV" ] && LINK="--link-dest=$PREV"
rsync -a --checksum $LINK "$SRC/" "$SNAPS/$NAME/"
# the folders served separately from the current build must not be needed inside a snapshot
rm -f "$SNAPS/$NAME/osos-version-bar.js.tmp"
SNAP_NAME_USED="$NAME" SNAP_COMMIT="$COMMIT" SNAP_DATE="$DATE" SNAP_MSG="$SNAP_MSG" python3 - "$SNAPS/$NAME/.." <<'PY'
import json, os, sys, time
d = os.path.join(sys.argv[1], os.environ["SNAP_NAME_USED"])
json.dump({"name": os.environ["SNAP_NAME_USED"], "date": os.environ["SNAP_DATE"], "commit": os.environ["SNAP_COMMIT"],
           "message": os.environ["SNAP_MSG"], "note": os.environ.get("SNAP_NOTE", ""), "created": int(time.time())},
          open(os.path.join(d, "..", os.environ["SNAP_NAME_USED"] + ".json"), "w"), indent=1)
PY
echo "snapshot: $NAME"
[ -n "$SNAP_NO_INDEX" ] || python3 "$ROOT/tools/versions_page.py" "$SNAPS" "$ROOT/site/_build/html"
echo "snapshots disk use (hard links counted once):"; du -sh "$SNAPS"; du -sh "$SNAPS"/*/ | sed 's/^/  /'
