# Private candidate only. Match live omissions before signing. AI draft, not reviewed by a person.
set -eu
ROOT="$PWD"
REL="${1:?missing candidate}"
[[ "$REL" =~ ^"$ROOT/site/_build/rehearsal/"[0-9a-f]{32}/output$ ]] || exit 2
# invited-replies pages stay on the preview until site/chipin.yml says live: true (plan 2026-12-11 questions 1 and 3)
if ! grep -qE '^live: *true' "$ROOT/site/chipin.yml" 2>/dev/null; then rm -rf "$REL/html/en/field" "$REL/html/en/record" "$REL/html/en/_app/chipin.js" "$REL/html/en/_app/chipin.css"; fi
# the Explorer views read api/graph-views.json; without it the Ideas tab is not drawn. The live copy is written again with the live switches (open writing)
rm -f "$REL/html/api/ideas.json"
if grep -qE '^ideas_live: *true' "$ROOT/site/chipin.yml" 2>/dev/null; then python3 "$ROOT/tools/ideas.py" "$REL/html" --live; else rm -f "$REL/html/api/graph-views.json"; fi
# the page-based tree (/en/tree/) is not the tree UX (the author, 2026-12-11): those pages stay off live; the data (api/tree.json) feeds the Explorer Knowledge view
if ! grep -qE '^live: *true' "$ROOT/site/projects/knowledge-tree-education-open-science/tree.yml" 2>/dev/null; then rm -rf "$REL/html/en/tree"; fi

# the read-only view of the dashboard (/en/dashboard/, /fa/dashboard/) goes live only when site/versions.yml says dashboard_live: true
if ! grep -qE '^dashboard_live: *true' "$ROOT/site/versions.yml" 2>/dev/null; then rm -rf "$REL/html/en/dashboard" "$REL/html/fa/dashboard"; fi
