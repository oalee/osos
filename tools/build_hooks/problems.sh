#!/bin/sh
# problem -> proposal pages (stream C): validate site/problems, write /en/problems/ and its app files; ROOT and DIST come from build-sites.sh
python3 "$ROOT/tools/problems.py" build "$DIST"
