#!/bin/sh
# the page "How OSOS works" (/en/how-it-works/, /fa/how-it-works/): drawn from site/how-it-works.yml over the MyST page of the base build.
# ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/how_page.py" "$DIST"
