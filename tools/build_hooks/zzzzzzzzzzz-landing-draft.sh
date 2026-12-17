#!/bin/sh
# a DRAFT of the landing page for the author to compare (/en/landing-draft/, /fa/landing-draft/): noindex, not linked; the landing is not touched.
# Runs after the landing hook, because it shows the video the built landing shows. ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/landing_draft.py" "$DIST"
