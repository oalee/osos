#!/bin/sh
# Versions, PDFs (headless Chromium in the osos-pw docker image; cached in site/_build/paper-pdfs), compare pages, versions.json.
# Runs after the papers hook (name order). A privacy hit in a PDF fails the build, so the PDF is never served.
set -eu
python3 "$ROOT/tools/paper_versions.py" build "$DIST"
