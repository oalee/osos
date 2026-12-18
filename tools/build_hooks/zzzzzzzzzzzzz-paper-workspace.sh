#!/bin/sh
# C1 activity.json for every paper (counts and links only) and the paper bar's script and style. After the papers and versions hooks (name order).
set -eu
python3 "$ROOT/tools/paper_workspace.py" "$DIST"
