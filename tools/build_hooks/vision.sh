#!/bin/sh
# the vision metric (docs/CRITIQUE-2026-12-11-B.md section 4): api/vision.json, computed from site/map/vision.yml and site/map/usage.yml.
# Reads files only (no network). Never fails the build: a broken score must not block a publish. ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/vision_score.py" build "$DIST" || echo "vision score failed (non-fatal)"
