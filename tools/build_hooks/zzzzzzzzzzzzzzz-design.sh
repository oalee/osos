#!/bin/sh
# After paper editions and problem records, before search and navigation.
set -eu
python3 -B "$ROOT/tools/build_hooks/design_page.py" "$DIST"
