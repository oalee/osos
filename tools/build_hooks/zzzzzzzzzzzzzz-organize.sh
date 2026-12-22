#!/bin/sh
# After items, papers and project homes. Only writes the three comparison trees.
set -eu
python3 -B "$ROOT/tools/build_hooks/browse_previews.py" "$DIST"
