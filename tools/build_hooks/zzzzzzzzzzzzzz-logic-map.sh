#!/bin/sh
# Project the finished English readers after items and results.
set -eu
if [ "${OSOS_LOGIC_MAP:-}" = 1 ]; then
    python3 -B "$ROOT/tools/logic_map.py" "$DIST"
fi
