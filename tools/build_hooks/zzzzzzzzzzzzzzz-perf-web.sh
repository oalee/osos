#!/bin/sh
# After items and optional timeline. Only touch generated copies.
python3 -B "$ROOT/tools/perf_web.py" "$DIST"
