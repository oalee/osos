#!/bin/sh
# Replace the English MyST overview before search and shared navigation run.
python3 -B "$ROOT/tools/build_hooks/roadmap.py" "$DIST"
