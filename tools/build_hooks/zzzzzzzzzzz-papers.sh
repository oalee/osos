#!/bin/sh
set -eu
python3 "$ROOT/tools/papers.py" "$DIST"
python3 "$ROOT/tools/reader_questions.py" "$DIST"
