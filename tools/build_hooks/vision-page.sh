#!/bin/sh
# the vision page (/en/vision/, /fa/vision/): drawn from site/vision.yml over the MyST page of the base build; also the redirects from /<lang>/vision-draft/.
# ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/vision_page.py" "$DIST"
