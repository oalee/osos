#!/bin/sh
# Put the staging build on the live site. The ONLY place where the live site changes; ./publish.sh calls it after
# the privacy gate, commit, push and build. Do not run it to "look at" a build: preview staging at http://127.0.0.1:8094.
#
# Layout under site/_build (Caddy mounts the whole folder read-only at /srv/_build and follows relative symlinks):
#   staging/{html,variants}   written by build-sites.sh; never served publicly
#   releases/<time>/{html,variants}   an immutable copy of staging that went live (the newest 3 are kept)
#   live -> releases/<time>   THE switch: flipped with  ln -sfn + mv -T  (one atomic rename, no 404, no blank page)
#   html -> live/html, variants -> live/variants   what Caddy, the MCP container and the tools read
#   snapshots/<name>          frozen versions (/versions/); taken here, from the release that goes live
# The first run converts the old real folders html/ and variants/ into symlinks with an atomic exchange
# (renameat2 RENAME_EXCHANGE) and keeps the old content as releases/pre-staging (delete it by hand when not needed).
# Env: OSOS_PUBLISH=1  (set by publish.sh). Snapshots are pruned to the newest 5 automatically (tools/snapshot.sh, SNAP_KEEP).
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
B="$ROOT/site/_build"; STAGE="$B/staging"
LOCK="${OSOS_BUILD_LOCK:-$B/build.lock}"
if [ -z "$OSOS_LOCKED" ]; then mkdir -p "$B"; OSOS_LOCKED=1 exec flock -o "$LOCK" "$0" "$@"; fi   # same lock as build-sites.sh

[ -f "$STAGE/.build-ok" ] && [ -f "$STAGE/html/en/index.html" ] || { echo "promote: no finished staging build (run ./build-sites.sh; a failed build leaves no marker)" >&2; exit 1; }
# publish.sh passes OSOS_RUN_ID to the build and OSOS_EXPECT_RUN here: only the build of the same run may go live
if [ -n "$OSOS_EXPECT_RUN" ]; then
  [ -f "$STAGE/.build-run" ] && [ "$(cat "$STAGE/.build-run")" = "$OSOS_EXPECT_RUN" ] || { echo "promote: staging was not built by this run (marker .build-run differs); refusing" >&2; exit 1; }
fi
NAME="$(date +%Y%m%d-%H%M%S)"; REL="$B/releases/$NAME"
mkdir -p "$B/releases" "$STAGE/variants"
echo "promote: copying staging ($(cat "$STAGE/.build-ok")) to releases/$NAME"
mkdir "$REL"
cp -a "$STAGE/html" "$REL/html"
cp -a "$STAGE/variants" "$REL/variants"
# The read-only editor route follows live. Keep the database outside both web roots.
if [ "${OSOS_SCALE_LIVE:-0}" = 1 ]; then
    grep -q 'data-live-list="idea"' "$STAGE/html/en/ideas/index.html" || exit 1
    test -s "$STAGE/browse.sqlite" && test ! -L "$STAGE/browse.sqlite" || exit 1
    cp "$STAGE/browse.sqlite" "$REL/browse.sqlite"
fi
# invited-replies pages stay on the preview until site/chipin.yml says live: true (plan 2026-12-11 questions 1 and 3)
if ! grep -qE '^live: *true' "$ROOT/site/chipin.yml" 2>/dev/null; then rm -rf "$REL/html/en/field" "$REL/html/en/record" "$REL/html/en/_app/chipin.js" "$REL/html/en/_app/chipin.css"; fi
# the Explorer views read api/graph-views.json; without it the Ideas tab is not drawn. The live copy is written again with the live switches (open writing)
rm -f "$REL/html/api/ideas.json"
if grep -qE '^ideas_live: *true' "$ROOT/site/chipin.yml" 2>/dev/null; then python3 "$ROOT/tools/ideas.py" "$REL/html" --live; else rm -f "$REL/html/api/graph-views.json"; fi
# the page-based tree (/en/tree/) is not the tree UX (the author, 2026-12-11): those pages stay off live; the data (api/tree.json) feeds the Explorer Knowledge view
if ! grep -qE '^live: *true' "$ROOT/site/projects/knowledge-tree-education-open-science/tree.yml" 2>/dev/null; then rm -rf "$REL/html/en/tree"; fi

# the read-only view of the dashboard (/en/dashboard/, /fa/dashboard/) goes live only when site/versions.yml says dashboard_live: true
if ! grep -qE '^dashboard_live: *true' "$ROOT/site/versions.yml" 2>/dev/null; then rm -rf "$REL/html/en/dashboard" "$REL/html/fa/dashboard"; fi

# snapshot of exactly what goes live (+ version bar, /versions/ page and osos-versions.json inside the release)
"$ROOT/tools/snapshot.sh" "$REL/html"
# per-page versions (site/_build/pages): store each main page whose own files changed since its newest stored version. A failure never stops a publish.
python3 "$ROOT/tools/page_versions.py" freeze --from "$REL/html" || echo "promote: page freeze failed (not fatal; run tools/page_versions.py freeze by hand)" >&2

# flip
if [ ! -L "$B/live" ]; then ln -sfn "releases/$NAME" "$B/live"; else ln -sfn "releases/$NAME" "$B/live.tmp"; mv -T "$B/live.tmp" "$B/live"; fi
for d in html variants; do
  if [ -d "$B/$d" ] && [ ! -L "$B/$d" ]; then   # first run: real folder -> symlink, atomically
    ln -sfn "live/$d" "$B/$d.tmp"
    python3 - "$B/$d.tmp" "$B/$d" <<'PY'
import ctypes, os, sys
libc = ctypes.CDLL(None, use_errno=True)
if libc.renameat2(-100, sys.argv[1].encode(), -100, sys.argv[2].encode(), 2) != 0:   # AT_FDCWD, RENAME_EXCHANGE
    e = ctypes.get_errno(); sys.exit("promote: exchange failed: " + os.strerror(e))
PY
    mkdir -p "$B/releases/pre-staging"; mv "$B/$d.tmp" "$B/releases/pre-staging/$d"
  elif [ ! -L "$B/$d" ]; then ln -sfn "live/$d" "$B/$d"; fi
done
echo "promote: live is now releases/$NAME"

# keep the newest 3 timestamped releases
ls -1d "$B"/releases/[0-9]*/ 2>/dev/null | sort | head -n -3 | while read -r old; do rm -rf "$old"; done
