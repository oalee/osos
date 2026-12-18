#!/bin/sh
# After both problem passes and the paper question projection, before the top bar.
set -eu
python3 -B "$ROOT/tools/items_index.py" "$DIST"
