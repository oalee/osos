#!/bin/sh
# Education: /en/learn/, /fa/learn/, the path pages and the strip/questions on the step pages (tools/learn_pages.py); ROOT and DIST come from build-sites.sh
python3 "$ROOT/tools/learn_pages.py" "$DIST"
