#!/bin/sh
# knowledge tree: research topics of every project (site/projects/*/research/*.yml) -> api/tree.json, /en/tree/ and one page per
# topic in two versions. A topic file with an error is left out and named; it never stops the build. Preview only while
# site/projects/knowledge-tree-education-open-science/tree.yml says live: false (tools/promote_staging.sh). ROOT and DIST come from build-sites.sh.
python3 "$ROOT/tools/tree.py" build "$DIST" || echo "knowledge tree pages failed (non-fatal)"
