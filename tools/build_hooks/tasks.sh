#!/bin/sh
# Generate both developer pages before site_search reads the public HTML.
python3 -B "$ROOT/tools/tasks.py" "$DIST" --early
