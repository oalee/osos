#!/bin/sh
# Both home pages need the finished paper, lesson and public problem data.
python3 -B "$ROOT/tools/landing_next.py" "$DIST"
