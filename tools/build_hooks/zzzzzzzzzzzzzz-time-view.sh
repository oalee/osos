#!/bin/sh
# Science through time (/en/science-through-time/, /fa/science-through-time/): the prototype of the time view of the knowledge graph,
# drawn from site/map/history.yml by tools/time_view.py. Not linked from the navigation. OFF by default: it is built only when
# OSOS_TIME_VIEW=1, until a person has reviewed the sources (docs/design/science-through-time.md, open questions). The data is checked on every build.
# ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/time_view.py" --check || exit 1
[ "${OSOS_TIME_VIEW:-0}" = "1" ] || { echo "time view: not built (OSOS_TIME_VIEW is not 1)"; exit 0; }
python3 "$ROOT/tools/time_view.py" "$DIST"
