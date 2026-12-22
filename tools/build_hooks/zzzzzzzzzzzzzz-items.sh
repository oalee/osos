#!/bin/sh
# After both problem passes and the paper question projection, before the top bar.
set -eu
if [ "${OSOS_SCALE_LIVE:-0}" = 1 ]; then
    set -- --scale-live
    export SQLITE_TMPDIR="${DIST%/*}"
fi
python3 -B "$ROOT/tools/items_index.py" "$DIST" "$@"
