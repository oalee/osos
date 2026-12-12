#!/bin/sh
# "the author" in the text of the decisions page and the record pages links to the author's profile (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.1, W8)
python3 "$ROOT/tools/author_links.py" "$DIST"
