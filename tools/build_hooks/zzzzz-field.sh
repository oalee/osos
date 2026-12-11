#!/bin/sh
# field pages and record pages for invited guests (docs/PLAN-2026-12-11-CHIP-IN.md). Built into staging only;
# tools/promote_staging.sh leaves them out of a release unless site/chipin.yml says live: true. ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/field.py" build "$DIST" || echo "field pages failed (non-fatal)"
