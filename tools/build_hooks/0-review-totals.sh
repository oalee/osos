#!/bin/sh
# G9: counts only of the private review of each paper (no thread text), for the project page. ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/review_totals.py" "$DIST" || echo "review totals: skipped"
