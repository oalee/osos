#!/bin/sh
# the About hub (/en/about/, /fa/about/): written from site/about.yml. ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/about_page.py" "$DIST"
