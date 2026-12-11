#!/bin/sh
# project deliverables: fail the build when a project page differs from its deliverables.yml or a check fails;
# write api/deliverables.json and the preview-only actions script (tools/deliverables.py build)
python3 "$ROOT/tools/deliverables.py" build "$DIST"
