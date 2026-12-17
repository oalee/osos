#!/bin/sh
# connections (docs/CONNECTIONS.md K1-K3): the seven doors of every project (api/doors.json, checked), the project homes
# /en/projects/<slug>/, the redirects /en/<slug>/ -> home, and the files they load. ROOT and DIST come from build-sites.sh.
# Runs last of the hooks (zz-), before the top bar is injected.
set -e
python3 "$ROOT/tools/doors.py" "$DIST"   # a failed check fails the hook (set -e) and so the build: a rejected doors file is never promoted (BUGHUNT-01 item 6)
python3 "$ROOT/tools/project_pages.py" homes "$DIST"
python3 "$ROOT/tools/project_pages.py" "$DIST"
python3 "$ROOT/tools/project_pages.py" index "$DIST"
python3 "$ROOT/tools/problems.py" build "$DIST"   # again: its project cards need api/doors.json (P4)
mkdir -p "$DIST/en/_app" "$DIST/assets"
cp "$ROOT/shell/project.css" "$ROOT/shell/project.js" "$ROOT/shell/projects.css" "$ROOT/shell/projects.js" "$ROOT/shell/pcards.css" "$DIST/en/_app/"
for f in osos-doors.js osos-doors.css; do [ -f "$ROOT/assets/$f" ] && cp "$ROOT/assets/$f" "$DIST/assets/$f"; done
# the project strip and trail (K3): one script on the pages of a project
python3 "$ROOT/tools/inject_doors.py" "$DIST" --case
