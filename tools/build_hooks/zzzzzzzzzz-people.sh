#!/bin/sh
# People of science: /en/people/, /fa/people/, one page per person, api/people-of-science.json, the People line on wiki topics (tools/people_pages.py).
# After the learn hook (the timeline reads the same data); ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/people_pages.py" "$DIST"
