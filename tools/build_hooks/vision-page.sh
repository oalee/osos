#!/bin/sh
# the vision page (/en/vision/, /fa/vision/): drawn from site/vision.yml and the objective record, over the MyST page of the base build.
# ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/vision_page.py" "$DIST"
