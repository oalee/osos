#!/bin/sh
# Apply translated reader labels before site_search indexes the final pages.
set -eu
python3 -B "$ROOT/tools/build_hooks/reader_brand.py" "$DIST"
