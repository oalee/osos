#!/bin/sh
# the depth ladder (docs/PLAN-2026-12-11-HOME.md section 7): on every project page and on the landing; after the project homes exist
python3 "$ROOT/tools/ladder.py" build "$DIST"
