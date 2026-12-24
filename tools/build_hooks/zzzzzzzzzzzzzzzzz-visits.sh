#!/bin/sh
# Use final public titles and the reviewed aggregate only. Builds never need log access.
set -eu
python3 -B "$ROOT/tools/visits.py" render "$DIST"
